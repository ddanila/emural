// SPDX-License-Identifier: GPL-3.0-or-later
// Technical description, vol. 2, p. 36, rows 1–7 (scan 37).
#include "fixture.hpp"

int main()
{
	Devices devices;
	URAL::CPU cpu(devices, devices);
	cpu.reset();
	cpu.clearDrum();
	cpu.setPhiBlock(true);
	cpu.S.value.setSign(3);
	cpu.S.value.setMagnitude(0057513053055ULL);
	cpu.drum[0100 / 2].data = 0757513053057ULL;
	cpu._RGK.data = 0014100;
	cpu.start();
	if (!cpu.tact() || cpu.S.value.sign() != 2 ||
	    cpu.S.value.magnitude() != 0077777777776ULL || !cpu.phi())
		return 2;
	return cpu.omega() ? 0 : 1;
}
