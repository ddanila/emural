"""Small macro expander shared by the two static, input-independent Ural programs."""

import re
from pathlib import Path

import ural


def assemble(name):
    lines = []
    data = {}

    def name_for(spec):
        data[spec] = int(spec[1:], 8) if spec.startswith("=") else 0
        return ("K" if spec.startswith("=") else "V") + spec[1:]

    def put(s):
        lines.append(re.sub(r"=[0-7]+|\$\w+", lambda match: name_for(match[0]), s))

    for raw in Path(__file__).with_name(name + ".asm").read_text().splitlines():
        for part in raw.split("#")[0].split(";"):
            s = part.strip()
            if not s:
                continue
            if ":" in s:
                label, s = s.split(":")
                put(label + ":")
                s = s.strip()
            if s.startswith("!"):
                # Only emit takes S as an argument. Calls have private return cells.
                sub = s[1:]
                if sub == "emit":
                    put("STORE $word")
                ret = f"back{len(lines)}"
                put("CONST " + ret)
                put("STORE $ret_" + sub)
                put("JMP " + sub)
                put(ret + ":")
            elif s.startswith("return "):
                put("MOD $ret_" + s.split()[1])
                put("JMP 0")
            elif s.startswith("switch "):
                for label in s.split()[1:]:
                    put("JMP " + label)
            else:
                put(s)
    put(".org 1410")
    for key, v in data.items():
        put(name_for(key) + f": .half {v:o}")
        put(".half 0")  # logical short operands must be even
    listing = []
    entry, m, sym = ural.assemble("\n".join(lines), listing)
    if 0o1410 + 2 * len(data) > 0o1662:
        raise ValueError("variable pool exceeds allocation")
    return entry, m, sym, "\n".join(listing) + "\n"
