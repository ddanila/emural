"""Yushchenko VI §§5–6. Printed instruction sequences with concrete octal data."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import ural
import era
from replay import execute

# Y225–228. Use addition for theta unless operand order matters (8,11,12).
# Unless otherwise indicated a=100, b=110, c=120, temporary=160.
# The separate target column checks the effective destination of stores.
data = {
    0o100: 0o200,
    0o110: 0o300,
    0o120: 0o400,
    0o130: 0o500,
    0o200: 0o210,
    0o210: 0o220,
    0o220: 0o230,
    0o230: 0o240,
    0o300: 0o310,
    0o310: 0o320,
    0o320: 0o330,
    0o510: 0o520,
    0o420: 0o430,
    0o430: 0o440,
    0o500: 0o510,
    0o530: 0o540,
    0o600: 0o610,
    0o520: 0o530,
    0o610: 0o620,
    0o620: 0o630,
}
cases = {
    1: ("MOD 100; LOAD 110", 0o320),
    2: ("MOD 100; LOAD 0", 0o210),
    3: ("MOD 100; STORE 100", None, 0o300),
    4: ("MOD 100; STORE 0", None, 0o200),
    5: ("CONST 100", 0o100),
    6: ("LOAD 100", 0o200),
    7: ("CONST 100; ADD 110", 0o400),
    8: ("CONST 100; STORE 160; LOAD 110; SUB 160", 0o200),
    9: ("CONST 100; MOD 110; ADD 0", 0o410),
    10: ("CONST 100; MOD 110; ADD 120", 0o530),
    11: ("CONST 110; STORE 160; MOD 100; LOAD 0; SUB 160", 0o100),
    12: ("CONST 120; STORE 160; MOD 100; LOAD 110; SUB 160", 0o200),
    13: ("LOAD 100; ADD 110", 0o500),
    14: ("LOAD 100; MOD 110; ADD 0", 0o510),
    15: ("MOD 100; LOAD 0; ADD 110", 0o510),
    16: ("MOD 100; LOAD 110; ADD 120", 0o720),
    17: ("MOD 100; LOAD 0; MOD 110; ADD 0", 0o520),
    18: ("MOD 100; LOAD 110; MOD 120; ADD 130", 0o1060),
    19: ("MOD 100; MOD 0; LOAD 0", 0o220),
    20: ("MOD 100; MOD 0; MOD 0; LOAD 0", 0o230),
    21: ("MOD 100; MOD 100; LOAD 110", 0o430),
    22: ("LOAD 100; ADD 110; STORE 160; MOD 160; LOAD 0", 0o510),
    23: ("LOAD 100; ADD 110; STORE 160; MOD 160; LOAD 100", 0o610),
    24: ("CONST 120; REG 100; MAC 110", 0o120 + 0o40000),
    25: ("LOAD 120; REG 100; MAC 110", 0o10000 + 0o40000),
    26: ("LOAD 100; MUL 110; REG 120; MAC 130", 0o40000 + 0o2000),
    27: ("STORE 100", None, 0o100),
    28: ("MOD 100; STORE 110", None, 0o310),
    29: ("MOD 100; STORE 0", None, 0o200),
    30: ("MOD 100; MOD 110; STORE 120", None, 0o440),
    31: (
        "STORE 160; LOAD 100; ADD 110; STORE 161; LOAD 160; MOD 161; STORE 120",
        None,
        0o620,
    ),
    32: ("MOD 100; MOD 0; STORE 0", None, 0o210),
    33: ("MOD 100; MOD 0; MOD 0; STORE 0", None, 0o220),
}


def check(label, code, inputs, expected):
    start, m, _ = ural.assemble(".org 0020\n" + code.replace(";", "\n") + "\nHALT 0")
    assert not m.keys() & inputs.keys()
    for ext, state, out in execute(start, {**m, **inputs}):
        for a, v in expected.items():
            assert out[a] == v, (label, ext, oct(a), oct(out[a]), oct(v))
        assert not state["printer"]


products = {0o100: 0o200000, 0o110: 0o100000, 0o120: 0o10000, 0o130: 0o100000}
assert set(cases) == set(range(1, 34))
for row, (code, value, *target) in cases.items():
    if target:
        check(row, "CONST 777;" + code, data, {target[0]: 0o777})
    else:
        check(
            row,
            code + ";STORE 170",
            products if row in (24, 25, 26) else data,
            {0o170: value},
        )
# Y227 row 25 prints d in the register instruction but a in the expression.
check("25 literal", "LOAD 120; REG 130; MAC 110; STORE 170", products, {0o170: 0o30000})
check(
    "26 II",
    "CONST 0; REG 100; MAC 110; REG 120; MAC 130; STORE 170",
    products,
    {0o170: 0o42000},
)
print("Y225–228 address forms 1–33 passed")

# Y211. Equality creates minus zero, so the final increment to +1 exits.
check(
    "counter",
    "CONST 4003; STORE 100; body: CONST 1; ADD 101; STORE 101; CONST 1; ADD 100; STORE 100; JNZ body",
    {},
    {0o100: 1, 0o101: 4},
)
check(
    "Y213 squares",
    "CONST 0; BEGIN 2; r: -REG 102; -MAC 102; LOOP r; STORE 104",
    {0o100: 0o200000, 0o101: 0o100000, 0o102: 0o40000},
    {0o104: 0o124000},
)
check(
    "Y215 signed shift",
    "LOAD 100; DIFF 0; STORE 102; CONST 3; REG 102; SHIFT; SIGN 100; STORE 102",
    {0o100: 0o401234},
    {0o102: 0o412340},
)
check(
    "Y218 stride 3",
    "CONST 0; BEGIN 11; r: -SUM 111; LOOP l; l: LOOP m; m: LOOP r; STORE 112",
    {0o100: 1, 0o103: 2, 0o106: 4, 0o111: 0o10},
    {0o112: 0o17},
)
check(
    "Y222 reversed products",
    "CONST 0; BEGIN 2; r: -REG 102; -BEGIN 2; -MAC 102; -BEGIN 2; LOOP r; STORE 104",
    {0o100: 0o200000, 0o101: 0o100000, 0o102: 0o40000},
    {0o104: 0o60000},
)

# Y219. A generated BEGIN occupies k+6, becoming a fall-through LOOP
# when the last iteration subtracts more than the starting count.
entry, mem, _ = ural.assemble("""
.org 0020
k: BEGIN 0060
r: -CONST 4077
ADD k
STORE slot
-LOAD 0571
-STORE 0570
slot: .half 0
LOOP r
HALT 0
""")
for i in range(4):
    mem[0o511 + 0o20 * i] = 1 << i
for _, state, out in execute(entry, mem, mutable={0o26}):
    assert [out[0o510 + 0o20 * i] for i in range(4)] == [1, 2, 4, 8]
    assert out[0o26] == 0o247761

# Y223 original modifier example, including the published addresses.
entry, mem, _ = ural.assemble("""
.org 0300
MOD 0100
SUB 4170
STORE 4160
HALT 0
.org 0100
.half 000402
.org 0572
.word 012345670123
""")
for _, state, out in execute(entry, mem):
    assert out[0o301] == 0o034170
    assert (out[0o160] << 18) | out[0o161] == 0o412345670123
print("Y211–223 signed counters, products, shifts, strides and modification passed")

# Compare Y216 with the current CPU without assigning authority to either
# reading. The stored S is measured directly, including its low 18 bits.
entry, mem, _ = ural.assemble("""
.org 0020
LOAD @100
AND 103
STORE @110
HALT 0
.org 0100
.word 377777703707
.org 0103
.half 777777
""")
for _, state, out in execute(entry, mem):
    observed = (out[0o110] << 18) | out[0o111]
    assert observed == 0o377777000000 and observed != 0o000000703707
print("Y216 odd AND discrepancy reproduced")

# Y169. The four address digits straddle two short cells. The example
# stream is synthetic. Zero padding remains visible in the raw decoding.
tokens = "prime prime addr=7256 store addr=0011 dot halt end".split()
words = era.pack(tokens)
assert words == [0o212117, 0o725616, 0o170011, 0o153730]
assert list(era.unpack(words)) == list(era.fields(tokens))
assert era.pack(["number=7777", "float", "fixed"]) == [0o407777, 0o444500]
assert len(era.pack(["00"] * (3 * 0o440))) == 0o440
for invalid in (["00"] * (3 * 0o440 + 1), ["addr=1288"], ["number=1"], ["100"]):
    try:
        era.pack(invalid)
    except ValueError:
        continue
    raise AssertionError("invalid input accepted")
print("Y168–170 Эра six-bit field checks passed")

# Y72. A concrete realization of the address-language vector sum,
# using seven full cells with short offsets 0,2,...,12 (octal).
vectors = {}
expected = {}
for i in range(7):
    vectors[0o101 + 2 * i] = i + 1
    vectors[0o201 + 2 * i] = 2 * i + 1
    expected[0o300 + 2 * i] = 0
    expected[0o301 + 2 * i] = 3 * i + 2
check(
    "Y72",
    "BEGIN 4014; r: -LOAD 4114; -ADD 4214; -STORE 4314; LOOP r",
    vectors,
    expected,
)
print("Y72 full-word vector traversal passed")
