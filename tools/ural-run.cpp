#include "image.hpp"
#include <charconv>
#include <fstream>
#include <filesystem>
#include <deque>
#include <iostream>
#include <vector>

using ural_image::octal;

struct Printer : URAL::IPrintDevice {
    std::vector<std::string> lines;
    void printWord(URAL::Word_t w) override { lines.push_back(octal(w.data,12)); }
    void printResult(URAL::Word_t w) override { printWord(w); }
    void printCommand(uint16_t pc, URAL::HalfWord_t h) override {
        lines.push_back(octal(pc,4)+" "+octal(h.data,6));
    }
    void lineFeed() override { lines.emplace_back(); }
};

int main(int argc, char **argv) try {
    if (argc < 2) throw std::runtime_error(
        "ural-run image.mem|tape.upt [--magnetic zones.umt] [--retry-magnetic zones.umt] [--magnetic-write --dump-magnetic output.umt] [--resume-at OCTAL] [--max-tacts N] [--trace file] [--dump-drum file] [--shift-signed-zero] [--block-phi] [--stop-phi]");
    std::string source(argv[1]), tracePath, dumpPath, magneticPath, retryPath;
    std::string output;
    std::deque<unsigned> resumes;
    bool write = false;
    Printer printer;
    URAL::PunchTape tape;
    URAL::CPU cpu(printer, tape);
    uint64_t limit = 100000;
    for (int i=2; i<argc; ++i) {
        std::string key(argv[i]);
        if (key == "--magnetic-write") write = true;
        else if (key == "--block-phi") cpu.setPhiBlock(true);
        else if (key == "--shift-signed-zero") cpu.setShiftSignedZero(true);
        else if (key == "--stop-phi") cpu.setPhiStop(true);
        else if (++i == argc) throw std::runtime_error("missing option value");
        else if (key == "--magnetic") magneticPath = argv[i];
        else if (key == "--retry-magnetic") retryPath = argv[i];
        else if (key == "--dump-magnetic") output = argv[i];
        else if (key == "--resume-at") {
            std::string n(argv[i]);
            unsigned address;
            auto r = std::from_chars(n.data(), n.data()+n.size(), address, 8);
            if (r.ec != std::errc{} || r.ptr != n.data()+n.size() || address > 03777)
                throw std::runtime_error("invalid halt address");
            resumes.push_back(address);
        }
        else if (key == "--trace") tracePath = argv[i];
        else if (key == "--dump-drum") dumpPath = argv[i];
        else if (key == "--max-tacts") {
            std::string n(argv[i]);
            auto result = std::from_chars(n.data(), n.data()+n.size(), limit);
            if (result.ec != std::errc{} || result.ptr != n.data()+n.size() || !limit)
                throw std::runtime_error("invalid tact limit");
        } else throw std::runtime_error("unknown option "+key);
    }
    URAL::MagneticTape magnetic;
    auto mount = [&](const std::string &path) {
        std::ifstream media(path);
        if (!media || magnetic.load(media) != URAL::TapeError::None)
            throw std::runtime_error("invalid magnetic image " + path);
        cpu.setMagnetic(&magnetic);
    };
    if (!magneticPath.empty()) mount(magneticPath);
    else if (!retryPath.empty()) throw std::runtime_error("retry requires --magnetic");
    if (write) {
        if (output.empty() || !retryPath.empty())
            throw std::runtime_error("recording requires --dump-magnetic and excludes --retry-magnetic");
        if (magneticPath.empty()) magnetic.blank();
        magnetic.setWritable(true);
        cpu.setMagnetic(&magnetic);
    }
    if (!output.empty() && !write && magneticPath.empty())
        throw std::runtime_error("no magnetic medium");
    if (!retryPath.empty() && !resumes.empty())
        throw std::runtime_error("choose retry or explicit resumes");
    std::ifstream input(source);
    if (!input) throw std::runtime_error("cannot open "+source);
    if (source.size() >= 4 && source.substr(source.size()-4)==".upt") {
        if (tape.load(input)!=URAL::TapeError::None) throw std::runtime_error("invalid tape");
        cpu.initialStart();
    } else {
        ural_image::Image(input).install(cpu);
        cpu.start();
    }
    namespace fs = std::filesystem;
    std::vector<std::string> paths{source, magneticPath, retryPath};
    for (const auto &dest : {tracePath, dumpPath, output}) {
        if (dest.empty()) continue;
        for (const auto &path : paths) {
            if (path.empty()) continue;
            if (fs::weakly_canonical(fs::absolute(dest)) == fs::weakly_canonical(fs::absolute(path)) ||
                (fs::exists(dest) && fs::exists(path) && fs::equivalent(dest, path)))
                throw std::runtime_error("use distinct input and output paths");
        }
        paths.push_back(dest);
    }
    std::ofstream trace;
    if (!tracePath.empty()) {
        trace.exceptions(std::ios::badbit | std::ios::failbit);
        trace.open(tracePath);
        cpu.setTrace(&trace);
    }
    // A group transfer, division or normalization starts only once.
    uint64_t instructions = 0, magneticReads = 0;
    for (uint64_t t = 0; t < limit; ++t) {
        const auto before = cpu.snapshot();
        if (before.phase == URAL::CPU::Phase::Ready) ++instructions;
        if (before.phase == URAL::CPU::Phase::Search &&
            before.direction == URAL::CPU::Direction::Playback) ++magneticReads;
        if (cpu.tact()) continue;
        const auto stop = cpu.snapshot();
        if (stop.reason != URAL::CPU::Stop::Halt) break;
        if (!resumes.empty() && resumes.front() == ((stop.pc-1) & 03777)) {
            resumes.pop_front();
        } else if (!retryPath.empty()) {
            mount(retryPath);
            retryPath.clear();
        } else break;
        cpu.start();
    }
    if (trace.is_open()) trace.close();
    const auto s = cpu.snapshot();
    if (!output.empty() && magnetic.count()) {
        std::ofstream out;
        out.exceptions(std::ios::badbit | std::ios::failbit);
        out.open(output);
        if (!magnetic.save(out)) throw std::runtime_error("cannot export magnetic image");
        out.close();
    }
    if (!dumpPath.empty()) {
        std::ofstream dump;
        dump.exceptions(std::ios::badbit | std::ios::failbit);
        dump.open(dumpPath);
        dump << "entry " << octal(s.pc,4) << '\n';
        for (unsigned i=0; i<2048; ++i)
            dump << octal(i,4) << ' ' << octal(cpu.drum[i/2][1+i%2].data,6) << '\n';
        dump.close();
    }
    const char *reasons[] = {"limit","manual","step","address","overflow","halt","tape",
                             "invalid","group-step","protected"};
    std::cout << std::boolalpha << "{\"reason\":\"" << reasons[int(s.reason)]
              << "\",\"tacts\":" << s.ticks << ",\"instructions\":" << instructions << ",\"magnetic_reads\":" << magneticReads << ",\"pc\":\"" << octal(s.pc,4)
              << "\",\"original\":\"" << octal(s.original,6) << "\",\"command\":\"" << octal(s.command,6)
              << "\",\"counter\":\"" << octal(s.counter,4) << "\",\"S\":\"" << octal(s.accumulator,13)
              << "\",\"R\":\"" << octal(s.reg,12) << "\",\"omega\":" << cpu.omega()
              << ",\"phi\":" << cpu.phi() << ",\"phase\":" << int(s.phase)
              << ",\"tapeError\":" << int(s.tapeError) << ",\"printer\":[";
    bool first = true;
    for (auto &line : printer.lines) {
        if (!first) std::cout << ',';
        std::cout << '"' << line << '"';
        first = false;
    }
    std::cout << "]}\n";
    return s.reason == URAL::CPU::Stop::Halt ? 0 : s.reason == URAL::CPU::Stop::None ? 2 : 3;
} catch (const std::exception &e) {
    std::cerr << "ural-run: " << e.what() << '\n';
    return 1;
}
