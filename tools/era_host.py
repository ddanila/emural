"""Streaming reference translation. All locations are drum half addresses."""

from era import unpack

BASE = 0o2200
R = 0o3765
MASK = 0o7752
TMP = 0o5600


def translate(zones):
    labels, forward, board, loops, output, mapping = {}, {}, {}, [], [], []
    pc = BASE
    floating = False
    limit = 0o3700

    def require(ok, message):
        if not ok:
            raise ValueError(f"zone {z + 1}, field {i}: {message}")

    def raw():
        nonlocal i
        require(i < len(fields), "truncated deck")
        i += 1
        return fields[i - 1]

    def tag():
        while True:
            x = raw()
            if x:
                return x

    def pair():
        return raw() * 64 + raw()

    def emit(word):
        nonlocal pc
        require(len(code) < 0o140 + (i + 2) // 3, "output overtakes input")
        require(pc < limit, "program storage exhausted")
        code.append(word)
        mapping.append((pc, z, i - 1))
        pc += 1

    def branch(op):
        n = raw()
        if n not in labels:
            forward.setdefault(n, R + len(forward))
            require(len(forward) <= 0o12, "switchboard exhausted")
        emit(op + (labels[n] if n in labels else forward[n]))

    if not 1 <= len(zones) <= 124:
        raise ValueError("expected 1..124 input zones")
    for z, words in enumerate(zones):
        i = 0
        fields = list(unpack(words))
        require(len(words) <= 0o440, "oversize segment")
        code = []
        op = 2
        rank = 0
        stack = []
        pred = printing = False
        ready = False
        count = 0
        first = None
        masked = False
        while True:
            t = tag()
            if op == 0o37 and t not in (0o17, 0o21, 0o15):
                if not ready:
                    emit(0o370000)
                op = 2
                ready = False
            if floating:
                require(
                    t
                    in (
                        1,
                        2,
                        3,
                        4,
                        5,
                        6,
                        7,
                        0o15,
                        0o16,
                        0o17,
                        0o20,
                        0o21,
                        0o22,
                        0o23,
                        0o42,
                        0o43,
                        0o45,
                    ),
                    "invalid floating operation",
                )
            if rank:
                require(t in (0o21, 0o17, 0o22), "expected primed address")
            if t != 0o20:
                first = None
            if t == 0o21 and i < len(fields):
                require(fields[i], "padding inside prime")

            if t == 0o21:
                require(not ready, "unexpected prime")
                rank += 1
            elif t in (0o17, 0o40):
                require(not ready, "missing operator")
                a = pair()
                if t == 0o17 and a >= 0o4000:
                    require(a % 2 == 0, "odd full address")
                first = len(code)
                if t == 0o40:
                    require(op == 2 and not rank, "integer requires initial position")
                    emit(0o200000 + a)
                else:
                    require(rank or op in (0o16, 0o37), "missing prime")
                    require(
                        not floating
                        or (a >= 0o4000 and not a % 2 and rank == (op != 0o16)),
                        "invalid floating operand",
                    )
                    for _ in range(max(0, rank - (op != 0o16))):
                        emit(0o300000 + a)
                        a = 0
                    emit((op << 12) + a)
                rank = 0
                ready = True
            elif t == 0o20:
                require(
                    first is not None and loops and (not floating or loops[-1][2]),
                    "invalid index",
                )
                code[first] |= 0o400000
                first = None
            elif t == 0o22:
                require(
                    not ready
                    and len(stack) < 0o12
                    and not (floating and (rank or op == 0o16)),
                    "invalid brackets",
                )
                tmp = TMP + 4 * len(stack)
                stack.append((op, rank, tmp))
                if op != 2:
                    emit(0o160000 + tmp)
                op = 2
                rank = 0
            elif t == 0o23:
                require(stack and ready, "unmatched close")
                op, r, tmp = stack.pop()
                if op != 2 or r:
                    emit(0o160002 + tmp)
                    if op != 2:
                        emit(0o020000 + tmp)
                    if op == 0o16 or r:
                        emit(0o300002 + tmp)
                        for _ in range(r - (op != 0o16)):
                            emit(0o300000)
                        emit(op << 12)
                    else:
                        emit((op << 12) + tmp + 2)
            elif 1 <= t <= 12 or t in (0o16, 0o36, 0o42):
                require(ready or t == 0o16 and not stack, "missing operand")
                require(not masked, "absolute inequality must finish predicate")
                require(t != 0o36 or pred, "expected predicate")
                masked = t == 0o36
                op = 12 if masked else 0o17 if t == 0o42 else t
                ready = False
                count += 1
                require(count <= 0o40, "formula too long")
            elif t == 0o31:
                require(
                    not stack
                    and (ready and op in (3, 4, 12) if pred else not ready and op == 2),
                    "invalid branch",
                )
                if masked:
                    emit(0o120000 + MASK)
                    emit(0o160000 + MASK - 2)
                    emit(0o200000)
                    emit(0o140000 + MASK - 2)
                    masked = False
                branch(0o210000 if pred else 0o220000)
                pred = ready = False
                count = 0
                op = 2
            elif t == 0o15:
                require(
                    not stack
                    and not pred
                    and (ready or op == 0o37 or op == 2 and not count),
                    "incomplete formula",
                )
                if printing:
                    require(ready, "missing print operand")
                    emit(0o320000)
                if op == 0o37 and not ready:
                    emit(0o370000)
                op = 2
                ready = printing = False
                count = 0
            else:
                require(
                    not stack and not ready and op == 2 and not pred and not printing,
                    "expected dot",
                )
                if t == 0o34:
                    n = raw()
                    require(n not in labels, "duplicate label")
                    labels[n] = pc
                    if n in forward:
                        board[forward[n]] = 0o220000 + pc
                elif t == 0o26:
                    pred = True
                elif t == 0o32:
                    printing = True
                elif t == 0o37:
                    op = t
                elif t == 0o33:
                    require(tag() == 0o21 and raw() == 0o17, "bad call")
                    a, target, ret = pair(), pair(), pair()
                    require(target < 0o4000 and ret < 0o4000, "bad linkage")
                    for w in (
                        0o200004 + pc,
                        0o160000 + ret,
                        0o020000 + a,
                        0o220000 + target,
                    ):
                        emit(w)
                elif t in (0o25, 0o35):
                    require(
                        len(loops) < 7 and (not loops or loops[-1][1]),
                        "invalid loop depth",
                    )
                    stride = raw()
                    require(stride in (1, 2), "invalid stride")
                    bound = tag()
                    if bound == 0o21:
                        require(raw() == 0o17, "bad loop address")
                        emit(0o300000 + pair())
                        n = 0
                    else:
                        require(bound == 0o40, "expected loop maximum")
                        n = pair()
                        require(n < 0o4000 and n % stride == 0, "invalid loop maximum")
                    flag = (stride - 1) * 0o4000
                    emit(0o250000 + flag + n)
                    if t == 0o25:
                        emit(0o607777)
                        emit(0o163755 + len(loops))
                    loops.append((pc - (2 if t == 0o25 else 0), t == 0o25, flag))
                elif t in (0o24, 0o41):
                    require(loops, "orphan loop end")
                    emit(0o240000 + loops.pop()[0])
                    if loops:
                        emit(0o303754 + len(loops))
                        emit(0o253777 + loops[-1][2])
                elif t == 0o43:
                    n = raw()
                    require(n, "empty native block")
                    i += (-i) % 3
                    for _ in range(n):
                        emit(raw() * 4096 + pair())
                elif t == 0o44:
                    limit = 0o3445
                    floating = True
                    emit(0o200002 + pc)
                    emit(0o163734)
                    emit(0o223445)
                elif t == 0o45:
                    require(floating, "orphan fixed")
                    floating = False
                    emit(0)
                elif t in (0o27, 0o30):
                    require(
                        code
                        and not any(fields[i:])
                        and (t == 0o30) == (z == len(zones) - 1),
                        "invalid zone ending",
                    )
                    output.append(code)
                    break
                else:
                    require(False, f"unknown code {t:o}")
    require(
        not loops and not floating and forward.keys() <= labels.keys(),
        "unclosed loop, mode or undefined label",
    )
    return (
        output,
        board,
        {
            "labels": labels,
            "forward": forward,
            "mapping": mapping,
            "floating": limit == 0o3445,
        },
    )
