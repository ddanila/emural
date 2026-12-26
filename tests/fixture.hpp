// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include "ural_cpu.hpp"

struct Devices : URAL::IPrintDevice, URAL::IExtMemoryDevice {
	void printWord(URAL::Word_t) override {}
	void printCommand(uint16_t, URAL::HalfWord_t) override {}
	void printResult(URAL::Word_t) override {}
	void lineFeed() override {}
	void searchZone(uint8_t) override {}
	URAL::Word_t readWord() override { return {}; }
	bool readHalfWord(URAL::HalfWord_t &) override { return false; }
};
