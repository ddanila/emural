/*
 * This file is part of EMURAL - emulator for Ural computer from 1950s
 * Copyright (C) 2015-2024 Andrey V. Skvortsov <starling13@gmail.com>
 *
 * EMURAL is free software: you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation, either version 3 of the License, or
 * (at your option) any later version.
 *
 * This program is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU General Public License for more details.
 *
 * You should have received a copy of the GNU General Public License
 * along with this program.  If not, see <http://www.gnu.org/licenses/>.
 */

#include "ural_cpu.hpp"
#include <algorithm>
#include <ostream>

namespace {
constexpr uint64_t unit = 1ULL << 35;

// Encode a scaled signed value including the overflow position.
URAL::AdderWord encode(int64_t n, bool minusZero = false)
{
    const bool minus = n < 0 || (!n && minusZero);
    const uint64_t bits = minus ? ~uint64_t(-n) : uint64_t(n);
    URAL::AdderWord result;
    result.setMagnitude(bits);
    result.setSign(bits >> 35);
    return result;
}

int64_t scaled(URAL::AdderWord n)
{
    const uint64_t raw = (n.sign() << 35) | n.magnitude();
    return n.sign() & 2 ? -int64_t(~raw & (4*unit-1)) : int64_t(raw);
}
}

URAL::CPU::CPU(IPrintDevice &p, IExtMemoryDevice &t) : printer(p), reader(t)
{
    reset();
}

void URAL::CPU::reset()
{
    original = counter = pc = decoder = cursor = last = zone = 0;
    _RGK.data = _RGAU.data = S.data = 0;
    loopActive = overflow = negative = boot = printing = full = false;
    direction = Direction::None;
    transferred = total = 0;
    pending.clear();
    phase = Phase::Ready;
    reason = Stop::Manual;
    error = TapeError::None;
    division = {};
    guard = -1;
    exponent = 0;
    ticks = 0;
}

void URAL::CPU::clearDrum()
{
    if (!protect) std::fill_n(drum, drumWordsNumber, Word_t{});
}

uint16_t URAL::CPU::statusRegister() const
{
    return negative | (overflow << 1) | ((reason != Stop::None) << 8) |
           (repeat << 9) | ((printMode == PRINT_MODE2) << 10) |
           ((printMode == PRINT_MODE1) << 11) | ((decoder == 032) << 13) |
           ((boot || (transferring() && direction == Direction::Punched)) << 14) |
           ((direction == Direction::Playback || direction == Direction::Record) << 15);
}

URAL::CPU::Snapshot URAL::CPU::snapshot() const
{
    return {ticks, S.value.magnitude() | (S.value.sign() << 35), _RGAU.data,
            controlRegister().data, pc, unsigned(_RGK.data), decoder, statusRegister(),
            unsigned(blockPhi | (protect << 1) | (hold << 2)), zone, phase, reason, error, original, counter,
            direction, (zone >> 9) & 1, transferred, total,
            phase == Phase::Transfer && direction == Direction::Record};
}

void URAL::CPU::event(const char *name, uint64_t a, uint64_t b)
{
    if (trace) *trace << std::dec << ticks << ' ' << name << ' ' << std::oct
                      << a << ' ' << b << std::dec << '\n';
}

void URAL::CPU::printAdder()
{
    Word_t w;
    w.dPrec = S.value;
    event("word", pc, w.data);
    printer.printWord(w);
}

void URAL::CPU::printCommand()
{
    event("command", pc, _RGK.data);
    printer.printCommand(pc, _RGK);
}

void URAL::CPU::fetch(unsigned address, int modifier)
{
    pc = address & 03777;
    setCommand(drum[pc / 2][1 + pc % 2].data);
    if (transferring() || printMode == PRINT_MODE1) return;

    // M129–134. Add to the whole command, with end-around carry.
    // The high bit of a command is data here, not a numeric sign.
    auto add = [this](int value) {
        const unsigned raw = value < 0 ? 0777777 + value : value;
        const unsigned sum = _RGK.data + raw;
        _RGK.data = (sum & 0777777) + (sum >> 18);
    };
    if (modifier) add(modifier);
    if (_RGK.command.indexFlag && _RGK.command.opCode != 031 && loopActive)
        add(-int(~counter & 03777));
}

URAL::Word_t URAL::CPU::operand() const
{
    const unsigned a = _RGK.command.address;
    if (_RGK.command.addrLength) return drum[a / 2];
    Word_t result;
    result.halfWords.most = drum[a / 2][1 + a % 2].data;
    return result;
}

void URAL::CPU::store(unsigned address, Word_t w, bool whole)
{
    auto &dst = drum[address / 2];
    if (whole) dst = w;
    else if (address % 2) dst.halfWords.least = w.halfWords.most;
    else dst.halfWords.most = w.halfWords.most;
    event("write", address, dst.data);
}

void URAL::CPU::finish(unsigned next, bool excess, int modifier)
{
    if (printing) {
        Word_t word;
        word.dPrec = S.value;
        event("word", pc, word.data);
        printer.printTraceWord(word);
    }
    printing = false;
    phase = Phase::Ready;
    if (excess) {
        overflow = true; // Indicator stays set until cleared. Only this event redirects.
        if (!blockPhi) {
            next = pc + 2;
            if (stopPhi) reason = Stop::Overflow;
        }
    }
    if (!hold) fetch(repeat ? pc : next, modifier);
    else if (!repeat) setRegSCHK(next);
    if (reason == Stop::None && breakpoint == (04000 | pc)) reason = Stop::Address;
}

void URAL::CPU::add(AdderWord rhs)
{
    // T35, T70, T127–128. Carry goes into the lowest of six extra
    // positions. Repeated additions can wrap the entire 37-bit field.
    constexpr uint64_t mask = (1ULL << 43) - 1;
    auto extend = [](AdderWord x) {
        uint64_t bits = (x.sign() << 35) | x.magnitude();
        return (bits << 6) | ((x.sign() & 2) ? 077 : 0);
    };
    uint64_t lhs = extend(S.value);
    if (guard >= 0) lhs = (lhs & ~63ULL) | guard;
    uint64_t sum = lhs + extend(rhs);
    sum = (sum & mask) + (sum >> 43);
    guard = sum & 077;
    S.value.setMagnitude(sum >> 6);
    S.value.setSign(sum >> 41);
}

void URAL::CPU::multiply(Word_t rhs)
{
    // 35 x 35 bits, retain six guard positions until after accumulation.
    const bool add = decoder == 05;
    const DoubleCell lhs = add ? _RGAU.dPrec : DoubleCell(S.value);
    const bool minus = lhs.sign() != rhs.dPrec.sign();
    const auto product = __uint128_t(lhs.magnitude()) * rhs.dPrec.magnitude();
    const int64_t guarded = int64_t(product >> 29);
    const int64_t sum = (add ? scaled(S.value)*64 : 0) + (minus ? -guarded : guarded);
    const int64_t rounded = ((sum < 0 ? -sum : sum) + 32) / 64;
    S.value = encode(sum < 0 ? -rounded : rounded, sum < 0 || (!sum && minus));
    _RGAU.data = 0;
}

void URAL::CPU::divide()
{
    auto &d = division;
    if (phase == Phase::Ready) {
        _RGAU = operand();
        d = {};
        const DoubleCell lhs(S.value);
        d.minus = lhs.sign() != _RGAU.dPrec.sign();
        d.divisor = _RGAU.dPrec.magnitude();
        d.excess = lhs.magnitude() >= d.divisor;
        d.remainder = int64_t(lhs.magnitude()) - int64_t(d.divisor);
        S.value = encode(d.remainder, true);
        negative = false;
        phase = Phase::Divide2;
        return;
    }
    if (phase != Phase::Divide4) {
        // T147: tact two establishes sign and 17 bits, tact three
        // produces 18 more. An exact subtraction gives minus zero,
        // hence T51's string of ones until final rounding.
        if (d.divisor) {
            if (phase == Phase::Divide2 && d.excess) {
                d.quotient = 1;
                // Only one overflow bit is available. Bound the partial
                // remainder for out-of-range fixed-point inputs as well.
                d.remainder %= int64_t(d.divisor);
                d.remainder -= int64_t(d.divisor);
            }
            const int count = phase == Phase::Divide2 ? 17 : 18;
            const auto divisor = int64_t(d.divisor);
            for (int i=0; i<count; ++i) {
                d.remainder = 2*d.remainder + (d.remainder <= 0 ? divisor : -divisor);
                d.quotient = 2*d.quotient + (d.remainder > 0);
            }
            // I5 generates the rounding bit without another remainder shift.
            if (phase == Phase::Divide3)
                d.quotient += 2*d.remainder + (d.remainder <= 0 ? divisor : -divisor) >= 0;
        }
        S.value = encode(d.remainder, true);
        phase = phase == Phase::Divide2 ? Phase::Divide3 : Phase::Divide4;
        return;
    }
    const int64_t q = d.quotient;
    _RGAU.data = 0;
    S.value = encode(d.minus ? -q : q, d.minus);
    negative = d.minus;
    finish(pc + 1, d.excess || uint64_t(q) >= unit);
}

void URAL::CPU::initialStart()
{
    reset();
    boot = true;
    setCommand(0310002);
    start();
}

void URAL::CPU::transfer()
{
    // The initial-start circuitry supplies the group and branch without
    // using or overwriting locations 0000..0001 (Smolnikov p. 102).
    if (phase == Phase::Select) {
        const unsigned op = _RGK.command.opCode;
        if (op < 1 || op > 3) {
            reason = Stop::InvalidCommand;
            return;
        }
        direction = op == 1 ? Direction::Punched : op == 2 ? Direction::Playback : Direction::Record;
        zone = op == 1 ? _RGK.command.address : _RGK.data & 07777;
        if (boot) setCommand(zone);
        phase = Phase::Search;
        return;
    }
    const bool mag = direction != Direction::Punched;
    const bool write = direction == Direction::Record;
    IExtMemoryDevice *device = mag ? magnetic : &reader;
    error = TapeError::None;
    if (phase == Phase::Search) {
        if (mag ? magneticStop : tapeStop) error = TapeError::Interlock;
        else if (!device) error = TapeError::Unavailable;
        else if (!write) error = device->searchZone(zone);
        else if (zone & ~01177u) error = TapeError::Malformed;
        else if (magneticInhibit || !magnetic->canWrite()) error = TapeError::ReadOnly;
        event(mag ? "magnetic-seek" : "seek", zone, unsigned(error));
        if (error == TapeError::None) {
            if (boot) setCommand(010);
            else fetch(pc);
            last = _RGK.command.address;
            const unsigned span = (last - cursor) & 03777;
            total = span / (full ? 2 : 1) + 1;
            if (_RGK.command.opCode) error = TapeError::Malformed;
            else if (full && ((cursor | last) & 1)) error = TapeError::OddEnd;
            else if (write && (span > 03772 || total > 03772)) error = TapeError::TooLong;
            else {
                if (write) {
                    // M142: the command register advances four addresses.
                    // The recorded data still ends at the original endpoint.
                    _RGK.command.address = (last + 4) & 03777;
                    pending.clear();
                    event("magnetic-record", zone, total);
                }
                phase = Phase::Transfer;
            }
        }
    } else {
        if (!write && protect) {
            reason = Stop::WriteProtected;
            return;
        }
        Word_t word{};
        if (write) {
            if (magneticInhibit || !magnetic->canWrite()) error = TapeError::ReadOnly;
            else {
                const auto &cell = drum[cursor/2];
                pending.push_back(cell[1+cursor%2].data);
                if (full) pending.push_back(cell.halfWords.least);
                event("magnetic-data", cursor, full ? cell.data : pending.back());
                if (cursor == last) {
                    error = magnetic->replaceZone(zone, pending);
                    pending.clear();
                }
            }
        } else if (full) error = device->readWord(word);
        else {
            HalfWord_t h{};
            error = device->readHalfWord(h);
            word.halfWords.most = h.data;
        }
        if (error == TapeError::None) {
            if (!write) store(cursor, word, full);
            ++transferred;
            if (cursor == last) {
                if (mag) event(write ? "magnetic-commit" : "magnetic-read", zone, transferred);
                direction = Direction::None;
                if (boot) {
                    setCommand(0220002);
                    phase = Phase::Ready;
                } else finish(pc + 1);
            } else cursor = (cursor + (full ? 2 : 1)) & 03777;
        }
    }
    if (error != TapeError::None) {
        if (mag) event("magnetic-error", zone, unsigned(error));
        reason = Stop::Tape;
    }
}

void URAL::CPU::normalize()
{
    if (phase == Phase::Ready) {
        const auto n = scaled(S.value);
        const bool minus = S.value.sign() & 2;
        uint64_t fraction = n < 0 ? -n : n;
        negative = !fraction; // ω tests both zeros here.
        exponent = 0;
        if (fraction >= unit) {
            fraction >>= 1;
            ++exponent;
        }
        while (fraction && fraction < unit/2) {
            fraction <<= 1;
            --exponent;
        }
        S.value = encode(minus ? -int64_t(fraction) : int64_t(fraction), minus);
        phase = Phase::Normalize2;
        return;
    }
    if (protect) {
        reason = Stop::WriteProtected;
        return;
    }
    Word_t word;
    word.dPrec = S.value;
    store(_RGK.command.address, word, _RGK.command.addrLength);
    S.value = encode(exponent * (1LL << 18), true);
    _RGAU.dPrec = S.value;
    finish(pc + 1);
}

void URAL::CPU::advance()
{
    if (transferring()) return transfer();
    if (phase == Phase::Normalize2) return normalize();
    if (phase != Phase::Ready) return divide();
    if (!boot && printMode == PRINT_MODE1) {
        printCommand();
        fetch(pc + 1);
        if (breakpoint == (04000 | pc)) reason = Stop::Address;
        return;
    }
    printing = printMode == PRINT_MODE2 && !boot;
    if (printing) {
        event("command", pc, _RGK.data);
        printer.printTraceCommand(pc, _RGK);
    }
    decoder = _RGK.command.opCode;
    const unsigned a = _RGK.command.address;
    unsigned next = pc + 1;
    bool arithmetic = false;
    // Other operations replacing S establish fresh sign extension.
    if (decoder == 02 || (decoder >= 04 && decoder <= 015) ||
        decoder == 020 || decoder == 037) guard = -1;
    switch (decoder) {
    case 00: case 027: case 033: case 035: case 036: break; // K33
    case 01: case 02: case 03: case 04:
        _RGAU = operand();
        if (decoder == 01) add(_RGAU.dPrec);
        if (decoder == 02) S.value = _RGAU.dPrec;
        if (decoder == 03) add(-AdderWord(_RGAU.dPrec));
        if (decoder == 04) S.value = abs(S.value) - abs(_RGAU.dPrec);
        arithmetic = true;
        break;
    case 05: case 06:
        multiply(operand());
        arithmetic = true;
        break;
    case 07: return divide();
    case 010: {
        _RGAU = operand();
        DoubleCell value(S.value);
        value.setSign(_RGAU.dPrec.sign());
        S.value = value;
        _RGAU.dPrec = value; // T151–154, I3 replaces the sign source.
        negative = value.sign();
        break;
    }
    case 011: {
        const DoubleCell count(S.value);
        const unsigned n = (count.magnitude() >> 18) & 077;
        const uint64_t bits = _RGAU.data;
        _RGAU.data = n >= 36 ? 0 : count.sign() ? bits >> n : (bits << n) & (2*unit-1);
        S.value = _RGAU.dPrec;
        // T95, T98, T158 and T208: the zero detector has 35 inputs.
        // The shifted sign is latched separately.
        negative = shiftSignedZero ? !_RGAU.dPrec.magnitude() : !_RGAU.data;
        break;
    }
    case 012: case 013: case 014: {
        _RGAU = operand();
        Word_t bits;
        // T162–163: the fixed 36-pulse scan meets an odd short
        // operand in the low half. The final I4 copies the result to R.
        if ((a & 1) && !_RGK.command.addrLength) _RGAU.data >>= 18;
        bits.dPrec = S.value;
        if (decoder == 012) bits.data &= _RGAU.data;
        if (decoder == 013) bits.data |= _RGAU.data;
        if (decoder == 014) bits.data ^= _RGAU.data;
        _RGAU = bits;
        S.value = bits.dPrec;
        negative = decoder == 014 ? bits.data != 0 : bits.data == 0;
        break;
    }
    case 015: return normalize();
    case 016: {
        if (protect) {
            reason = Stop::WriteProtected;
            return;
        }
        Word_t word;
        word.dPrec = S.value;
        // T68, T168, T171. The sign latch controls inversion of
        // the fraction, but the overflow position goes directly to bit 36.
        word.dPrec.setSign(S.value.sign() & 1);
        store(a, word, _RGK.command.addrLength);
        negative = S.value.sign() >> 1;
        break;
    }
    case 017:
        _RGAU = operand();
        negative = !_RGAU.dPrec.magnitude();
        break;
    case 020: {
        Word_t w;
        w.dPrec.setMagnitude(uint64_t(a) << 18);
        w.dPrec.setSign(_RGK.command.addrLength);
        _RGAU = w; // T129, address transfer through R
        S.value = w.dPrec;
        arithmetic = true;
        break;
    }
    case 021: if (negative) next = a; break;
    case 022: boot = false; next = a; break;
    case 023: if (switches & (1 << _RGK.triplets.t1)) ++next; break;
    case 024: {
        // Bit 12 of the complemented counter encodes the stride.
        const unsigned remaining = ~counter & 03777;
        if (loopActive && remaining) {
            const unsigned stride = counter & 04000 ? 1 : 2;
            counter = (counter & 04000) | ((counter + stride) & 03777);
            next = a;
        }
        break;
    }
    case 025:
        loopActive = true;
        counter = ~_RGK.data & 07777;
        break;
    case 026:
        _RGAU = operand();
        add(_RGAU.dPrec); // Same as 01 with φ inhibited.
        negative = S.value.sign() >> 1;
        break;
    case 030: {
        const auto half = drum[a / 2][1 + a % 2];
        const int magnitude = half.data & 0377777;
        finish(next, false, half.value.sign ? -magnitude : magnitude);
        return;
    }
    case 031:
        total = transferred = 0;
        cursor = a;
        full = _RGK.command.addrLength;
        if (boot) {
            pc = 1;
            setCommand(010002);
        } else {
            phase = Phase::Select;
            fetch(next);
            setRegSCHK(next + 1);
        }
        phase = Phase::Select;
        return;
    case 032: {
        Word_t w;
        w.dPrec = S.value;
        event("result", pc, w.data);
        printer.printResult(w);
        break;
    }
    case 034:
        event("feed", pc, 0);
        printer.lineFeed();
        break;
    case 037:
        _RGAU = operand();
        S.value = _RGAU.dPrec;
        negative = S.value.sign() >> 1;
        event("halt", pc, _RGAU.data);
        reason = Stop::Halt;
        break;
    default:
        reason = Stop::InvalidCommand;
        return;
    }
    if (arithmetic) negative = S.value.sign() >> 1;
    // T127–129, T133. I5 writes the result sign to the shared latch.
    if (decoder == 01 || decoder == 03 || decoder == 04 || decoder == 026)
        _RGAU.dPrec.setSign(negative);
    finish(next, arithmetic && (S.value.sign() == 1 || S.value.sign() == 2));
}

bool URAL::CPU::tact()
{
    if (reason != Stop::None) return false;
    ++ticks;
    event("selected", original, counter);
    event("execute", pc, _RGK.data);
    advance();
    if (trace) {
        const auto s = snapshot();
        *trace << std::dec << ticks << " state " << std::oct << s.pc << ' '
               << s.command << ' ' << s.decoder << ' ' << s.accumulator << ' '
               << s.reg << ' ' << s.status << ' ' << int(phase) << ' '
               << int(reason) << ' ' << original << ' ' << counter << std::dec << '\n';
    }
    return reason == Stop::None;
}

void URAL::CPU::singleStep()
{
    if (boot || transferring() || (phase == Phase::Ready && printMode != PRINT_MODE1 && _RGK.command.opCode == 031)) {
        reason = Stop::GroupStep;
        return;
    }
    start();
    if (tact()) reason = Stop::Step;
}
