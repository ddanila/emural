"""Integration and independent bit-vector checks on the command-line CPU."""
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path('tools').resolve()))
import ural

runner = sys.argv[1]
seen = set()


def run(path, *args, code=0):
    trace = root/'trace'
    proc = subprocess.run([runner, path, '--trace', trace, *args], capture_output=True, text=True)
    assert proc.returncode == code, (path, proc.returncode, proc.stderr, proc.stdout[:300])
    if code == 1:
        return
    states = []
    for line in trace.read_text().splitlines():
        _, event, *fields = line.split()
        if event == 'state':
            state = tuple(int(v,8) for v in fields)
            seen.add(state[2])
            states.append(state)
    result = json.loads(proc.stdout)
    assert result['tacts'] == len(states)
    return result, states


def program(source, *args, code=0):
    path = root/'test.mem'
    path.write_text(ural.image(*ural.assemble(source)[:2]))
    return run(path, *args, code=code)


def examples():
    short = [f'{i:06o}000000' for i in range(1,11)]
    expected = dict(sequential=short, wrap=short, odd=short[1::2], even=short[::2],
                    pairs=[f'{i:06o}{i+1:06o}' for i in range(1,11,2)],
                    nested=short[:2]*3, modify=['400001000000'], checksum=['400000000007'],
                    logic=['400000000201','002000000001','400042000000','200000000000',''])
    for name, output in expected.items():
        src = Path('examples')/(name+'.asm')
        mem, tape, listing, sym = [root/('prog.'+ext) for ext in ('mem','upt','lst','json')]
        subprocess.run([sys.executable,'tools/ural.py','asm',src,'-o',mem,'--tape',tape,
                        '--listing',listing,'--symbols',sym], check=True)
        assert listing.read_bytes() == src.with_suffix('.lst').read_bytes()
        assert json.loads(sym.read_text()) == {k:f'{v:04o}' for k,v in ural.assemble(src.read_text())[2].items()}
        for path, reader, writer in [(mem,ural.parse,ural.image),(tape,ural.read_tape,ural.tape)]:
            data = path.read_text()
            rebuilt = ural.assemble(ural.disassemble(*reader(data)))
            assert writer(*rebuilt[:2]) == data
            result, _ = run(path)
            assert result['printer'] == output and not result['phi'], (path, name, result)
        print(name, 'passed from drum and tape')
    corrupt = Path('examples/checksum.asm').read_text().replace('expected: .word 400000000007','expected: .word 0')
    result, _ = program(corrupt)
    assert result['printer'] == [] and result['R'] == '400000000007' and result['pc']=='0034'
    assert run('tests/loader.upt')[0]['pc'] == '0012'
    assert ural.read_tape(Path('tests/loader.upt').read_text(), 3, 0o11)[1][0o11] == 0o370000


def formats():
    for i, row in enumerate(ural.ISA):
        for key in ('op','ru','en'):
            assert ural.assemble('-'+row[key]+' 0')[1][0] == 0o400000+(i<<12)
    rng = random.Random(137)
    mem = {i:rng.randrange(1<<18) for i in range(2048)}
    assert ural.assemble(ural.disassemble(10,mem))[:2] == (10,mem)
    for src in ('','X: NOP\nX: HALT 0','JMP unknown','LOAD 4001','LOAD @1','CONST 8',
                'NOP\n.org 0\nNOP','.org 3777\nNOP\nNOP','.entry 1\nNOP','BAD 0','.word 1000000000000'):
        try:
            ural.assemble(src)
        except ValueError as exc:
            assert 'line' in str(exc)
        else:
            raise AssertionError(src)
    for data in ('entry 0000\n0000 000008\n','entry 0000\n0000 000000\n0000 000000\n','entry 0001\n0000 000000\n'):
        path = root/'bad.mem'
        path.write_text(data)
        run(path,code=1)
        try:
            ural.parse(data)
        except ValueError:
            continue
        raise AssertionError(data)
    result,_ = program('BEGIN 4001\nLOOP 1','--max-tacts','2049',code=2)
    assert result['reason']=='limit' and result['pc']=='0001'
    result,_ = program('BEGIN 11\n-LOAD 0001','--max-tacts','1',code=2)
    assert result['original']=='420001' and result['command']=='417770'
    result,_ = program('LOAD @4\nADD @4\nNOP\nHALT 0\n.word 200000000000','--stop-phi',code=3)
    assert result['reason']=='overflow' and result['pc']=='0003'
    dump = root/'dump.mem'
    result,_ = program('NOP\nNOP27\nNOP33\nNOP35\nNOP36\nKEY 0\nCONST 1\nSTORE 100\nHALT 0',
                       '--dump-drum',dump)
    assert ural.parse(dump.read_text())[1][0o100]==1


def vectors():
    # Build many independent cases in one image. S uses 37-bit complemented
    # negatives, while memory and logical operands use 36-bit signed magnitude.
    rng = random.Random(1959)
    sign, mask = 1<<35, (1<<37)-1

    def raw(x):
        return (mask ^ (x-sign)) if x >= sign else x

    data, commands, expected = [], [], []
    def emit(op, address=0):
        commands.append(f'{op} {address:o}')

    def cell(x):
        data.append(f'.word {x:o}')
        return 0o6000+2*(len(data)-1)

    for i in range(64):
        x = [0,sign,1,sign-1,2*sign-1,sign+1][i] if i<6 else rng.randrange(2*sign)
        y = x if i%7==0 else rng.randrange(2*sign)
        a,b = cell(x),cell(y)
        for op,value,flag in [('SIGN',x%sign | (y&sign),y>=sign),('AND',x&y,not(x&y)),
                              ('OR',x|y,not(x|y)),('XOR',x^y,x!=y)]:
            emit('LOAD',a)
            emit(op,b)
            expected.append((len(commands),raw(value),value,flag))
        emit('CONST',i+64+(0o4000 if i%2 else 0))
        emit('REG',a)
        emit('SHIFT')
        value = (x>>i if i%2 else x<<i) % (2*sign)
        expected.append((len(commands),raw(value),value,not (value%sign)))
        emit('LOAD',a)
        emit('SUM',b)
        total = raw(x)+raw(y)
        total = (total-1)%mask+1 if total else 0
        expected.append((len(commands),total,y%sign | ((total>>36)<<35),bool(total>>36)))
    result, states = program('\n'.join(commands+['HALT 0','.org 2000']+data))
    assert not result['phi']
    for tick,s,r,omega in expected:
        state = states[tick-1]
        assert (state[3],state[4],state[5]&1)==(s,r,omega), (tick,state,s,r,omega)

    fractions = [0,sign,1,sign-1]+[rng.randrange(2*sign) for _ in range(60)]
    data,commands = [],[]
    for i,x in enumerate(fractions):
        emit('LOAD',cell(x))
        emit('NORM',0o7000+i*2)
    dump = root/'norm.mem'
    _, states = program('\n'.join(commands+['HALT 0','.org 2000']+data),'--dump-drum',dump)
    mem = ural.parse(dump.read_text())[1]
    for i,x in enumerate(fractions):
        n = x%sign
        places = 35-n.bit_length() if n else 0
        fraction = (x&sign) | (n<<places)
        exponent = sign | (places<<18)
        a = 0o3000+i*2
        assert (mem[a]<<18 | mem[a+1]) == fraction
        first,second = states[3*i+1:3*i+3]
        assert first[0]==2*i+1 and first[3]==raw(fraction)
        assert second[3:5]==(raw(exponent),exponent) and second[5]&1 == (not n)
    print('448 independent sign, logic, shift, sum and normalization cases passed')


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    formats()
    examples()
    vectors()
    program('LOAD @20\nADD @20\nSUB @20\nDIFF @20\nREG @20\nMAC @20\nMUL @20\nDIV @20\nHALT 0\n.org 20\n.word 100000000000')
    assert seen == set(range(32)), sorted(set(range(32))-seen)
    print('Decoder coverage:', ' '.join(row['test'] for row in ural.ISA if int(row['op'],8) in seen))
