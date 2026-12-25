"""Readable notation for the true-address block of ПП-Урал-Эра."""

import re

from era import TAGS, octal, pack

OPS = dict(
    zip(
        ["+", "load", "-", "diff", "mac", "*", "/", "sign", "shift", "&", "|", "^"],
        range(1, 13),
    )
)
OPS.update(
    {
        "->": 0o16,
        "'": 0o21,
        "(": 0o22,
        ")": 0o23,
        "[]": 0o20,
        "<=": 3,
        "abs<=": 4,
        "!=": 12,
        "abs!=": 0o36,
        "reg": 0o42,
    }
)


def encode(source):
    """Resolve symbolic call entries before either translator reads the deck."""
    fixups = {}
    zones, meta = _encode(source, fixups)
    if not fixups:
        return zones, meta
    from era_host import translate

    definitions = translate(zones)[2]["labels"]
    for name in fixups:
        ident = meta["labels"].get(name)
        if ident not in definitions:
            raise ValueError(f"undefined call entry {name}")
        fixups[name] = definitions[ident]
    return _encode(source, fixups)


def _encode(source, fixups):
    prev = ""
    names, labels, zones, positions = {}, {}, [[]], [[]]

    def field(n):
        if not 0 <= n < 64:
            raise ValueError(f"line {line}: six-bit field overflow")
        zones[-1].append(f"{n:02o}")
        positions[-1].append(line)

    def pair(n):
        field(n >> 6)
        field(n & 63)

    def label(name):
        if not name.isidentifier():
            raise ValueError("expected label name")
        field(labels.setdefault(name, len(labels) + 1))

    def addr(token):
        return names[token] if token in names else octal(token, 4)

    def take():
        if not tokens:
            raise ValueError(f"incomplete line {line}")
        return tokens.pop(0)

    for line, raw in enumerate(source.splitlines(), 1):
        s = (
            raw.split("#")[0]
            .strip()
            .translate(str.maketrans({"′": "'", "×": "*", "−": "-"}))
            .replace("→", "->")
            .replace("≤", "<=")
            .replace("≠", "!=")
        )
        if not s:
            continue
        match = re.fullmatch(r"cell\s+(\w+)\s*=\s*(\w+)", s)
        if match:
            name, value = match.groups()
            if not name.isidentifier() or name in names:
                raise ValueError(f"bad cell {name}")
            names[name] = octal(value, 4)
            continue
        tokens = re.findall(r"abs<=|abs!=|<=|!=|->|\[\]|\w+|\S", s)

        while tokens:
            t = take()
            if t in OPS:
                field(OPS[t])
            elif t == ".":
                field(0o15)
            elif t == "native":
                field(0o43)
                field(len(tokens))
                while len(zones[-1]) % 3:
                    field(0)
                while tokens:
                    n = octal(take(), 6)
                    field(n >> 12)
                    pair(n & 4095)
            elif t in ("inner", "outer"):
                field(TAGS[t])
                if take() != "-":
                    raise ValueError("expected -1 or -2")
                field(octal(take(), 1))
            elif t == "call":
                field(0o33)
                if take() != "'":
                    raise ValueError("call requires 'argument")
                field(0o21)
                field(0o17)
                pair(addr(take()))
                target = take()
                if target == "@":
                    pair(fixups.setdefault(take(), 0))
                else:
                    pair(addr(target))
                pair(addr(take()))
            elif t == "return":
                link = addr(take())
                if link >= 0o4000:
                    raise ValueError("return requires a short linkage cell")
                field(0o43)
                field(2)
                while len(zones[-1]) % 3:
                    field(0)
                field(0o30)
                pair(link)
                field(0o22)
                pair(0)
            elif t == "if":
                field(0o26)
            elif t in ("goto", "else", "then"):
                field(0o31)
                label(take())
            elif tokens and tokens[0] == ":":
                take()
                field(0o34)
                label(t)
            elif t in (
                "print",
                "halt",
                "end1",
                "end2",
                "zone",
                "end",
                "float",
                "fixed",
            ):
                field(TAGS[t])
                if t == "zone":
                    zones.append([])
                    positions.append([])
            else:
                field(0o17 if prev in ("'", "->", "halt") else 0o40)
                pair(addr(t))
            prev = t
    return [pack(z) for z in zones], {
        "cells": names,
        "labels": labels,
        "lines": positions,
    }


def read(text):
    return [[octal(w, 6) for w in block.split()] for block in text.split("|")]


def write(zones):
    return "\n|\n".join(" ".join(f"{w:06o}" for w in z) for z in zones) + "\n"
