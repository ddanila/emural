# Ural evidence from the two textbooks

Page IDs refer to the [PDF register](README.md). These are selected
readings of the Ural material, not whole-page transcriptions. The
[technical reference](../manuals.md) still governs the default CPU.
The [discrepancy register](../discrepancies.csv) records the current
decision and regression for each reading. The page register preserves
the original review questions, including those since resolved.

## Hardware and execution

* KK106, figure 88, describes a 1,024-word drum at 6,000 rpm and
  10 ms access. Y197–200 give 2,048 half addresses ending at 3777,
  36-bit words, a 10 ms ordinary operation, 20 ms normalization and
  40 ms division. The CPU models one, two and four tacts respectively.
  The nominal tape rate of 4,500 numbers per minute in Y198 differs
  from the runner's simplified transfer schedule.
* KK146–147, figures 103–107, place the high half at the even address.
  Add 4000 to that address to select the full pair. The sign of a
  printed instruction marks indexing. Decimal input drops the low bit
  of the last digit. KK146 excludes the first pair from forming a full
  cell. EMURAL exposes this pair to the debugger and CPU.
* Y201–204 separate the control readout from the arithmetic register
  and distinguish the last decoded operation from the next command.
  Y202 describes 37 main and six extra accumulator positions. Y217
  confirms that bit 36 reaches the drum during overflow. See the
  [checksum study](../../library/README.md).
* KK148 and KK150, table 30, corroborate Y209 and M119–120. A key
  switched on skips the next instruction. KK151 explains n+1 passes
  and n/2+1 for an even full-word offset. Operation 00 takes an idle tact.
* KK150 and Y210 give the 01/02/03 group continuations. Y224 allows
  odd endpoints in some nominally full transfers and describes visiting
  only odd halves. The CPU rejects odd full endpoints under the M141
  interpretation. Magnetic output and physical punching remain absent.

## Readings that need separate treatment

| Source | Reading | Current implementation |
|---|---|---|
| Y204–206, Y210–213 | After 01/03/04 the second operand in R takes the sign of the result. A following 05 can consume it. | T127–129 and T133 support the result sign. Tested through 05. |
| Y206–207, Y214–215 | 10 and 12–14 leave the result in R. The formula for 11 clears R. | T151–163 support the result for 10–14, including the shifted bits on 11. |
| Y208, Y218 | 20 sets S and R to the address constant. | T129 confirms both change. |
| Y213–214 | Nonzero times either zero gives +0. Zero as the first operand behaves differently. Same-sign zero divided by zero gives 2−2⁻³⁵ and opposite signs give +0. | The multiplier uses sign parity. Zero division sets overflow with zero magnitude. These claims need independent confirmation. |
| Y216 | Odd logical operands enter the low half even with a full-width flag. | T162–163 confirm the low half for short operands. The raw odd full case remains open. |
| Y216–217 | An odd full 15 or 16 selects the low half for storage. | The assembler rejects odd full cells. Raw full stores select the containing word. |
| Y227, row 25 | The expression uses a, the printed register load uses d. | Test both variants with unequal values and keep the distinction explicit. |
| Y237 | Two operands are blank. | The [sparse example](../../examples/historical/README.md) records both inferences. |

### Reviewed Russian excerpts

* KK151, idle instruction. «По команде 00 0000 машина совершает холостой такт и переходит к выполнению очередной команды.»
* Y216, odd operand. «По команде 12 а выделяется младшая половина сумматора». The scan gives mask
  `777777`, S = `377777 703707`, result `000000 703707`. PP-OCRv5
  retained all six mask digits. A local Qwen3-VL-4B reading returned
  five sevens but the same result. The visual check controls.
  Both loader paths now reproduce the printed result. The former
  high-half alignment yielded `377777 000000`.

## What runs

Run `make test-historical`. The [address suite](../../tests/address_language.py)
instantiates Y225–228 rows 1–33 with octal data. It checks values and
destinations, including successive modifiers, rank-four access, temporary
storage and both product sequences in row 26. The tests choose concrete
operators for θ and append stores and halts to observe results. These
are tests of the selected instantiations, not every possible operator.

The same suite covers the signed counter (Y211), squares (Y213),
sign-preserving shift (Y215), three successive 24 instructions (Y218),
self-modifying stride 0020 (Y219), reversed products (Y222) and the
0300/0301 pair (Y223) that changes 03 4170 to 03 4572 on fetch.
The [longer jobs](../../tests/historical_jobs.py) cover KK190–192 and
Y229–237. All run directly and through the punched bootstrap.

## Other Ural references

KK15 and KK105 attribute the machine to Rameev's team. KK28 describes
photoelectric reading through dark film. KK84 places the machine in the
one-address family. There is a contradiction even within this edition.
KK142 contrasts M-3 with Ural over permanent zero storage, while KK146
explicitly says Ural lacks a permanent zero cell. Smolnikov directs the operator
to store zero at 4000 before starting without clearing memory (M106,
p. 105). His address map pairs 0000 with 0001 at 4000 and wraps from
7776 to 4000 (M114, p. 113). For this machine we therefore keep both
halves writable and allow full-word access to the first pair.

Y64 links the address space to 36-bit words. Y72 illustrates a vector
sum with adjacent halves and paired cells. It distinguishes four-half
software double precision from ordinary full words. Y160–166 lead from
machine-independent notation to one-address code generation before
the translator description.

KK295 lists V. N. Bondarenko, I. T. Plotnikov and P. P. Polozov,
*Программирование задач для машины «Урал»*, Dzerzhinsky Artillery
Engineering Academy, 1957. This is a bibliographic lead only. Y288
item 16 cites Smolnikov (1961), so matching descriptions in these two
works may share a source.

The Computer Museum [1957 bibliography, item 69](https://www.computer-museum.ru/books/ural_biblio/1957.htm)
and [Ural references](https://www.computer-museum.ru/books/urals/urals26.htm)
corroborate the citation. Neither supplied a verified scan for this audit.
