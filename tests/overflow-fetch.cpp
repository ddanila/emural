// SPDX-License-Identifier: GPL-3.0-or-later
// Zhdanyuk pp. 6–7. Use 1/2 divided by 1/4 to trigger overflow.
#include "fixture.hpp"

int main()
{
	Devices devices;
	URAL::CPU cpu(devices, devices);
	for (bool block : {true, false})
		for (bool stop : {false, true}) {
			cpu.reset();
			cpu.clearDrum();
			cpu.setRegSCHK(0303);
			cpu._RGK.data = 0076242;
			cpu.S.value.setMagnitude(0200000000000ULL);
			cpu.drum[02242 / 2].data = 0100000000000ULL;
			cpu.drum[0304 / 2].halfWords.most = 0220320;
			cpu.drum[0304 / 2].halfWords.least = 0027304;
			cpu.setPhiBlock(block);
			cpu.setPhiStop(stop);
			cpu.start();
			if (cpu.tact() != (block || !stop) || !cpu.phi())
				return 2;
			if (cpu.regSCHK() != (block ? 0304 : 0305) ||
			    cpu._RGK.data != (block ? 0220320 : 0027304))
				return 1;
		}
	return 0;
}
