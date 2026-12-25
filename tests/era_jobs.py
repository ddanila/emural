"""Cross-check translation, native recording, magnetic reload and final results."""

import json
import random
import subprocess
import sys
import tempfile
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import era
import era_float as fp
import era_host
import era_job as jobs
import era_source as source
import historical
import standard
import ural

runner = sys.argv[1]
extended = "--extended" in sys.argv
examples = Path("examples/era")
deck, _ = jobs.compiler()
assert jobs.compiler()[0] == deck


def run(text, suffix, mag=None):
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / ("job." + suffix)
        path.write_text(text)
        dump = Path(d) / "drum"
        cmd = [runner, path, "--dump-drum", dump, "--max-tacts", "100000"]
        if mag:
            medium = Path(d) / "program.umt"
            medium.write_text(mag)
            cmd += ["--magnetic", medium]
        st = json.loads(subprocess.check_output(cmd, timeout=10))
        assert st["reason"] == "halt" and not st["phi"], st
        return st, ural.parse(dump.read_text())[1]


def check(src, data, expected, printer=None, mag=False):
    zs, _ = source.encode(src)
    assert source.read(source.write(zs)) == zs
    _, m, inputs, outputs, loader = jobs.job(zs, data)
    result = jobs.verify(deck + jobs.punched(inputs), outputs, runner)
    if mag:
        jobs.verify(jobs.compiler(True)[0], outputs, runner, inputs)
    direct = run(ural.image(era_host.BASE, m), "mem")
    boot = run(loader, "upt", result)
    for st, out in (direct, boot):
        for a, v in expected.items():
            assert out[a] == v, (src, oct(a), oct(out[a]), oct(v))
        if printer is not None:
            assert st["printer"] == printer, st
    assert direct[0]["pc"] == boot[0]["pc"]
    return direct


def example(name):
    return (examples / (name + ".era")).read_text()


# Compare the seven programs with the independently assembled printed versions.
locations = {
    "sum": [0o100, 0o101],
    "horner": [0o103],
    "prefix": [0o103],
    "gather": [0o103],
    "stride": [0o101, 0o102, 0o120, 0o123, 0o126],
    "copy": [0o151, 0o165, 0o132],
    "sparse": [*range(0o121, 0o126), 0o141, 0o142, 0o143],
}
for name, e, m in historical.programs():
    if name not in locations:
        continue
    _, d = run(ural.image(e, m), "mem")
    check(
        example(name),
        {a: v for a, v in m.items() if a >= 0o100},
        {a: d[a] for a in locations[name]},
    )
check(
    example("vector"),
    {0o101 + 2 * i: i + 1 for i in range(7)}
    | {0o201 + 2 * i: 2 * i + 1 for i in range(7)},
    {0o301 + 2 * i: 3 * i + 2 for i in range(7)},
)
check(example("demo"), {}, {0o100: 10}, ["000012000000"], True)
_, m, _ = standard.job("sqrt", 0o100000000000)
check(
    example("sqrt"),
    {k: v for k, v in m.items() if k >= 0o60},
    {0o62: 0o200000},
    ["200000000000"],
)
print("Эра Y72, Y229–237, nested zones and Smolnikov call passed")

# Y225–228 in printed order. Row 25 follows the expression's a.
forms = [
    "'(0110 + '0100)",
    "''0100",
    "-> (0100 + '0100)",
    "-> '0100",
    "0100",
    "'0100",
    "0100 + '0110",
    "'0110 - (0100)",
    "0100 + ''0110",
    "0100 + '(0120 + '0110)",
    "''0100 - (0110)",
    "'(0110 + '0100) - (0120)",
    "'0100 + '0110",
    "'0100 + ''0110",
    "''0100 + '0110",
    "'(0110 + '0100) + '0120",
    "''0100 + ''0110",
    "'(0110 + '0100) + '(0130 + '0120)",
    "'''0100",
    "''''0100",
    "'(0110 + '(0100 + '0100))",
    "'('0100 + '0110)",
    "'(0100 + '0100 + '0110)",
    "0120 reg '0100 mac '0110",
    "'0120 reg '0100 mac '0110",
    "'0100 * '0110 reg '0120 mac '0130",
    "-> 0100",
    "-> (0110 + '0100)",
    "-> '0100",
    "-> (0120 + '(0110 + '0100))",
    "-> (0120 + '0100 + '0110)",
    "-> ''0100",
    "-> '''0100",
]
from address_fixtures import cases, data, products

assert len(forms) == len(cases) == 33
for n, form in enumerate(forms, 1):
    _, v, *dest = cases[n]
    if dest:
        check("0777 " + form + ". halt. end", data, {dest[0]: 0o777})
    else:
        check(
            form + " -> 0170. halt. end",
            products if n in (24, 25, 26) else data,
            {0o170: v},
        )
print("Эра Y225–228 all 33 forms passed")


def halves(values):
    return {
        a + i: w for a, v in values.items() for i, w in enumerate(divmod(v, 1 << 18))
    }


check(
    example("polynomial"),
    ural.assemble((examples / "polynomial.asm").read_text())[1],
    halves({0o106: fp.pack(Fraction(1, 4))}),
    ["200000000101"],
)


def floating(x, y):
    ops = ["+", "-", "diff", "*", "/", "reg '4100 mac"]
    src = (
        "float "
        + " ".join(
            f"'4100 {op} '4102 -> {0o4104 + 2 * i:04o}." for i, op in enumerate(ops)
        )
        + " fixed halt. end"
    )
    code = era_host.translate(source.encode(src)[0])[0][0][3:]
    mem = {0o4100: fp.pack(x), 0o4102: fp.pack(y)}
    fp.interpret(code, mem)
    check(
        src,
        halves({a - 0o4000: v for a, v in mem.items() if a < 0o4104}),
        halves({a - 0o4000: v for a, v in mem.items() if a >= 0o4104}),
    )


for x, y in [(2, -3), (-0.5, 0.125), (3, 3), (0, 1), (1, -1)]:
    floating(x, y)
for e in (-63, 0, 63):
    w = fp.join(fp.SIGN // 2, e)
    assert fp.pack(fp.unpack(w)) == w
    check(
        "float '4100 -> 4102. fixed halt. end", halves({0o100: w}), halves({0o102: w})
    )
check(
    "float '4100 -> 4102. fixed halt. end",
    halves({0o100: fp.SIGN}),
    halves({0o102: fp.SIGN}),
)
check(
    "float\nnative 300110 024100 164104\nfixed halt. end",
    {0o110: 2, **halves({0o102: fp.pack(3)})},
    halves({0o104: fp.pack(3)}),
)
print("Эра packed МПР passed")

for relation, a, b, v in [
    ("<=", 1, 1, 1),
    ("abs<=", 0o400001, 2, 1),
    ("!=", 1, 1, 0),
    ("abs!=", 0o400001, 1, 0),
    ("abs!=", 2, 1, 1),
]:
    check(
        f"if '0100 {relation} '0102 then yes else no. yes: 0001 -> 0104. no: halt. end",
        {0o100: a, 0o102: b},
        {0o104: v},
    )
for src in [
    "",
    "'0001.",
    "'0010 + 0001. end",
    "'0010 + . halt. end",
    "goto missing. end",
    "x: x: halt. end",
    "inner -2 0001. end1. halt. end",
    "outer -1 0002. halt. end",
    "end1. halt. end",
    "(" * 11 + "'0100" + ")" * 11 + ". halt. end",
    "float ''4100 -> 4102. fixed end",
    "float 0000. fixed end",
    "float '0100. fixed end",
    "float halt. end",
    "native\nend",
    "halt. end halt.",
    "outer -1 0000. " * 8 + "halt. end",
    "'0100" + " + '0100" * 33 + ". halt. end",
    "".join(f"goto l{i}. " for i in range(11)) + "end",
    "'" * 160 + "0100. " + "end",
]:
    try:
        era_host.translate(source.encode(src)[0])
    except ValueError:
        continue
    raise AssertionError(src)
for tokens in [
    "prime 00 addr=0100 dot end",
    "prime address 01",
    "46 end",
    "native 02 00 00 00 00",
]:
    try:
        era_host.translate([era.pack(tokens.split())])
    except ValueError:
        continue
    raise AssertionError(tokens)
for offset in (0, 1, 2, 3 * 0o440 - 7):
    zs = [era.pack(["00"] * offset + ["prime", "addr=0100", "dot", "halt", "end"])]
    _, _, ins, out, _ = jobs.job(zs)
    jobs.verify(deck + jobs.punched(ins), out, runner)
check("native 200003 160100\nhalt 0100. end", {}, {0o100: 3})
if extended:
    rng = random.Random(1963)
    for _ in range(64):
        floating(
            Fraction(rng.randrange(-512, 512), 128),
            Fraction(rng.randrange(1, 512), 256),
        )
print("Эра deck boundaries and diagnostics passed")

check(
    "inner -2 0002. float '4102[] -> 4106[]. fixed end1. halt. end",
    halves({0o100: fp.pack(1), 0o102: fp.pack(-2)}),
    halves({0o104: fp.pack(1), 0o106: fp.pack(-2)}),
)
check(
    "if '4100 abs!= '4102 then yes else no. yes: 0001 -> 0104. no: halt. end",
    {0o101: 1},
    {0o104: 1},
)
for x in (-7, 0, Fraction(1, 8)):
    assert fp.from_pq(*fp.to_pq(fp.pack(x))) == fp.pack(x)

# Compare the machine stop sites with reference exceptions.
for op, x, y, exception, stop in [
    (7, 1, 0, ZeroDivisionError, "zero_divisor"),
    (6, 2**62, 2, OverflowError, "range_error"),
    (6, Fraction(1, 2**64), Fraction(1, 2), OverflowError, "range_error"),
]:
    src = f"float '4100 {'/' if op == 7 else '*'} '4102 -> 4104. fixed halt. end"
    words = {0o4100: fp.pack(x), 0o4102: fp.pack(y)}
    zs, _ = source.encode(src)
    code = era_host.translate(zs)[0][0]
    try:
        fp.interpret(code[3:], words)
    except exception:
        pass
    else:
        raise AssertionError(src)
    state, _ = check(src, halves({a - 0o4000: v for a, v in words.items()}), {})
    assert int(state["pc"], 8) == jobs.era_native.assemble("era_float")[2][stop] + 1

# Remaining Ural arithmetic tags and the optional dot after machine stop.
for tag in range(1, 0o15):
    zs = [
        era.pack(
            [
                "prime",
                "addr=0100",
                f"{tag:02o}",
                "prime",
                "addr=0102",
                "dot",
                "halt",
                "end",
            ]
        )
    ]
    _, _, ins, out, _ = jobs.job(zs)
    assert out[1] == [0o20100, tag * 4096 + 0o102, 0o370000]
    jobs.verify(deck + jobs.punched(ins), out, runner)
check(
    "outer -2 0004. inner -1 0001. 0001 + '0100 -> 0100. end1. end1. halt. end",
    {},
    {0o100: 6},
)
check("(" * 10 + "'0100" + ")" * 10 + " -> 0102. halt. end", {0o100: 7}, {0o102: 7})
check(
    "outer -1 0000. " * 6
    + "inner -1 0001. 0001 + '0100 -> 0100. "
    + "end1. " * 7
    + "halt. end",
    {},
    {0o100: 2},
)
