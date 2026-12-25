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

#ifndef URAL_CPU_HPP
#define URAL_CPU_HPP

#include "ural.hpp"

/**
 * @brief Процессор Урал-1 (АУ и УУ)
 */
class URAL::CPU
{
public:
    enum class Direction { None, Punched, Playback, Record };
    enum class Phase { Ready, Divide2, Divide3, Divide4, Select, Search, Transfer, Normalize2 };
    enum class Stop { None, Manual, Step, Address, Overflow, Halt, Tape,
                      InvalidCommand, GroupStep, WriteProtected };
    struct Snapshot {
        uint64_t ticks, accumulator, reg, control;
        unsigned pc, command, decoder, status, debug, zone;
        Phase phase;
        Stop reason;
        TapeError tapeError;
        unsigned original, counter;
        Direction direction;
        unsigned head, transferred, total;
        bool recording;
    };

    CPU(IPrintDevice&, IExtMemoryDevice&);
    void setShiftSignedZero(bool enabled) { shiftSignedZero = enabled; }
    bool setMagnetic(MagneticTape *device) {
        if (phase == Phase::Transfer && direction != Direction::Punched) return false;
        magnetic = device;
        return true;
    }
    void setMagneticStop(bool on) { magneticStop = on; }
    void setMagneticInhibit(bool on) { magneticInhibit = on; }
    Snapshot snapshot() const;
    void setTrace(std::ostream *stream) { trace = stream; }
    void start() { reason = Stop::None; }
    void stop() { reason = Stop::Manual; }
    void reset();
    void initialStart();
    bool tact();
    void singleStep();
    void clearDrum();
    void skip() { if (phase == Phase::Ready) setCommand(0); }
    void setCommand(unsigned bits) { original = _RGK.data = bits & 0777777; }
    void position(unsigned address) { fetch(address); }
    void enter(Word_t word) { _RGAU = word; S.value = word.dPrec; guard = -1; }
    void printAdder();
    void printCommand();
    void setPrintMode(PrintMode mode) { printMode = mode; }
    void setRegSCHK(uint16_t value) { pc = value & 03777; }
    uint16_t regSCHK() const { return pc; }
    uint16_t regDSHK() const { return decoder; }
    uint16_t statusRegister() const;
    bool omega() const { return negative; }
    bool phi() const { return overflow; }
    void clearPhi() { overflow = false; }
    void setPhiBlock(bool value) { blockPhi = value; }
    void setPhiStop(bool value) { stopPhi = value; }
    void setRepeat(bool value) { repeat = value; }
    void setHold(bool value) { hold = value; }
    void setWriteProtect(bool value) { protect = value; }
    void setTapeStop(bool value) { tapeStop = value; }
    void setControlSwitchRegister(uint8_t value) { switches = value; }
    void setAddressBlock(uint16_t value) { breakpoint = value; }
    void setControlRegisterAddress(size_t value) { control = (value & 03777) / 2; }
    const Word_t &controlRegister() const { return drum[control]; }

    Word_t _RGAU;
    Word_t drum[drumWordsNumber];
    HalfWord_t _RGK;
    Adder S{0};

private:
    IPrintDevice &printer;
    IExtMemoryDevice &reader;
    MagneticTape *magnetic = nullptr;
    Direction direction = Direction::None;
    bool magneticStop = false, magneticInhibit = false;
    unsigned transferred = 0, total = 0;
    std::vector<unsigned> pending;
    bool shiftSignedZero = true;
    std::ostream *trace = nullptr;
    Phase phase = Phase::Ready;
    Stop reason = Stop::Manual;
    TapeError error = TapeError::None;
    PrintMode printMode = PRINT_NONE;
    unsigned pc = 0, decoder = 0, control = 0, switches = 0, breakpoint = 0;
    bool negative = false, overflow = false, blockPhi = false, stopPhi = false;
    bool loopActive = false, repeat = false, hold = false, protect = false, tapeStop = false;
    bool boot = false, full = false, printing = false;
    unsigned original = 0, counter = 0;
    unsigned cursor = 0, last = 0, zone = 0;
    uint64_t ticks = 0;
    struct Division {
        uint64_t divisor = 0, quotient = 0;
        int64_t remainder = 0;
        bool minus = false, excess = false;
    } division;

    bool transferring() const { return phase >= Phase::Select && phase <= Phase::Transfer; }
    int exponent = 0;
    void normalize();
    // A freshly loaded fraction has six copies of its sign below bit 1.
    int guard = -1;
    void add(AdderWord rhs);
    void advance();
    void fetch(unsigned address, int modifier = 0);
    void finish(unsigned next, bool excess = false, int modifier = 0);
    void transfer();
    void divide();
    void multiply(Word_t operand);
    Word_t operand() const;
    void store(unsigned address, Word_t word, bool whole);
    void event(const char*, uint64_t, uint64_t);
};

#endif
