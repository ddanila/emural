# Yushchenko’s applications on Ural-1

These are executable reconstructions of chapter VII §§1–7 of
*Адресное программирование* (1963). The [chapter inventory](../../../reference/books/applications.csv)
covers Y238–287, printed pp. 235–284. Scan IDs follow the
[edition register](../../../reference/books/README.md). The book gives
algorithms. **All numeric datasets here are substitute inputs.**

## Run and inspect

See the [overlay guide](overlays.md) for §§3–6, including commands,
media, diagrams and limits. The single-deck examples below cover §§1, 2 and 7.

From the repository root, `make era-apps` builds and verifies the default
jobs below. Use `make era-lookup`, `make era-sigma` or `make era-production`
for one job. Try a different dataset with

```sh
make build/ural-run
python3 tools/era_apps.py production --data examples/era/apps/production/multiple.json \
    --verify build/ural-run -o build/multiple
python3 tools/era_apps.py production --data examples/era/apps/production/multiple.json \
    --literal -o build/multiple-printed
python3 tools/era_apps.py sigma --literal -o build/sigma-printed
```

Open `report.json` in the output directory. It records the variant, symbols
and array extents, generated code size, reserved drum ranges, per-run
counters, octal printer output, result words, decoded values and reference
checks. Numeric inputs and counts are decimal. Drum addresses and raw
words are octal. A result from a failed verification does not replace a
previous verified report. Use a separate directory for each variant.

| Default input | Data halves | Code halves | Direct instructions | Direct tacts | Magnetic reload tacts |
|---|---:|---:|---:|---:|---:|
| [Grid](lookup/grid.json) | 35 | 89 | 145 | 145 | 2,285 |
| [Piecewise functions](sigma/table.json) | 390 | 176 | 518,190 | 521,496 | 523,729 |
| [Production chain](production/chain.json) | 32 | 65 | 237 | 237 | 2,353 |

The code column counts the emitted stream including interpreted operations.
The separate interpreter, switchboard and scratch space are in the memory
report. The runner counts an instruction on its first tact, so a group
transfer counts once. Reload times include the bootstrap. All runs stop
on overflow, an unexpected halt, a timeout or a ten-million-tact limit.

The [builder](../../../tools/era_apps.py) expands the named arrays in
each `main.era` into `application.era` with concrete cell declarations.
`initial.asm` contains the data. Use `application.lst` to trace each
instruction to a source line. The [Эра toolchain](../../../reference/books/era.md)
builds one six-bit deck. The Python and bootable Ural translators must
produce identical magnetic images. The builder compares the complete
application data area, printer and stop PC from three executions of
`program.mem`, `program.upt` and `reload.upt` with `native.umt`.
The [independent checks](../../../tools/era_oracle.py) never supply
answers to the Ural programs.

### Replay on the Qt panel

Run `make era-sigma`. Start with a clear drum, mount
`build/era-apps/sigma/native.umt` read-only, insert the sibling
`reload.upt` in the punched reader and use **Начальный пуск**.
Inspect the first full result at 4060. It should be `202000000007`,
packed 65. The nominal 10 ms tact makes this a long job on a timed panel.
The [offscreen test](../../../tests/panel.cpp) uses the same drives at full
speed. To produce your own recording, first boot `translate.upt` with a
blank writable tape, save at the 1402 halt, clear the drum and replay as above.

## §7 — Table lookup, Y281–283

[Program](lookup/main.era). Enter nonnegative grid coordinates in integer
units below 131072. The step must be positive. The last grid coordinate is
`origin + (len(values)-1)*step`. Keys and values are equal-length arrays
of unsigned 18-bit word patterns. One run tests all applicable methods.

* **а** Repeated subtraction finds the grid point at or immediately left
  of the query. Test before subtracting to accommodate Ural negative zero.
* **б** For a power-of-two step in the chosen units, mask the offset and
  shift right. Align the short mask to an even address (T162). Both
  methods must produce the same index and value. For any other step
  the binary fields stay zero.
* **в** Search an unordered dictionary for the first matching key.
* **г** Collect all associated values in input order. The first `count`
  entries of `matches` are significant.

Queries outside the closed grid return `valid=0`. Absent keys return
`hit=0` and `count=0`. These editorial conventions distinguish a miss
from a legitimate zero. The default query 19 selects 35 and key 7
collects 11, 35 and 54.

## §2 — Piecewise-constant sums, Y242–244

[Program](sigma/main.era). The two functions share sorted inclusive
interval ends, starting at argument 1 and ending at N. Store one K and
one R value per interval and five coefficients in order. Integers and
fraction strings such as `"1/4"` are accepted. Each point uses six calls
to the same **Сигма** routine. Its arguments are inclusive bounds and
the address of a packed table. It multiplies each overlap length by the
interval value and returns the sum in S. Empty ranges contribute zero.
The builder supplies a conversion table for small integer lengths.

For every a from 1 to 50 and n from 1 to N−100, in that order, compute

```text
d1 = sum R[n+a .. n+50]      d2 = sum R[n+52 .. n+a+50]
d3 = sum K[a .. n+a]         d4 = sum R[n+1 .. n+a]
d5 = K[n]                    d6 = R[n]
s  = (b1*d1 + b2*d2)*d3 / (b3*d4 + b4*d5 + b5*d6)
```

Y242 specifies K(n) in the denominator. The program on Y244 computes
d5 and prints b4 times b5 instead. `--literal` preserves that factor.
For the supplied functions s(1,1) changes from 65 to 97½. The two
variants share the interval convention and empty-range handling.

The packed 28-bit mantissa limits precision. Compare each result with
exact pointwise rational summation, allowing relative error at most
2⁻²¹ and requiring exact zero. The report also counts bitwise matches
to a single packing of the exact result. All 100 default outputs match.
N must exceed 100. The current contiguous result buffer fits N=101
or 102, subject to room for the interval tables. Oversized tables and
zero denominators fail verification.

## §1 — Production requirements, Y238–242

[Program](production/main.era). Solve **x = a + Kx** with nonnegative
demand and a square consumption matrix. Row i, column j gives the
amount of product i needed for one unit of product j. Use nonnegative
multiples of 2⁻¹⁷ and column sums below one. Demand, totals and the
positive tolerance use integer units below 131072. Each multiplication
retains the high half, dropping fractional units.

The builder encodes a sparse column as a group of rows. A product with
no inputs has a zero-rate placeholder to ensure its demand is counted.
For each group consume the pending amount once if it reaches epsilon,
add it to the plan, then distribute that saved amount to all inputs.
Record a new pass when an update reaches epsilon. The equality rule
follows the strict less-than test in the Y242 listing. Print alternating
pending and accumulated values for every product after every pass.

Y241 describes applying the amount to all relevant coefficients. The
listing on Y242 clears it inside the row loop. `--literal` performs
the row-by-row update and clearing as printed. The
[multiple-input witness](production/multiple.json) gives 64, 32, 0
instead of 64, 32, 16. The exact solution and residual remain visible
in both reports.

The reference separately solves the rational linear system and replays
the integer iteration from the dense matrix. Verify every pass, pending
amounts, plan, tolerance and the residual bound from truncating each
nonzero product. The iteration reference rejects more than 512 passes.
Other fixtures cover independent products, a chain, a cycle, zero demand
and the exact tolerance boundary.

## Regression suites

`make test-era-apps` covers the chapter inventory, boundary queries,
the printed conflicts, all six production fixtures, a skipped group,
input rejection and media parity. It also runs under `make test`.
`make test-era-apps-extended` adds 36 seeded jobs and nine more triangle sizes.
