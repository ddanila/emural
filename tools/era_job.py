"""Build host programs, bootable translators and magnetic reload decks."""

import json
import subprocess
import tempfile
from pathlib import Path

import era_native
import era_source
import ural
from era_host import BASE, MASK, R, translate


def media(zones):
    lines = []
    for z, words in zones.items():
        lines.append(f"zone {z:04o}")
        for i in range(0, len(words), 2):
            lines.append("".join(f"{n:06o}" for n in words[i : i + 2]))
    return "\n".join(lines) + "\n"


def punched(inputs):
    frames = []
    for z, words in inputs.items():
        for i, d in enumerate([2 + z // 64, z // 8 % 8, z % 8, 0, 0]):
            frames.append(f"8{2 if not i else 0}000{d}00000")
        frames.extend(f"80{n:06o}000" for n in words)
    return "\n".join(frames) + "\n"


def compiler(magnetic=False):
    e, m, s, listing = era_native.assemble("era_translator")
    if magnetic:
        m[s["input"]] = 0o020004
    return ural.tape(e, m), listing


def job(zones, data=None):
    blocks, r, info = translate(zones)
    inputs = {z: w + [0] * (0o440 - len(w)) for z, w in enumerate(zones, 4)}
    outputs = dict(enumerate(blocks, 1))
    outputs[0o177] = [r.get(i, 0) for i in range(R, R + 0o12)]
    runtime = {MASK - 0o4000: 0o377777, MASK - 0o4000 + 1: 0o777777}
    if info["floating"]:
        runtime.update(era_native.assemble("era_float")[1])
    program = {}
    reload = []
    pc = BASE
    for z, w in outputs.items():
        if z == 0o177:
            pc = R
        reload.extend([0o310000 + pc, 0o020000 + z, pc + len(w) - 1])
        program.update(enumerate(w, pc))
        pc += len(w)
    reload.append(0o220000 + BASE)
    if data:
        if data.keys() & (
            runtime.keys()
            | program.keys()
            | set(range(0o1600, 0o1650))
            | set(range(0o3750, 0o3765))
            | {0o3734}
        ):
            raise ValueError("data overlap")
        runtime.update(data)
    mem = {**runtime, **program}
    origin = next(
        (
            k
            for k in range(0o11, BASE - len(reload) + 1)
            if all(i not in runtime for i in range(k, k + len(reload)))
        ),
        None,
    )
    if origin is None:
        raise ValueError("no room for reload")
    info["reload"] = [origin, origin + len(reload) - 1]
    loader = {**runtime, **dict(enumerate(reload, origin))}
    return info, mem, inputs, outputs, ural.tape(origin, loader)


def verify(tape, expected, runner, magnetic=None):
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "translate.upt"
        path.write_text(tape)
        dump = path.with_suffix(".umt")
        cmd = [
            runner,
            path,
            "--magnetic-write",
            "--dump-magnetic",
            dump,
            "--max-tacts",
            "2000000",
        ]
        if magnetic:
            src = Path(d) / "input.umt"
            src.write_text(media(magnetic))
            cmd += ["--magnetic", src]
            expected = {**magnetic, **expected}
        state = json.loads(subprocess.check_output(cmd, timeout=30))
        if state["pc"] != "1403" or state["reason"] != "halt" or state["phi"]:
            raise ValueError(str(state))
        result = dump.read_text()
        if result != media(dict(sorted(expected.items()))):
            raise ValueError("native recording differs from reference\n" + result[:600])
        return result


def build(source, dest, runner, data, routine=None):
    if source.suffix == ".oct":
        zones, meta = era_source.read(source.read_text()), {}
    else:
        zones, meta = era_source.encode(source.read_text())
    initial = ural.assemble(data.read_text())[1] if data else {}
    if routine:
        import pfk
        import smolnikov

        name, _, base = routine.partition("@")
        if name not in pfk.ROUTINES:
            raise ValueError("unknown relocatable routine")
        origin = ural.number(base, 0o3777)
        if origin < 0o100 or origin % 2:
            raise ValueError("expected even routine base >= 0100")
        code = smolnikov.relocate(pfk.listing(name), pfk.ROUTINES[name][1], origin)
        if initial.keys() & code.keys():
            raise ValueError("routine overlaps data")
        initial.update(code)
    info, mem, inputs, outputs, loader = job(zones, initial)
    dest.mkdir(parents=True, exist_ok=True)
    tape, lst = compiler()
    combined = tape + punched(inputs)
    files = {
        "translator.upt": tape,
        "translator.lst": lst,
        "translator-magnetic.upt": compiler(True)[0],
        "translate.upt": combined,
        "source.era.oct": era_source.write(zones),
        "source.umt": media(inputs),
        "program.umt": media(outputs),
        "reload.upt": loader,
        "program.mem": ural.image(BASE, mem),
        "program.upt": ural.tape(BASE, mem),
        "program.lst": ural.disassemble(BASE, mem),
        "symbols.json": json.dumps({"source": meta, "allocation": info}, indent=2)
        + "\n",
    }
    if info["floating"]:
        files["interpreter.lst"] = era_native.assemble("era_float")[3]
    if runner:
        files["native.umt"] = verify(combined, outputs, runner)
    for name, text in files.items():
        (dest / name).write_text(text)
