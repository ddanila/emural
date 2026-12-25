#pragma once
#include "ural_cpu.hpp"
#include <array>
#include <algorithm>
#include <istream>
#include <stdexcept>
#include <string>

namespace ural_image {
inline std::string octal(uint64_t n, unsigned width)
{
    std::string out(width, '0');
    while (width) {
        out[--width] += n & 7;
        n >>= 3;
    }
    return out;
}

struct Image {
    unsigned entry = 0;
    std::array<URAL::Word_t, URAL::drumWordsNumber> drum{};

    explicit Image(std::istream &input)
    {
        std::array<bool, 2048> seen{};
        unsigned line = 0;
        std::string s;
        while (std::getline(input, s)) {
            ++line;
            if (!s.empty() && s.back() == '\r') s.pop_back();
            auto invalid = [&] { return std::runtime_error("invalid image line " + std::to_string(line)); };
            auto field = [&](unsigned pos, unsigned len) {
                unsigned n = 0;
                for (auto c : s.substr(pos, len)) {
                    if (c < '0' || c > '7') throw invalid();
                    n = 8*n + c-'0';
                }
                return n;
            };
            if (line == 1) {
                if (s.size()!=10 || s.substr(0,6)!="entry ") throw invalid();
                entry = field(6,4);
                if (entry >= seen.size()) throw invalid();
                continue;
            }
            if (s.size()!=11 || s[4]!=' ') throw invalid();
            unsigned a = field(0,4);
            if (a >= seen.size() || seen[a]) throw invalid();
            seen[a] = true;
            if (a%2) drum[a/2].halfWords.least = field(5,6);
            else drum[a/2].halfWords.most = field(5,6);
        }
        if (input.bad() || !seen[entry]) throw std::runtime_error("unreadable image or missing entry");
    }

    void install(URAL::CPU &cpu) const
    {
        if (cpu.snapshot().debug & 2) throw std::runtime_error("write protected");
        cpu.reset();
        std::copy(drum.begin(), drum.end(), cpu.drum);
        cpu.position(entry);
    }
};
}
