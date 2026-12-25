"""Smolnikov M264–324. Compare real calls with mathematics and magnetic loading."""

import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path("tools").resolve()))
import pfk
import smolnikov as sm
import standard
import ural

U = sm.UNIT


def run(job, tape=False, block=False, limit=False):
    pc, mem, zones = job
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / ("input.upt" if tape else "input.mem")
        path.write_text((ural.tape if tape else ural.image)(pc, mem))
        cmd = [sys.argv[1], path, "--max-tacts", "5000"]
        if zones:
            media = path.with_suffix(".umt")
            media.write_text(pfk.media(zones))
            cmd.extend(["--magnetic", media])
        if block:
            cmd.append("--block-phi")
        result = subprocess.run(cmd, capture_output=True, check=False, timeout=10)
        state = json.loads(result.stdout)
        assert (result.returncode, state["reason"]) == (
            (2, "limit") if limit else (0, "halt")
        ), state
        assert not state["tapeError"], state
        return state


def signed(x, sign=U):
    return sign - x if x >= sign else x


def inputs(name, x):
    if name.endswith("-fp") or name == "ln":
        q, p = math.frexp(x)
        return int(abs(q) * U) + (U if x < 0 else 0), abs(p) + (
            0o400000 if p < 0 else 0
        )
    return int(abs(x) * U) + (U if x < 0 else 0), None


def call(name, args, cosine=False, compare=False, block=False):
    def execute(tape, magnetic):
        job = standard.job(
            name,
            *args,
            base=0o600 if tape else 0o1200,
            cosine=cosine,
            magnetic=magnetic,
        )
        state = run(job, tape, block)
        assert job[1].get(int(state["pc"], 8) - 1) == 0o370000, (name, args, state)
        return state["printer"], state["phi"]

    output, phi = execute(False, False)
    if compare:
        for magnetic in [False, True]:
            other = execute(True, magnetic)
            assert other == (output, phi), (name, args, output, other)
    return [int(word, 8) for word in output], phi


def decode(words):
    if len(words) == 1:
        return signed(words[0]) / U
    p, q = words
    assert p % 2**18 == 0
    return math.ldexp(signed(q) / U, signed(p) // 2**18)


def numbers():
    functions = {
        "sqrt": math.sqrt,
        "cbrt": lambda x: math.copysign(abs(x) ** (1 / 3), x),
        "sincos": lambda x: math.sin(math.tau * x),
        "tan": math.tan,
        "log32": lambda x: math.log(x) / 32,
        "exp4": lambda x: math.exp(x) / 4,
        "atan": math.atan,
        "asin2": lambda x: math.asin(x) / 2,
        "sincos-fp": math.sin,
        "ln": math.log,
        "exp-fp": math.exp,
        "asin-fp": math.asin,
    }
    for key in ("sqrt", "cbrt", "tan", "atan"):
        functions[key + "-fp"] = functions[key]
    assert set(standard.NAMES) == set(functions) | {
        "to-decimal",
        "from-decimal",
        "to-decimal-fp",
        "from-decimal-fp",
    }
    for name, fn in functions.items():
        samples = [0.125, 0.25, 0.5, 0.75]
        if name not in ("sqrt", "sqrt-fp", "log32", "ln", "exp-fp"):
            samples.extend([-0.125, -0.5, -0.75])
        if name in (
            "sqrt-fp",
            "cbrt-fp",
            "ln",
            "atan-fp",
            "sincos-fp",
            "exp-fp",
            "tan-fp",
        ):
            samples.extend([1.25, 2.5, 5.0])
        if name.startswith(("sqrt", "cbrt")):
            samples.extend(2.0**-i for i in range(4, 36))
        for cosine in [False, True] if name.startswith("sincos") else [False]:
            for i, x in enumerate(samples):
                # The reciprocal paths intentionally form a quotient above one.
                excess = (
                    (name == "atan-fp" and x > 1)
                    or (name == "tan-fp" and x in (1.25, 5))
                    or (name == "sincos" and x == -0.75 and not cosine)
                )
                words, phi = call(
                    name,
                    inputs(name, x),
                    cosine,
                    compare=i == 0 or excess,
                    block=excess,
                )
                want = (
                    math.cos(x * (math.tau if name == "sincos" else 1))
                    if cosine
                    else fn(x)
                )
                got = decode(words)
                tolerance = 2 / U if name.startswith(("sqrt", "cbrt")) else 2e-8
                assert phi == excess and math.isclose(
                    got, want, abs_tol=tolerance, rel_tol=tolerance
                ), (name, x, cosine, got, want, phi)
        print(name, len(samples), "arguments passed")


def decimal():
    for x in [0.125, 0.25, 0.5, 0.75, -0.5]:
        packed = int(str(int(abs(x) * 1e9)), 16) // 2 + (U if x < 0 else 0)
        out, phi = call("to-decimal", inputs("to-decimal", x), compare=x == 0.125)
        assert not phi and out == [packed], (x, out)
        out, phi = call("from-decimal", (packed, None), compare=x == 0.125)
        assert not phi and abs(decode(out) - x) <= 2 / U
        for r in [-3, 0, 3]:
            order = abs(r) * 0o1000 + (0o400000 if r < 0 else 0)
            out, phi = call("from-decimal-fp", (packed, order), compare=x == 0.125)
            assert not phi and math.isclose(decode(out), x * 10**r, rel_tol=1e-9), (
                x,
                r,
                out,
                phi,
            )
    for x, r, s in [
        (0.125, 0, 0o022240000000),
        (0.25, 0, 0o045000000000),
        (-0.125, 0, 0o422240000000),
        (10, 2, 0o020000000000),
    ]:
        out, phi = call("to-decimal-fp", inputs("to-decimal-fp", x), compare=True)
        assert [signed(out[0]), out[1]] == [r << 27, s], (x, out, phi)
    print("Fixed and floating decimal conversions passed")


def discrepancies():
    for name, pc in [("sqrt", "1233"), ("sqrt-fp", "1243")]:
        state = run(standard.job(name, *inputs(name, -0.5)))
        assert state["pc"] == pc and not state["printer"]
    tangent = run(standard.job("tan-fp", *inputs("tan-fp", 1.25)), limit=True)
    assert tangent["phi"] and not tangent["printer"]
    for sign in (0, U):
        for name in ("sqrt", "cbrt"):
            assert call(name, (sign, None))[0] == [U]
        assert call("sqrt-fp", (sign, 0))[0] == [0, 0]
        assert call("cbrt-fp", (sign, 0))[0] == [0, sign + 0o062442607715]
    # The clear final bit in M307 still reaches the store via LOOP.
    assert pfk.listing("cbrt-fp")[0o66] == 0o263777
    assert decode(call("cbrt-fp", inputs("cbrt-fp", 0.125), compare=True)[0]) == 0.5
    assert call("exp-fp", inputs("exp-fp", -0.5))[0] == [U, 0o233212320310]
    args = inputs("to-decimal-fp", 2.5)
    assert call("to-decimal-fp", args) == ([0o001000000000, 0o142240000000], True)
    assert call("to-decimal-fp", args, block=True) == (
        [0o001000000000, 0o045000000000],
        True,
    )
    pc, mem, zones = standard.job("from-decimal-fp", 0o120000000000, 0)
    mem[0o64] = mem[0o65] = 0
    assert run((pc, mem, zones))["printer"] == ["400000000000", "000000000000"]


def sources():
    for name in standard.NAMES:
        h = pfk.listing(name, printed=True)
        matches = sm.checksum(sm.words(h[:-2])) == sm.words(h)[-1]
        assert matches == (name not in {"asin-fp", "tan-fp", "to-decimal"}), name
        if name == "to-decimal":
            for printed, pc in [(True, "3723"), (False, "3721")]:
                job = (
                    0o20,
                    dict(enumerate([0o317710, 0o020177, 0o007772, 0o223710], 0o20)),
                    {0o177: pfk.listing(name, printed)},
                )
                state = run(job, True)
                assert state["pc"] == pc and int(state["S"], 8) == (
                    (1 << 37) - 1 if printed else 0
                ), state
            continue
        length = pfk.ROUTINES[name][1]
        if name in pfk.CORRECTIONS:
            raw = standard.job(name, *inputs(name, 0.5), magnetic=True)
            raw[2][pfk.ROUTINES[name][0]] = h
            stop = run(raw, True)
            assert stop["pc"] == "3737" and not stop["printer"]
            try:
                sm.relocate(h, length, 0o1200)
            except ValueError:
                pass
            else:
                raise AssertionError(name)
        # Compare masks with the local operand references in executable code.
        h = pfk.listing(name)
        end = h.index(0o303771) if 0o303771 in h else h.index(0o223732)
        refs = [
            i
            for i, x in enumerate(h[:end])
            if (x >> 12) & 31 not in (0, 0o25, 0o20, 0o11, 0o32)
            and (x & 0o3777) < length
        ]
        assert refs == sm.targets(sm.words(h[length:-4]), *h[-4:-2]), name


sources()
numbers()
decimal()
discrepancies()
print("20 standard routines and known discrepancies checked")
