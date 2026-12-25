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

#include <cstdlib>
#include <iomanip>
#include <string>
#include <istream>
#include <cassert>
#include <cstring>
#include <ctime>

#include <iostream>
#include <bitset>
#include <stdexcept>

#include "ural.hpp"

URAL::Word::Word(int64_t value) :
dPrec(value)
{
}

URAL::HalfWord
URAL::Word::operator[](uint8_t index) const
{
	assert((index > 0) && (index < 3));

	URAL::HalfWord result;

	if (index == 1)
		result.data = this->halfWords.most;
	else
		result.data = this->halfWords.least;

	return (result);
}

std::ostream&
operator<<(std::ostream &stream, const URAL::Word_t &word)
{
	char sign;

	stream << "Данные: " <<
	    std::hex << word.data << '\n' <<
	    u8"Слово двойной точности: ";
	if (word.dPrec.sign())
		sign = '-';
	else
		sign = '+';
	stream << sign << word.dPrec.magnitude() << '\n' <<
	    u8"Восьмеричные триплеты: " << std::oct <<
	    sign <<
        word.triplets.t12 << ' ' <<
	    word.triplets.t11 << ' ' <<
	    word.triplets.t10 << ' ' <<
	    word.triplets.t9 << ' ' <<
	    word.triplets.t8 << ' ' <<
	    word.triplets.t7 << ' ' <<
	    word.triplets.t6 << ' ' <<
	    word.triplets.t5 << ' ' <<
	    word.triplets.t4 << ' ' <<
	    word.triplets.t3 << ' ' <<
	    word.triplets.t2 << ' ' <<
	    word.triplets.t1 << '\n' <<
	    u8"Десятичные квартеты: " << std::dec <<
	    sign <<
	    word.quartets.q8 << ' ' <<
	    word.quartets.q7 << ' ' <<
	    word.quartets.q6 << ' ' <<
	    word.quartets.q5 << ' ' <<
	    word.quartets.q4 << ' ' <<
	    word.quartets.q3 << ' ' <<
	    word.quartets.q2 << ' ' <<
	    (word.quartets.q1 << 1) << ' ' << '\n';

	return (stream);
}

std::ostream&
operator<<(std::ostream &stream, const URAL::HalfWord_t &word)
{
	char sign;

	stream << "Данные: " <<
	    std::hex << word.data << '\n' <<
	    u8"Слово обычной точности: ";
	if (word.value.sign)
		sign = '-';
	else
		sign = '+';
	stream << sign << word.value.module << '(' << double(word.sPrec) << ')' << '\n' <<
	    u8"Восьмеричные триплеты: " << std::oct <<
	    word.triplets.t6 << ' ' <<
	    word.triplets.t5 << ' ' <<
	    word.triplets.t4 << ' ' <<
	    word.triplets.t3 << ' ' <<
	    word.triplets.t2 << ' ' <<
	    word.triplets.t1 << '\n' <<
	    u8"Команда:\n" << u8"\tпризнак переадресации: " << word.command.indexFlag <<
	    u8" код операции: " << word.command.opCode << u8" признак длины ячейки: " <<
	    word.command.addrLength << u8" адрес: " << word.command.address;

	return (stream);
}

URAL::Adder::Adder(AdderWord val) :
value(val)
{
}

URAL::Adder&
    URAL::Adder::operator=(const Adder &other)
{
	this->data = other.data;

	return (*this);
}


URAL::PunchTape::PunchTape()
{
}

URAL::PunchTape::~PunchTape()
{
}

void
URAL::PunchTape::loadData(const uint8_t *data, size_t size)
{
	URAL::Number  buffer;
	size_t position;

	_data.clear();
    position = 0;
	position = 0;
	while (size >= position+11) {
		for (int i=0; i<11; ++i)
			buffer.data[i] = data[position+i];
		_data.push_back(buffer);
		position += 11;
	}
}

void
URAL::PunchTape::saveData(uint8_t *data, size_t size)
{
	int position;

	position = 0;
	for (URAL::Number &number : _data) {
		for (unsigned i=0; i<11; ++i) {
			assert(position+i < size);
			data[position+i] = number.data[i];
		}
		position += 11;
	}
}

URAL::TapeError URAL::PunchTape::load(std::istream &input)
{
    Numbers frames;
    std::string line;
    while (std::getline(input, line)) {
        if (!line.empty() && line.back() == '\r') line.pop_back();
        if (line.empty() || line[0] == '#') continue;
        if (line.size() != 11 || line.find_first_not_of("0123456789") != std::string::npos)
            return TapeError::Malformed;
        Number frame;
        for (unsigned i=0; i<11; ++i) frame.data[i] = line[i]-'0';
        if ((frame.data[0] != 8 && frame.data[0] != 0) ||
            (frame.data[1] != 0 && frame.data[1] != 2 && frame.data[1] != 4))
            return TapeError::Malformed;
        frames.push_back(frame);
    }
    if (input.bad() || frames.empty()) return TapeError::Unavailable;
    _data.swap(frames);
    position = 0;
    return TapeError::None;
}

URAL::TapeError URAL::PunchTape::searchZone(unsigned zone)
{
    if (_data.empty()) return TapeError::Unavailable;
    if (zone > 0177) return TapeError::Malformed;
    for (size_t i=0; i<_data.size(); ++i) {
        if (_data[i].data[1] != 2) continue;
        if (_data.size()-i < 3) return TapeError::Malformed;
        const unsigned high = _data[i].data[5];
        const unsigned mid = _data[i+1].data[5], low = _data[i+2].data[5];
        if (high < 2 || high > 3 || mid > 7 || low > 7) return TapeError::Malformed;
        if ((high-2)*64 + mid*8 + low != zone) continue;
        position = i+3;
        // The printed header includes two blank marker intervals. Early
        // .upt examples also exist with the program immediately after the ID.
        auto blank = [](const Number &n) {
            for (unsigned j=1; j<11; ++j) if (n.data[j]) return false;
            return true;
        };
        if (position+1 < _data.size() && blank(_data[position]) && blank(_data[position+1]))
            position += 2;
        return TapeError::None;
    }
    return TapeError::MissingZone;
}

URAL::TapeError URAL::PunchTape::readHalfWord(HalfWord_t &h)
{
    if (position >= _data.size() || _data[position].data[1] == 2) return TapeError::ShortZone;
    const auto &f = _data[position++].data;
    h.data = 0;
    for (unsigned i=2; i<=7; ++i) h.data = (h.data << 3) | (f[i] & 7);
    if (f[1] == 4) h.bits.b18 = 1;
    return TapeError::None;
}

URAL::TapeError URAL::PunchTape::readWord(Word_t &word)
{
    if (position >= _data.size() || _data[position].data[1] == 2) return TapeError::ShortZone;
    const auto &f = _data[position].data;
    if (f[10] & 1) return TapeError::Malformed;
    uint64_t packed = 0;
    for (unsigned i=2; i<=10; ++i) packed = (packed << 4) | f[i];
    word.data = packed >> 1;
    word.bits.b36 = f[1] == 4;
    ++position;
    return TapeError::None;
}

URAL::TapeError URAL::MagneticTape::load(std::istream &input)
{
    decltype(zones) parsed;
    std::vector<unsigned> *data = nullptr;
    std::string line;
    while (std::getline(input, line)) {
        if (!line.empty() && line.back() == '\r') line.pop_back();
        bool header = line.compare(0, 5, "zone ") == 0;
        if (header) line.erase(0, 5);
        if (line.find_first_not_of("01234567") != std::string::npos)
            return TapeError::Malformed;
        if (header) {
            if (line.size() != 4 || (data && data->empty())) return TapeError::Malformed;
            unsigned key = std::stoul(line, nullptr, 8);
            if ((key & ~01177u) || parsed.count(key)) return TapeError::Malformed;
            data = &parsed[key];
        } else {
            if (!data || (line.size() != 6 && line.size() != 12) ||
                data->size() + line.size()/6 > 2048) return TapeError::Malformed;
            for (size_t i = 0; i < line.size(); i += 6)
                data->push_back(std::stoul(line.substr(i, 6), nullptr, 8));
        }
    }
    if (!input.eof() || input.bad() || !data || data->empty()) return TapeError::Malformed;
    zones.swap(parsed);
    writable = dirty = false;
    ready = false;
    return TapeError::None;
}

URAL::TapeError URAL::MagneticTape::replaceZone(unsigned key, const std::vector<unsigned> &data)
{
    if (!writable) return TapeError::ReadOnly;
    if ((key & ~01177u) || data.empty() || data.size() > 2048) return TapeError::Malformed;
    for (auto half : data) if (half > 0777777) return TapeError::Malformed;
    zones[key] = data;
    ready = false;
    dirty = true;
    return TapeError::None;
}

bool URAL::MagneticTape::save(std::ostream &out) const
{
    if (zones.empty()) return false;
    out << std::oct << std::setfill('0');
    for (const auto &entry : zones) {
        out << "zone " << std::setw(4) << entry.first << '\n';
        const auto &data = entry.second;
        for (size_t i = 0; i < data.size(); ++i) {
            out << std::setw(6) << data[i];
            if (i % 2 || i+1 == data.size()) out << '\n';
        }
    }
    return out.good();
}

URAL::TapeError URAL::MagneticTape::searchZone(unsigned key)
{
    ready = false;
    if (key & ~01177u) return TapeError::Malformed;
    if (zones.empty()) return TapeError::Unavailable;
    if (!zones.count(key)) return TapeError::MissingZone;
    selected = key;
    cursor = 0;
    ready = true;
    return TapeError::None;
}

URAL::TapeError URAL::MagneticTape::readWord(Word_t &word)
{
    if (!ready) return TapeError::Unavailable;
    const auto &data = zones.at(selected);
    if (cursor + 2 > data.size()) return TapeError::ShortZone;
    word.data = (uint64_t(data[cursor]) << 18) | data[cursor+1];
    cursor += 2;
    return TapeError::None;
}

URAL::TapeError URAL::MagneticTape::readHalfWord(HalfWord_t &half)
{
    if (!ready) return TapeError::Unavailable;
    const auto &data = zones.at(selected);
    if (cursor >= data.size()) return TapeError::ShortZone;
    half.data = data[cursor++];
    return TapeError::None;
}
