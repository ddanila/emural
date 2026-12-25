"""Read Smolnikov relative listings and prepare an EMURAL logarithm job."""

import argparse
import re
from pathlib import Path

import ural

LIB = Path(__file__).resolve().parents[1] / "library"
UNIT = 1 << 35
ENTRY = 0o20


def parse(text, origin=0):
    halves = []
    for line in text.splitlines():
        if not re.fullmatch("[0-3][0-7]{3}( [0-7]{6}){1,8}", line):
            raise ValueError(f"bad octal row {line!r}")
        addr, *values = map(lambda t: int(t, 8), line.split())
        if addr != origin + len(halves):
            raise ValueError("non-contiguous listing")
        halves.extend(values)
    if len(halves) < 8 or len(halves) % 2 or len(halves) > 2048:
        raise ValueError("invalid listing length")
    return halves


def words(halves):
    return [(hi << 18) | lo for hi, lo in zip(halves[::2], halves[1::2])]


def checksum(data):
    # Independent model of 20 0000 / indexed 26 / 16 in the emulator.
    total = sum(v if v < UNIT else UNIT - v for v in data)
    modulus = 256 * UNIT - 1
    raw = (total * 64) % modulus
    if not raw and any(data):
        raw = modulus  # negative zero
    raw >>= 6
    fraction = raw if raw < 2 * UNIT else ~raw
    return (raw & UNIT) | (fraction % UNIT)


def targets(masks, last, span):
    # M255–257. S1 is nearest the range pair. A continuation has
    # 34 selection bits followed by a one that prevents early exhaustion.
    if not 0 <= span <= last < 2048:
        raise ValueError("invalid relocation interval")
    pending = span + 1
    result = []
    for mask in reversed(masks):
        if not pending or not 0 < mask < UNIT or (pending > 34 and not mask & 1):
            raise ValueError("bad relocation mask")
        for bit in range(34, 34 - min(34, pending), -1):
            # 3756 changes masks on zero magnitude before testing the sign.
            if not (mask & ((1 << bit) - 1)):
                raise ValueError("premature mask exhaustion")
            # At the last target LOOP 3761 falls through to 3762 even
            # with a clear bit (M307, floating cube root at 0047).
            if pending == 1 or mask & (1 << bit):
                result.append(last - pending + 1)
            pending -= 1
    if pending or not result or (result[0], result[-1]) != (last - span, last):
        raise ValueError("mask and interval disagree")
    return result


def relocate(h, length, base, reserved=()):
    if length <= 0 or length % 2 or length + 6 > len(h) or len(h) % 2:
        raise ValueError("bad body size")
    if base < 0 or base % 2 or base + len(h) > 0o3710:
        raise ValueError("invalid placement or scratch overlap")
    if set(range(base, base + len(h))).intersection(reserved):
        raise ValueError("overlap with caller or input")
    data = words(h)
    actual = checksum(data[:-1])
    if actual != data[-1]:
        raise ValueError(f"checksum {actual:012o} differs from {data[-1]:012o}")
    selected = targets(data[length // 2 : -2], *h[-4:-2])
    if selected[-1] >= length:
        raise ValueError("relocation outside body")
    body = h[:length]
    for i in selected:
        if (body[i] & 0o3777) >= length:
            raise ValueError(f"nonlocal relocation at {i:04o}")
        body[i] += base
    return dict(enumerate(body, base))


def reviewed_log():
    return parse((LIB / "log32.oct").read_text(encoding="ascii"))


def job(inputs, base):
    if not inputs or any(not 0 <= x < 2 * UNIT for x in inputs):
        raise ValueError("expected direct-code 36-bit inputs")
    # M281 call sequence, followed by PRINT at the return address.
    start = ENTRY + 5 * len(inputs) + 1
    start += start % 2
    if start + 2 * len(inputs) > 0o3710:
        raise ValueError("caller too large")
    caller = {}
    for i, x in enumerate(inputs):
        pc, a = ENTRY + 5 * i, start + 2 * i
        seq = [0o200000 + pc + 4, 0o163771, 0o024000 + a, 0o220000 + base, 0o320000]
        caller.update(enumerate(seq, pc))
        caller[a], caller[a + 1] = x >> 18, x & 0o777777
    caller[ENTRY + 5 * len(inputs)] = 0o370000
    caller.update(relocate(reviewed_log(), 0o54, base, caller))
    return caller


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("inputs", nargs="+", help="octal 36-bit direct words")
    p.add_argument("--base", default="1200")
    p.add_argument("-o", type=Path, required=True, help=".mem or .upt")
    args = p.parse_args()
    try:
        mem = job(
            [ural.number(x, 2 * UNIT - 1) for x in args.inputs],
            ural.number(args.base, 0o3777),
        )
        if args.o.suffix not in (".mem", ".upt"):
            raise ValueError("expected .mem or .upt output")
        writer = ural.tape if args.o.suffix == ".upt" else ural.image
        args.o.write_text(writer(ENTRY, mem))
    except (ValueError, OSError) as exc:
        p.error(str(exc))
