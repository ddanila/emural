// SPDX-License-Identifier: GPL-3.0-or-later
// Zhdanyuk p. 10, Smolnikov p. 120, Krinitsky et al. table 8.1 p. 259.
#include "fixture.hpp"

int main()
{
	Devices devices;
	URAL::CPU cpu(devices, devices);
	for (auto word : {0123ULL, 0ULL, 0400000000123ULL}) {
		cpu.reset();
		cpu.clearDrum();
		cpu.setRegSCHK(0131);
		cpu._RGK.data = 0377422;
		cpu.drum[03422 / 2].data = word;
		cpu.drum[0132 / 2].halfWords.most = 0220011;
		cpu.start();
		if (cpu.tact())
			return 1;
		if (cpu.regSCHK() != 0132 || cpu._RGK.data != 0220011 ||
		    cpu._RGAU.data != word || cpu.S.value.sign() != (word >> 35 ? 3 : 0) ||
		    cpu.S.value.magnitude() != ((word >> 35 ? ~word : word) & 0377777777777ULL) ||
		    cpu.omega() != bool(word >> 35))
			return 2;
	}
	return 0;
}
