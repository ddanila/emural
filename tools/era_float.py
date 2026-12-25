"""Exact rational oracle and direct-code conversions for Y174 and Y195–196."""

from fractions import Fraction

SIGN = 1 << 35
UNIT = 1 << 28


def split(word):
    if not 0 <= word < 2 * SIGN:
        raise ValueError("not a Ural word")
    return word & ~127, -(word & 63) if word & 64 else word & 63


def join(m, e):
    if abs(e) > 63:
        raise OverflowError("packed exponent")
    if not 0 <= m < 2 * SIGN:
        raise ValueError("invalid mantissa")
    return (m & ~127) | (64 if e < 0 else 0) | abs(e)


def unpack(word):
    m, e = split(word)
    return Fraction((m & (SIGN - 1)) * (-1 if m & SIGN else 1), SIGN) * Fraction(2) ** e


def pack(value):
    v = abs(Fraction(value))
    if not v:
        return 0
    e = v.numerator.bit_length() - v.denominator.bit_length()
    if v >= Fraction(2) ** e:
        e += 1
    return join((SIGN if value < 0 else 0) | (int(v * UNIT / Fraction(2) ** e) << 7), e)


def interpret(code, memory, offset=0):
    """Run the body after the three entry commands. Memory holds full words by address."""
    a = r = delta = 0
    for cmd in code:
        if not cmd:
            return
        if cmd & 0o400000:
            cmd = (cmd & 0o377777) - offset
        op, addr = divmod(cmd + delta, 4096)
        delta = 0
        if op == 0o30:
            d = memory[addr]
            delta = -(d & 0o377777) if d & 0o400000 else d
        elif op == 0o16:
            memory[addr] = a
        elif op == 2:
            a = memory[addr]
        elif op == 0o17:
            r = memory[addr]
        else:
            x, y = unpack(a), unpack(memory[addr])
            if op == 1:
                value = x + y
            elif op == 3:
                value = x - y
            elif op == 4:
                value = abs(x) - abs(y)
            elif op == 5:
                value = x + unpack(r) * y
            elif op == 6:
                value = x * y
            elif op == 7:
                value = x / y
            else:
                raise ValueError(f"unknown floating opcode {op:o}")
            a = pack(value)
    raise ValueError("missing floating terminator")


def to_pq(word):
    """Smolnikov order in an 18-bit half and signed full mantissa."""
    m, e = split(word)
    return (0o400000 if e < 0 else 0) | abs(e), m


def from_pq(p, q):
    if not 0 <= p <= 0o777777:
        raise ValueError("invalid short exponent")
    return join(q, -(p & 0o377777) if p & 0o400000 else p)
