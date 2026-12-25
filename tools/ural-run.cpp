#include "image.hpp"
#include <charconv>
#include <fstream>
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
        "ural-run image.mem|tape.upt [--magnetic zones.umt] [--retry-magnetic zones.umt] [--max-tacts N] [--trace file] [--dump-drum file] [--shift-signed-zero] [--block-phi] [--stop-phi]");
    std::string source(argv[1]), tracePath, dumpPath, magneticPath, retryPath;
    Printer printer;
    URAL::PunchTape tape;
    URAL::CPU cpu(printer, tape);
    uint64_t limit = 100000;
    for (int i=2; i<argc; ++i) {
        std::string key(argv[i]);
        if (key == "--block-phi") cpu.setPhiBlock(true);
        else if (key == "--shift-signed-zero") cpu.setShiftSignedZero(true);
        else if (key == "--stop-phi") cpu.setPhiStop(true);
        else if (++i == argc) throw std::runtime_error("missing option value");
        else if (key == "--magnetic") magneticPath = argv[i];
        else if (key == "--retry-magnetic") retryPath = argv[i];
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
    std::ifstream input(source);
    if (!input) throw std::runtime_error("cannot open "+source);
    if (source.size() >= 4 && source.substr(source.size()-4)==".upt") {
        if (tape.load(input)!=URAL::TapeError::None) throw std::runtime_error("invalid tape");
        cpu.initialStart();
    } else {
        ural_image::Image(input).install(cpu);
        cpu.start();
    }
    for (auto &path : {magneticPath, retryPath})
        if (!path.empty() && (path == tracePath || path == dumpPath))
            throw std::runtime_error("use distinct input and output paths");
    if (source == tracePath || source == dumpPath || (!tracePath.empty() && tracePath == dumpPath))
        throw std::runtime_error("use distinct input and output paths");
    std::ofstream trace;
    if (!tracePath.empty()) {
        trace.exceptions(std::ios::badbit | std::ios::failbit);
        trace.open(tracePath);
        cpu.setTrace(&trace);
    }
    for (uint64_t t = 0; t < limit; ++t) {
        if (cpu.tact()) continue;
        if (retryPath.empty() || cpu.snapshot().reason != URAL::CPU::Stop::Halt) break;
        mount(retryPath);
        retryPath.clear();
        cpu.start();
    }
    if (trace.is_open()) trace.close();
    const auto s = cpu.snapshot();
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
              << "\",\"tacts\":" << s.ticks << ",\"pc\":\"" << octal(s.pc,4)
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
