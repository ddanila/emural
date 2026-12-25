# ПП-Урал-Эра

This is an **algorithmic reconstruction** of Yushchenko, *Адресное
программирование* (1963), chapter V §4, printed pp. 163–193. Y166–196
are one-based PDF scans in the [edition register](../historical.sha256).
No original executable translator deck has been verified. PP-S in KK and
Smolnikov’s [ПФК relocator](../../library/pfk.md) are separate systems.

## Run it

From the repository root, `make era-demo` assembles an input-independent
Ural translator, boots it on three jobs, compares every recorded halfword
with the Python translation, and boots the magnetic reload decks.

| [Example sources](../../examples/era) | What to look for in the printer array |
|---|---|
| [Polynomial](../../examples/era/polynomial.era) | 200000000101, packed ¼ for (x+2)x+1 at x = −½ |
| [Square root](../../examples/era/sqrt.era) | 200000000000, fixed ½ from Smolnikov’s relocated routine at 1200 |
| [Three zones](../../examples/era/demo.era) | 000012000000, ten increments with two inner loops per outer iteration |

To inspect the individual stages, run

```sh
make era-native
build/ural-run build/era/translate.upt --magnetic-write --dump-magnetic build/recorded.umt
cmp build/recorded.umt build/era/program.umt
build/ural-run build/era/reload.upt --magnetic build/recorded.umt
build/ural-run build/era/program.mem
python3 tools/era.py build build/era/source.era.oct -o build/from-octal --verify build/ural-run
```

`make era` only prepares files. `make era-float` runs the polynomial.
For your own job substitute a text file for the octal input. Use
`--data initial.asm` for preloaded data assembled by [ural.py](../../tools/ural.py)
and optionally `--routine sqrt@1200` for a relocatable library routine.
The caller supplies arguments, scratch space and the correct linkage.
See the [library conventions](../../library/reconstruction.md).

* `translator.upt` contains only the boot loader and translator.
  `translate.upt` appends the input from punched zone 4 onwards.
  `translator-magnetic.upt` instead reads `source.umt` from zone 4.
  Run this variant with a writable copy. Output replaces earlier zones
  as input is consumed. The saved medium may retain unused input zones.
* `program.mem`, `program.upt`, `program.umt` and `program.lst` are the host
  image, punched job, magnetic code and disassembly. `--verify` produces
  `native.umt` from the production CPU. `reload.upt` installs the runtime
  and data, reads code and the switchboard by group 31/02 and jumps to 2200.
  Its read lengths come from the host build. Use the same job for both media.
* `translator.lst` and, for floating jobs, `interpreter.lst` show expanded
  Ural instructions. `symbols.json` uses decimal JSON numbers. Each mapping
  triple gives the output address, zero-based zone and field that triggered
  emission. Index `source.lines[zone][field]` for the one-based text line.
  The source names map to true addresses and numeric label IDs.
* On Qt, insert `translate.upt`, create a blank writable magnetic tape
  and use **Начальный пуск**. At the halt save the magnetic image. Clear
  the drum, mount the recording, insert `reload.upt` and boot again.
  The [offscreen panel test](../../tests/panel.cpp) exercises this path.

## Write a deck

All numbers below are octal. The [text reader](../../tools/era_source.py)
assigns label IDs and substitutes explicitly declared cell addresses before
either translator reads the six-bit fields. Use four octal digits, declare
cells before use and reserve keywords. Cyrillic names, prime, ≤, ≠, × and →
are accepted. A hash starts a comment.

```text
cell а = 0100
cell б = 0102
cell result = 0104
0002 -> а.
0003 -> б.
'а + 'б -> result.
print 'result.
halt.
end
```

* An initial bare number generates 20. A prime loads a value. Each extra
  prime dereferences another pointer. Write `''0100` for indirect load,
  `-> '0100` for indirect store, `'(0110 + '0100)` for a computed load
  and `-> (0110 + '0100)` for a computed destination. A leading arrow
  consumes the accumulator returned from a subroutine.
* Evaluate left to right with explicit parentheses. In opcode order
  01–14 the spellings are `+ load - diff mac * / sign shift & | ^`.
  These select [machine operations](../isa.md), including R and ω effects.
  `reg` emits 17. End a formula with a dot. The right operand of a
  comparison must have positive rank or be a parenthesized expression.
* `if 'а <= 'б then yes else no.` uses labels defined as `yes:` and `no:`.
  Relations are `<= abs<= != abs!=`. Omit the else branch to fall through.
  `goto yes.` jumps unconditionally. Use `zone` between complete statements,
  `end` after the last zone. A zone must generate code.
* `outer -1 0002.` runs three times. `inner -2 '0100.` reads the maximum
  offset from 0100. A stride-two bound must be even, including at runtime.
  Use `'4114[]` to subtract the current offset from the first instruction
  for this operand. Only the innermost counter is available. Use `end2.`
  before another nested loop and `end1.` otherwise.
* `call '4060 1200 3771.` passes the full argument at 4060, enters
  1200 and puts the continuation in 3771. The source extension
  `call 'Q @Sigma link.` resolves a named entry in a preliminary layout
  pass. Both translators then receive the same numerical call.
  `return link` on its own line emits a 30 modifier and a 22 jump
  through that short cell. The linkage is nonrecursive. See the
  [Chapter VII applications](../../examples/era/apps/README.md). `halt 0100.` stops with a
  value. `native 200003 160100` copies two literal halfwords. End a native
  block at the newline without a dot. The author is responsible for
  raw instructions, indirect addresses and runtime storage conflicts.
* `float` and `fixed` bracket packed calculations. Use even full addresses,
  single-prime operands, direct stores and optional stride-two indexing.
  General computed addresses are excluded. The interpreter also handles
  a 30 modifier in inline machine code. A raw block bypasses formula checks.

### Field encoding

```sh
python3 tools/era.py pack prime prime addr=7256 store addr=0011 dot halt end
python3 tools/era.py unpack 212117 725616 170011 153730
```

[Table 4 tags](../../tools/era.py) and arithmetic codes occupy six bits.
Three pairs fill a short cell high first. Address 17 and integer 40 each
consume two further pairs across any boundary. Skip spare 00 fields outside
payloads, prime chains and loop steps. Tag 43 takes one count field, skips
to the next cell boundary and copies that many raw cells. The `.era.oct`
container uses whitespace-separated six-digit cells and a vertical bar
between physical zones. Keep the 27 or 30 terminator in the fields.

## Reviewed algorithm notes

The [scan and handler index](era.csv) links the printed identifiers to
the [host pass](../../tools/era_host.py), [native source](../../tools/era_translator.asm)
and [regressions](../../tests/era_jobs.py). The following is condensed
pseudocode from visual reading of Y166–196. Decisions specific to this
implementation follow separately.

1. **Присвоение адресов**, Y166–168. Assign true addresses, then run
   the programming block alone. Initialize N from 0006, N₁ to 2200,
   Φ to 2340 and ψ to 1720 with 02 0000. Read at most 0440 cells.
   Stop output before it overwrites unread input.
2. **ЦА**, Y175–178. Extract pairs at shifts 14, 6, 0 using masks
   770000, 007700, 000077. Advance Φ after three fields. Dispatch via θ.
   Remember a pending symbol, address or integer, loop parameter, store
   and zone completion with the Q switches. Combine payloads as 0100h+l.
3. **Скобки и штрих**, Y179–185. Keep the pending instruction. Save its
   context on opening a bracket, compute the nested value in χ and
   restore the context on close. Convert an integer to 20. For each
   extra prime emit 30 pointing at the next address. Fold the last
   address into the pending opcode. For a destination start with 16,
   adding one modifier per prime. Set the index bit for 20 after the
   operand. A dot finishes the formula and restores the load seed.
4. **Метки и предикаты**, Y186–188. Define a label at N. Compare with
   03, 04 or 14. For 36 suppress signs before testing inequality.
   Branch on ω via 21, followed by optional 22. Resolve a forward
   reference through a jump in R when the target becomes known.
5. **Циклы**, Y188–191. Read step 1 or 2 and a literal maximum or
   modifier address. Emit optional 30, then 25 with stride bit 4000
   for step two. An outer loop starts each iteration with −20 7777
   and 16 s. Close with 24 to the iteration start. Inside another
   loop restore its offset by 30 s then 25 3777 or 25 7777.
6. **Вхождение и завершение**, Y191–195. Emit 20 T, 16 γ, 02 a,
   22 δ with T immediately after the call. Preserve true addresses and
   raw blocks during label correction. Write the completed zone, carry
   labels forward, and write R at end of input. Print by loading then
   executing 32. Emit 37 with an optional operand for a stop.
7. **МПР**, Y174, Y195–196. At k emit 20 (k+2), 16 3734, 22 3445.
   Increment the pointer before fetch. Split each full operand into a
   signed mantissa (sign bit 36, magnitude 8–35) and a signed order
   (sign bit 7, magnitude 1–6). Operate on virtual S and R, merge the
   fields on 16, and return after the zero sentinel.

## Reconstruction decisions and limits

| Evidence | Implemented choice |
|---|---|
| Y166–168, shared storage endpoints | Explicit cell declarations replace automatic allocation. Both passes emit directly with a pending opcode, using 1662 for the native bracket stack, parallel rank cells and full runtime temporaries 5600–5646. Depth limits are 12 brackets and 7 loops, with 40 binary operators per formula. |
| Y168–169, operator handoff | Initialize 0006 to 2200. Record even single zones and halt at 1402 (next PC 1403). On a single-zone job the operator can install data and runtime then enter 2200. Use the reload deck for repeatable jobs. |
| Y169–174, input | English spellings and the zone separator are editorial. Code 42 is a local extension for register load. Calls accept a single primed address and two untagged address pairs. Use the host to preflight decks. The native program assumes grammatical input and checks physical bounds during emission. |
| Y186–194, correction | Native tables at 2000 and 2100 separate definitions from pending jumps. All forward labels use permanent slots 3765–3776, at most 12 distinct forward labels. Backward branches are direct. This avoids scanning native blocks for fixups. Reserve 3750–3753 for a full-width absolute comparison and 3755–3763 for counters. Both loop endings restore by lexical depth. |
| Y168, Y193–195, storage | Record from 2200 in each segment, advance logical N across segments, limit linked output to 1500 halfwords or stop before 3445 with floating code. Switchboard tape zone is 0177. The reload stub needs a free contiguous range below 2200. Reserve the bootstrap 0000–0010 and check the listing for other live cells, including library scratch and return cells. |
| Y195–196, arithmetic | The [Ural interpreter](../../tools/era_float.asm) enters via 3445 with body at 0500 and workspace from 1410. It aligns by signed shifts, uses hardware multiply, divide and normalization, then truncates to 28 magnitude bits. Arithmetic zero becomes +0, simple copies preserve the mantissa sign. Halt 2 signals division by zero and halt 3 an exponent outside ±63 decimal. These rounding and exception choices are editorial. The [rational oracle](../../tools/era_float.py) truncates from exact values, so lost guard bits can matter near rounding boundaries. Its p/q helpers convert Smolnikov’s separate order and mantissa. |
| Y225–237, worked examples | The 33 forms use the expression reading of Y227 row 25. The sparse example retains the two inferred operands on Y237. See the [printed-program fixtures](../../examples/historical/README.md). |

Run `make test-era` for the two translation paths, magnetic reload,
historical outputs, packed arithmetic, exceptions and invalid inputs.
`make test-era-extended` adds 64 seeded arithmetic cases. The native
[macro expander](../../tools/era_native.py) only allocates variables and
constants and expands calls, returns and jump tables. Both Ural programs
execute on the ordinary CPU with no translation callbacks.
