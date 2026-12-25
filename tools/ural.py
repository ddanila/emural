"""Ural-1 octal assembler and lossless half-word disassembler."""
import argparse
import json
import re
from pathlib import Path
from catalog import ISA

OPS = {row[key].casefold(): i for i, row in enumerate(ISA) for key in ('op', 'ru', 'en')}


def number(token, maximum):
    if not re.fullmatch('[0-7]+', token) or int(token, 8) > maximum:
        raise ValueError(f'expected octal 0..{maximum:o}, got {token}')
    return int(token, 8)


def assemble(source, listing=None):
    symbols, pending, memory = {}, [], {}
    pc, entry, line = 0, None, 1

    def resolve(token, maximum):
        if token in symbols:
            return symbols[token]
        if token.isidentifier():
            raise ValueError(f'undefined label {token}')
        return number(token, maximum)

    try:
        source_lines = source.splitlines()
        for line, raw in enumerate(source_lines, 1):
            code = re.split('[#;]', raw)[0].strip().replace('−', '-')
            if ':' in code:
                label, code = code.split(':', 1)
                if not label.isidentifier() or label in symbols or pc >= 2048:
                    raise ValueError(f'invalid or duplicate label {label}')
                symbols[label] = pc
            if not code.strip():
                continue
            fields = code.split()
            name = fields[0].casefold()
            if name == '-':
                fields.pop(0)
                if not fields:
                    raise ValueError('missing opcode')
                name += fields[0].casefold()
            if len(fields) > 2:
                raise ValueError('extra operand')
            arg = fields[1] if len(fields) == 2 else ''
            if name == '.org':
                pc = number(arg, 0o3777)
            elif name == '.entry':
                if entry:
                    raise ValueError('duplicate entry')
                entry = line, arg
            else:
                pending.append((line, pc, name, arg))
                pc += 2 if name == '.word' else 1
        for line, addr, name, arg in pending:
            if name == '.word':
                if addr % 2:
                    raise ValueError('odd word location')
                word = number(arg, (1 << 36)-1)
                values = [word >> 18, word & 0o777777]
            elif name in ('.half', '.raw'):
                values = [resolve(arg, 0o777777)]
            else:
                indexed = name.startswith('-')
                op = OPS.get(name[int(indexed):])
                if op is None:
                    raise ValueError(f'unknown opcode {name}')
                kind = ISA[op]['operand']
                if arg.startswith('@'):
                    if kind not in ('cell', 'start'):
                        raise ValueError('full cell requires a memory operand')
                    a = 0o4000 | resolve(arg[1:], 0o3777)
                else:
                    a = resolve(arg or ('0' if kind == '-' else ''), 0o3777 if kind in ('address','half') else 0o7777)
                if kind in ('cell', 'start') and a >= 0o4000 and a % 2:
                    raise ValueError('odd full address')
                values = [(indexed << 17) | (op << 12) | a]
            for i, value in enumerate(values, addr):
                if i in memory or i >= 2048:
                    raise ValueError(f'overlap or outside drum at {i:04o}')
                memory[i] = value
                if listing is not None:
                    text = source_lines[line-1].strip() if i == addr else ''
                    listing.append(f'{i:04o} {value:06o}  {text}'.rstrip())
        if not memory:
            raise ValueError('empty image')
        line, arg = entry or (line, f'{next(iter(memory)):o}')
        start = resolve(arg, 0o3777)
        if start not in memory:
            raise ValueError('unpopulated entry')
        return start, memory, symbols
    except ValueError as exc:
        raise ValueError(f'line {line}: {exc}') from exc


def image(start, mem):
    return f'entry {start:04o}\n' + ''.join(f'{a:04o} {mem[a]:06o}\n' for a in sorted(mem))


def parse(text):
    mem = {}
    start = None
    for i, line in enumerate(text.splitlines(), 1):
        if i == 1 and re.fullmatch('entry [0-3][0-7]{3}', line):
            start = int(line[6:], 8)
        elif i > 1 and re.fullmatch('[0-3][0-7]{3} [0-7]{6}', line):
            a, v = (int(t, 8) for t in line.split())
            if a in mem:
                raise ValueError(f'line {i}: duplicate address')
            mem[a] = v
        else:
            raise ValueError(f'line {i}: malformed image')
    if start not in mem:
        raise ValueError('missing entry')
    return start, mem


def disassemble(start, mem):
    labels = {start} | {v & 0o3777 for v in mem.values()
                        if v >> 12 in (0o21, 0o22, 0o24) and (v & 0o7777) in mem}
    lines = [f'.entry L{start:04o}']
    prev = -2
    for a, v in sorted(mem.items()):
        if a != prev+1:
            lines.append(f'.org {a:04o}')
        prev = a
        op, arg = (v >> 12) & 31, v & 0o7777
        kind = ISA[op]['operand']
        operand = f'L{arg:04o}' if kind == 'address' and arg in labels else f'{arg:04o}'
        instr = ('-' if v >> 17 else '') + ISA[op]['ru'] + ' ' + operand
        if (kind == '-' and (arg or op == 0)) or (arg >= 0o4000 and
                (kind in ('address', 'half') or (kind in ('cell','start') and arg % 2))):
            instr = f'.half {v:06o}'
        label = f'L{a:04o}:' if a in labels else ''
        lines.append(f'{label:7} {instr}')
    return '\n'.join(lines)+'\n'


def tape(start, mem):
    lo, hi = min(mem), max(mem)
    if lo < 0o11:
        raise ValueError('tape loader reserves 0000..0010')
    lines = []
    for z, data in [(2, [0o310000+lo, 0o010003, hi, 0o220000+start, 0, 0, 0]+[0]*20),
                    (3, [mem.get(a, 0) for a in range(lo, hi+1)])]:
        lines.append(f'# Zone {z}')
        lines.extend(f'8{2 if not i else 0}000{d}00000' for i, d in enumerate([2,0,z,0,0]))
        lines.extend(f'80{v:06o}000' for v in data)
    return '\n'.join(lines)+'\n'


def read_tape(text, zone=None, origin=None):
    zones = {}
    frames = [s for s in text.splitlines() if s and not s.startswith('#')]
    while frames:
        if len(frames) < 5 or not re.fullmatch('82000[23]00000', frames[0]) or any(
                not re.fullmatch('80000[0-7]00000', s) for s in frames[1:3]) or frames[3:5] != ['80000000000']*2:
            raise ValueError('invalid zone header')
        z = (int(frames[0][5])-2)*64 + int(frames[1][5]+frames[2][5], 8)
        if z in zones:
            raise ValueError('duplicate zone')
        end = next((i for i in range(5,len(frames)) if frames[i].startswith('82')), len(frames))
        zones[z], frames = frames[5:end], frames[end:]

    def words(z):
        if not zones.get(z):
            raise ValueError(f'missing or empty zone {z:o}')
        for s in zones[z]:
            if not re.fullmatch('8[04][0-7]{6}000', s):
                raise ValueError('expected octal half-word frames')
            yield int(s[2:8], 8) | (int(s[1]) << 15)

    if zone is None:
        loader = list(words(2))
        if (set(zones) != {2,3} or len(loader) < 7 or any(loader[4:]) or
                loader[0] >> 11 != 0o62 or loader[1] != 0o10003 or loader[3] >> 11 != 0o44):
            raise ValueError('specify --zone and --origin for a custom loader')
        origin, start = loader[0] & 0o3777, loader[3] & 0o3777
        mem = dict(enumerate(words(3), origin))
        if max(mem) != loader[2]:
            raise ValueError('zone length mismatch')
    else:
        start = origin
        mem = dict(enumerate(words(zone), origin))
    if start not in mem or max(mem) >= 2048:
        raise ValueError('invalid zone range or entry')
    return start, mem


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest='command', required=True)
    asm = subs.add_parser('asm')
    dis = subs.add_parser('dis')
    for sub in (asm, dis):
        sub.add_argument('source', type=Path)
        sub.add_argument('-o', type=Path)
    for option in ('tape', 'listing', 'symbols'):
        asm.add_argument('--'+option, type=Path)
    dis.add_argument('--zone')
    dis.add_argument('--origin')
    args = parser.parse_args()
    try:
        paths = [p.resolve() for p in vars(args).values() if isinstance(p, Path)]
        if len(set(paths)) != len(paths):
            raise ValueError('use distinct input and output paths')
        text = args.source.read_text(encoding='utf-8')
        if args.command == 'asm':
            listing = []
            start, mem, symbols = assemble(text, listing)
            out = image(start, mem)
            if args.tape:
                args.tape.write_text(tape(start, mem))
            if args.listing:
                args.listing.write_text('\n'.join(listing)+'\n', encoding='utf-8')
            if args.symbols:
                args.symbols.write_text(json.dumps({k:f'{v:04o}' for k,v in symbols.items()}, sort_keys=True)+'\n')
        elif args.zone or args.origin:
            out = disassemble(*read_tape(text, number(args.zone or '', 0o177), number(args.origin or '', 0o3777)))
        else:
            out = disassemble(*(read_tape(text) if args.source.suffix == '.upt' else parse(text)))
        if args.o:
            args.o.write_text(out, encoding='utf-8')
        else:
            print(out, end='')
    except (ValueError, OSError) as exc:
        parser.error(f'{args.source}: {exc}')


if __name__ == '__main__':
    main()
