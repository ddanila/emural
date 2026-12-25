# Ural-1 programming examples

These runnable reconstructions use the [reviewed instruction readings](../reference/isa.md).
M, K and T refer to one-based scan numbers. The programs use octal notation.
I supplied the data, labels, placement, print probes and stops where the
books give only fragments. Each listing shows address, raw half and source.
A full word occupies two successive lines.

| Program | Basis | What to check |
|---|---|---|
| [Sequential](sequential.asm) · [listing](sequential.lst) | M132–133 | Ten short values at 0100–0111 print in order, from 000001000000 through 000012000000. |
| [Pairs](pairs.asm) · [listing](pairs.lst) | M132–133 | Five full words, from 000001000002 through 000011000012. |
| [Even](even.asm) · [listing](even.lst) | M133 | Even addresses yield short values 1, 3, 5, 7, 11. |
| [Odd](odd.asm) · [listing](odd.lst) | M133 | Odd addresses yield 2, 4, 6, 10, 12. |
| [Wrap](wrap.asm) · [listing](wrap.lst) | M134 | Initialize 0000 and 0001 in the program, then read 3770–3777 and 0000–0001 in separate loops. The output matches Sequential. |
| [Nested](nested.asm) · [listing](nested.lst) | M135–137 | Save and restore F around an inner loop. Print 1 and 2 three times. |
| [Modify](modify.asm) · [listing](modify.lst) | M129 | 502360 changes 544130 to 441550 on fetch. The absolute difference prints as 400001000000. |
| [Checksum](checksum.asm) · [listing](checksum.lst) | M137–138, T70, T128 | Carry past the normal fraction without raising φ. Store, reload and compare. Success prints 400000000007. Change the expected value to zero to take the silent failure branch and halt with R equal to 400000000007. |
| [Logic](logic.asm) · [listing](logic.lst) | M125–128, K26–28, T65 | Mask, insert and sign bits, shift right seven, normalize the smallest positive fraction. Print 400000000201, 002000000001, 400042000000, 200000000000 and a line feed. |

## Building and inspecting programs

Run from the checkout root with Python 3 and a C++17 compiler.

```sh
make
python3 tools/ural.py asm examples/sequential.asm -o build/loop.mem \
  --listing build/loop.lst --symbols build/loop.json --tape build/loop.upt
build/ural-run build/loop.mem --trace build/loop.trace --dump-drum build/end.mem
build/ural-run build/loop.upt --max-tacts 200
python3 tools/ural.py dis build/loop.mem -o build/recovered.asm
python3 tools/ural.py dis tests/loader.upt --zone 3 --origin 0011 -o build/zone3.asm
```

A direct start takes 32 tacts for this example. The same program started
through the initial loader takes 105. The JSON result includes the next
PC, original and effective commands, complemented F, internal 37-bit S,
direct 36-bit R, flags and printer output. A blank string represents a
line feed. Tact counts are decimal. The default limit is 100000 tacts.
Exit codes are 0 for 37, 1 for input or I/O errors, 2 for the limit and
3 for another CPU stop. Use `--block-phi` to inhibit overflow redirection
or `--stop-phi` to stop after it. A drum dump saves data and the next
entry point only. Registers and partially executed instructions are lost.

## Source and image formats

* Write one command per line using the [card](../isa/card.md). Russian
  and English names are case insensitive. Numeric opcodes have two digits.
  Prefix a command with `-` or `−` to set bit 18. Use `;` or `#` for comments.
* Define a case-sensitive label with `name:`. Forward references work.
  Write `LOAD value` for a half and `LOAD @value` for a full cell.
  A full address uses 4000 plus an even half address. Write `CONST 4107`
  for negative seven. A minus on the opcode selects indexing.
* `.org 0020` positions the next half. `.entry label` overrides the
  first emitted address. `.half` or `.raw` emits 18 bits and `.word`
  emits 36 bits at an even address, high half first. Use raw halves for
  unusual bit patterns. The assembler rejects overlaps and out-of-range data.
* A UTF-8 `.mem` starts with e.g. `entry 0020`. Each subsequent line
  gives a unique half address and its contents, e.g. `0020 250011`.
  Use exactly four and six octal digits with a single space. The entry
  must be present. Loading clears unspecified halves.
* Export reserves 0000–0010. Zone 2 loads a seven-half bootstrap at 0002.
  Zone 3 holds the dense range from the first to last occupied address,
  with zero-filled gaps. Automatic tape disassembly recognizes this layout.
  For other tapes select a single octal half-word zone with its origin.
  The disassembler expects two blank header intervals. Packed decimal
  input such as Z18 zone 4 belongs to the CPU tape reader.
* Disassembly preserves bits and synthesizes branch labels. The machine
  stores code and data together, so even constants may decode as instructions.
  Original labels, comments and sparse gaps in exported tape are unrecoverable.
  The [tests](../tests/programs.py) compare generated listings, round trips,
  actual output, individual tacts and the checksum failure path.
