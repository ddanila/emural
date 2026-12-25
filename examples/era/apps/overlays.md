# Chapter VII, sections 3–6

These four jobs reconstruct the algorithms on Y244–281 (printed pp. 241–278).
The [page register](../../../reference/books/review.csv) records the selected
readings. The numeric inputs, address assignments, overlay boundaries and
six-bit decks are new. No original executable deck is known for these jobs.

## Replay

From the repository root run `make era-apps` for all seven sections or
`make era-weights era-linear era-schedule era-square` for these four.
For example, to see a puzzle requiring reflection and compare two readings
of the scheduling rule, run

```sh
make build/ural-run
python3 tools/era_apps.py square --data examples/era/apps/square/mirror.json -o build/mirror
build/ural-run build/mirror/reload.upt --magnetic build/mirror/native.umt
python3 tools/era_apps.py schedule -o build/shop
python3 tools/era_apps.py schedule --literal -o build/shop-listing
python3 tools/era_apps.py weights --data examples/era/apps/weights/symmetric.json --literal -o build/divisor
```

In Qt mount the job's `native.umt` read-only, load `reload.upt` and use
initial start. All three entry paths need the magnetic tape. Only the
first overlay is preloaded in `program.mem` and `program.upt`.

| Default job | Peak reserved halves | Largest overlay | Iterations | Reload reads | Reload tacts |
|---|---:|---:|---:|---:|---:|
| [General weights](weights/general.json) | 617 | 31 | 9 | 243 | 63,860 |
| [Symmetric weights](weights/symmetric.json) | 299 | 88 | 9 | 2,430 | 152,096 |
| [Linear](linear/bounded.json) | 724 | 138 | 12 | 88 | 356,587 |
| [Schedule](schedule/shop.json) | 404 | 128 | 6 | 230 | 19,538 |
| [Square](square/triangles.json) | 454 | 167 | 5 | 60 | 9,826 |

Iterations count windows, gradient steps, committed operations or tested
triples respectively. The triangular kernel saves drum cells but gathers
rows repeatedly. Reload includes the initial paper tape and first two reads.

## Magnetic sections

1. The [linker](../../../tools/era_overlay.py) allocates shared arrays and
   expands each named transfer into a jump to a resident seven-instruction
   stub. Each module has its own six-bit input and relocation switchboard.
   Host translation and native recording must agree for every module.
2. The linker assigns consecutive magnetic zone pairs from 1, concatenating
   each module's recorded code and preserving its ten switchboard cells.
   Group reads replace the stream at 2200 and R at 3765–3776, then jump
   to 2200. All addresses here are octal. A transfer never returns into
   overwritten code. Continuations and stack entries live in shared data.
3. Resident stubs start at 0011. Data use 0200–1577 and 1660–2177 with
   additional reservations for packed arithmetic. The linker checks
   collisions, scratch space and peak use against the 2,048 drum halves.
   Each run stops on overflow or a 60 million tact budget. Inspect
   `manifest.json`, `resident.lst`, `application.lst`, module subdirectories
   and `report.json` for addresses, source lines, octal output and counters.
4. The builder compares all application cells, printer and halt PC across
   the three loading paths. Python checks the resulting computations and
   draws SVGs after execution. No Python callback participates in a run.

## VII.3 · Y244–246 · Weighted windows

1. [Main](weights/main.era) advances through every complete window with
   zero-based centres starting at 10. Use the actual row width as stride.
   Y245 starts variant Б at 11 while А starts at 10. Both reconstructions
   use the same domain so the outermost results can be compared.
2. [А](weights/general.era) streams rows from zones 0100 onward and
   accumulates 441 products. [Б](weights/symmetric.era) visits 66 pairs
   with 0 ≤ l ≤ k ≤ 10 and gathers all signs and both permutations.
   A centre appears eight times, an axial or diagonal point twice.
   Divide the corresponding coefficients by eight and two. The optional
   literal divisor reading uses four for the latter points per Y245.
   It doubles the sample scale to preserve half units and keeps the same
   window origins. It only changes this disputed divisor.
3. [Output](weights/output.era) stores and prints each sum. The dense
   reference checks every result. Inspect input, kernel and output heatmaps.
   Input dimensions start at 23 × 23 with up to 64 rows, subject to drum
   space. Integer magnitudes must stay below 512 for samples, 64 for Б
   (32 with the literal divisor) and 256 for weights. Intermediate sums
   must fit signed short words.

## VII.4 · Y246–253 · Linear programming

1. [H1](linear/evaluate.era) minimizes c·x with x ≥ 0 and Ax ≥ b.
   Include the ceiling M − c·x ≥ 0. Save feasible points and tighten M
   to c·x − ε. A feasible value below the supplied lower bound contradicts
   that bound. The report distinguishes this from infeasibility.
2. [M12](linear/gradient.era) starts with the first violated constraint
   and folds in each remaining residual r using
   F ← (F + r − √(F² + r²))/2. Update the scalar once per row after all
   gradient components. The [adapter](linear/root.asm) converts packed
   operands for Smolnikov's relocated sqrt-fp at 1200 and restores R.
3. [M5/M14/M8](linear/move.era) advance along the normalized gradient.
   Start at unit length and halve on a nonpositive dot product with the
   last displacement. Record each step and stop on small step, contradicted
   bound, iteration cap or stationary arithmetic. The 2D plot shows the
   printed path and vertices. Two or three variables and up to 256 moves
   are supported. Supply bounded problems for the exact vertex comparison.
4. The checker uses decimal finite differences, replays step lengths and
   compares the incumbent with rational feasible vertices. A small step
   alone cannot certify objective accuracy. [Early](linear/early.json)
   misses the optimum by about 0.735 with ε = 1/32. The infeasible fixture
   reaches its cap. The separate vertex check establishes infeasibility.

## VII.5 · Y253–267 · Shop schedule

1. [Selection](schedule/choose.era) walks γ batch cursors over α routes.
   Machine IDs index ν from zero. An empty eligibility list models a delay
   outside the shop. [Group](schedule/group.era) finds the first available
   primary and reserve in route order. A reserve requires a primary wait
   above the configured threshold and earlier availability.
2. [Timing](schedule/duration.era) uses integer ticks and setup plus
   ceil(quantity × unit / speed). Equation 7.11 constrains both start and
   finish relative to the preceding operation plus lag. Overlap is legal.
   [Shift adjustment](schedule/roundtime.era) compresses a short crossing
   near shift end if it fits twice the time left, otherwise postpones it.
   Trim a small overrun at the far end. Protect the minimum finish and
   apply the adjustment before comparing candidates.
3. [Competition](schedule/compete.era) retains one provisional ρ entry
   per machine, preferring earlier starts and then smaller priority numbers
   per Y257. The M9 comparison on Y266 suggests larger numbers. With
   `--literal` the first batch changes from 0 to 1. Break ties by greatest
   relative wait above one, then shortest duration, then batch order.
   Compare (accumulated wait + new wait) × route length divided by
   (allowance × one-based operation number) by cross multiplication.
4. [Commit](schedule/commit.era) chooses the earliest provisional start,
   breaking ties by machine ID. Each ω record prints batch, global route
   index, machine, start and finish. The checker ranks proposals independently
   with rational scores and checks coverage, eligibility, overlap and lag.
   Status 2 indicates no eligible primary. See `shifts.json`, `batches.svg`
   and `machines.svg`. Clocks and cross products must fit 17 magnitude bits.

## VII.6 · Y267–281 · Square assembly

1. T1/P1 [enumerates](square/next.era) boundary edge i, unused piece k
   and candidate edge l. The first clockwise polygon is fixed. Exact equal
   squared lengths admit a join. Figure 3 on Y268 gives no reliable vertex
   coordinates. All fixtures are labelled substitutes.
2. T2/T3 [copy](square/join.era) the closed contour and [rotate](square/rotate.era)
   the new polygon onto the reversed edge using dot and cross products.
   Coordinates use 4096 units per lattice step. Division with a remainder
   rejects an off-grid placement and counts it. Each depth has room for
   Σ vertex counts − 2(N−1) vertices and closure. Save the triple, print
   the inserted coordinates and descend.
3. P3 [cancels](square/reduce.era) adjacent reverse edges including the
   seam. [Corners](square/corners.era) requires four clockwise right turns
   with straight intervening runs. The P33 slope product on Y280 appears
   to test +1 and fails on verticals. Dot and cross products avoid division.
   T4 checks squared sides against the requested squared length using
   epsilon in squared units at resolution 1/128.
4. T5/T6 [restore](square/pop.era) the previous contour and resume at
   the next triple. P4/P5 exhaustion [increments](square/reflect.era)
   a binary reflection mask if enabled. A zero printer record denotes
   rollback. See `pieces.svg`, the first 60 events in `search.svg` and
   `result.svg`. The independent search checks every event, exact area,
   separating axes and the convex hull of a proposed solution.
5. The supported domain is convex clockwise lattice pieces with coordinates
   from −10 to 10 and requested side at most 16. Transformed coordinates
   and differences must stay below 32 in magnitude. Exhaustion applies to
   the enumerated full-edge lattice joins only. [Rotated](square/rotated.json)
   uses a 3–4–5 rotation. [Mirror](square/mirror.json) exhausts the direct
   orientation before solving. The triangles require two rollbacks.

Run `make test-era-overlays` for the linker, `make test-era-chapter7` for
the entire chapter or `make test-era-apps-extended` for the application suite
plus extra cases. The chapter suite also includes [all 31 exercises](../exercises/README.md).
