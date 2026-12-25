"""Link separately translated Эра sections onto a read-only Ural work tape."""

import json
import re

import era_job
import era_native
import ural
from era_data import ROOT, Layout, require
from era_host import BASE, R


def signed(x):
    return x if x < 0o400000 else 0o400000 - x


def short(x):
    require(type(x) is int and abs(x) < 0o400000, "short magnitude overflow")
    return abs(x) + (0o400000 if x < 0 else 0)


def save(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


class Job(Layout):
    def __init__(self, name, floating=False):
        super().__init__(floating)
        self.free[0][0] = 0o200
        self.name = name
        self.floating = floating
        self.modules = {}
        self.runtime = {0o3752: 0o377777, 0o3753: 0o777777}
        if floating:
            self.runtime.update(era_native.assemble("era_float")[1])
        self.rows = {}
        self.shapes = {}
        self.reserve("zero", [0], even=True)
        self.reserve("one", [1], even=True)
        self.reserve("status", [0])
        self.reserve("iterations", [0])

    def matrix(self, name, rows):
        width = len(rows[0])
        require(all(len(r) == width for r in rows), "ragged matrix")
        self.shapes[name] = [len(rows), width]
        self.reserve(name, [v for r in rows for v in r])

    def records(self, name, keys, rows):
        self.shapes[name] = [len(rows), keys.split()]
        for key, column in zip(keys.split(), zip(*rows, strict=True), strict=True):
            self.reserve(key, column)

    def install(self, mem):
        require(
            not mem.keys() & (self.runtime.keys() | self.initial.keys()),
            "resident collision",
        )
        self.runtime.update(mem)

    def template(self, name):
        return (ROOT / self.name / (name + ".era")).read_text()

    def module(self, name, source=None):
        require(name not in self.modules, "duplicate overlay")
        self.modules[name] = self.template(name) if source is None else source

    def link(self, folder, runner):
        from era_apps import execute

        require(0o11 + 7 * len(self.modules) <= 0o200, "dispatcher capacity exceeded")
        entries = {k: 0o11 + 7 * i for i, k in enumerate(self.modules)}
        tape = dict(self.rows)
        manifest = {}
        listing = []
        stops = set()
        peak = 0
        for i, (name, body) in enumerate(self.modules.items()):
            # A transfer is a tail call. Saved continuations live in common cells.
            def jump(match):
                key = match[1]
                require(key in entries, f"unknown overlay {key}")
                return f"native {0o220000 + entries[key]:06o}"

            body = re.sub(r"(?m)^overlay (\w+)$", jump, body)
            src = self.source(body + "\nend\n")
            sub = folder / name
            sub.mkdir()
            path = sub / "application.era"
            path.write_text(src)
            era_job.build(path, sub, runner, None)
            info = json.loads((sub / "symbols.json").read_text())
            host = info["allocation"]
            require(not host["floating"] or self.floating, "missing interpreter")
            # Concatenate recorded code zones verbatim. Only zone identifiers change.
            blocks = {}
            for line in (sub / "native.umt").read_text().splitlines():
                if line.startswith("zone "):
                    block = blocks[int(line.split()[1], 8)] = []
                else:
                    block.extend(
                        int(line[k : k + 6], 8) for k in range(0, len(line), 6)
                    )
            board = blocks.pop(0o177)
            code = [word for block in blocks.values() for word in block]
            z = 2 * i + 1
            require(not {z, z + 1} & tape.keys(), "duplicate tape zone")
            tape[z] = code
            tape[z + 1] = board
            require(
                len(board) == 0o12 and len(code) == len(host["mapping"]),
                "bad recording",
            )
            end = BASE + len(code) - 1
            require(
                end < (0o3445 if self.floating else 0o3700), "overlay exceeds window"
            )
            peak = max(peak, len(code))
            # Read code, restore its private forward jumps, enter the common window.
            stub = [
                0o312200,
                0o020000 + z,
                end,
                0o313765,
                0o020001 + z,
                R + len(board) - 1,
                0o222200,
            ]
            self.install(dict(enumerate(stub, entries[name])))
            manifest[name] = {
                "zones": [z, z + 1],
                "entry": f"{entries[name]:04o}",
                "halves": len(code),
                "forward": host["forward"],
            }
            lines = src.splitlines()
            for word, (pc, zone, idx) in zip(code, host["mapping"], strict=True):
                if word == 0o370000:
                    stops.add(pc + 1)
                ln = info["source"]["lines"][zone][idx]
                listing.append(f"{name:15} {pc:04o} {word:06o} {ln:3} {lines[ln - 1]}")
        require(not self.initial.keys() & self.runtime.keys(), "data overlaps runtime")
        common = self.initial | self.runtime
        used = set(common)
        for start, count in (
            (BASE, peak),
            (R, 10),
            (0o1600, 0o50),
            (0o3755, 7),
            (0o3750, 2),
            (0o3734, 1),
        ):
            span = set(range(start, start + count))
            require(not used & span, "drum collision")
            used.update(span)
        image = common | dict(enumerate(tape[1], BASE)) | dict(enumerate(tape[2], R))
        (folder / "program.mem").write_text(ural.image(BASE, image))
        (folder / "program.upt").write_text(ural.tape(BASE, image))
        (folder / "reload.upt").write_text(ural.tape(0o11, common))
        (folder / "native.umt").write_text(era_job.media(dict(sorted(tape.items()))))
        (folder / "application.lst").write_text("\n".join(listing) + "\n")
        (folder / "resident.lst").write_text(ural.disassemble(0o11, common))
        memory = {
            "modules": manifest,
            "arrays": self.arrays,
            "shapes": self.shapes,
            "peak_halves": len(used),
            "overlay_halves": peak,
            "resident_halves": len(common),
            "row_zones": list(self.rows),
        }
        save(folder / "manifest.json", memory)
        runs = {}
        ref = None
        for prog in ("program.mem", "program.upt", "reload.upt"):
            st, mem = execute(runner, folder, prog, overlay=True)
            pc = int(st["pc"], 8)
            require(pc in stops and mem[pc - 1] == 0o370000, "unexpected overlay halt")
            current = ([mem[a] for a in self.initial], st["printer"], st["pc"])
            if ref is None:
                ref = current
            require(ref == current, "loading paths disagree")
            runs[prog] = {
                k: st[k] for k in ("pc", "tacts", "instructions", "magnetic_reads")
            }
        self.mem = mem
        self.printer = st["printer"]
        return {
            "application": self.name,
            "memory": memory,
            "runs": runs,
            "printer": self.printer,
            "iterations": self.get("iterations"),
            "status": self.get("status"),
            "raw": {
                k: [f"{w:0{v['width'] * 6}o}" for w in self.read(mem, k)]
                for k, v in self.arrays.items()
            },
        }

    def get(self, name):
        return self.read(self.mem, name)[0]


def build(name, d, folder, runner, literal):
    from importlib import import_module

    require(
        not literal or name in {"weights", "schedule"},
        "no literal variant in this module",
    )
    app = import_module("era_" + name)
    job = app.prepare(d, literal=True) if literal else app.prepare(d)
    save(folder / "dataset.json", d)
    report = job.link(folder, runner)
    report["variant"] = "literal" if literal else "standard"
    report.update(app.check(job, d, folder))
    save(folder / "report.json", report)
    return report
