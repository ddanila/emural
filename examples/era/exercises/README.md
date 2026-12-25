# Yushchenko’s Chapter VII exercises on Ural-1

[Worked results and costs](results.md) · [Chapter catalogue](../../../reference/books/applications.csv) · [Applications](../apps/README.md) · [Translator](../../../reference/books/era.md)

The exercises on Y283–287 (printed pp. 280–284) ask for algorithms.
These solutions, numeric inputs, program layouts and decks are reconstructions.
All examples use substitute data. The scan clearly numbers exercise 8 on Y283.
The [discrepancy register](../../../reference/discrepancies.csv) records the
correction and two ambiguous prompts.

## Run the workbook

From the repository root, run `make era-exercises`. Open `build/chapter7.md`
for the linked workbook or `build/chapter7.json` for machine-readable results.
The 63 rows include eight application runs and 55 exercise runs. Seven of the
latter repeat the named alternatives under E08 to make the comparison explicit.
Refresh the checked-in digest and five illustrations after a complete build
with `python3 tools/era_workbook.py --publish`.

```sh
make era-exercise E=17
python3 tools/era_exercises.py E15 --variant minus-prime -o build/find
python3 tools/era_exercises.py E30 --data examples/era/exercises/E30/singular.json -o build/det
build/ural-run build/find/reload.upt --magnetic build/find/native.umt
```

For Qt mount the same read-only tape, load the paper deck and use initial
start. The single-exercise Make target takes two digits. Use `--variant`
with the names below. E08 alone runs all seven comparisons. Select one
with `--variant E04`, for example.

The [runner](../../../tools/era_exercises.py) expands the shared templates
and concrete cell declarations into each module's `application.era`.
Read it alongside `source.era.oct` and the job's `application.lst`.
The [overlay loader](../apps/overlays.md) compares the host translation
with native magnetic recording, then checks the complete application
data, stop PC and printer after direct, paper and magnetic loading.
Arithmetic, addressing, search and iteration execute on the Ural CPU.
Look in `manifest.json` for addresses, `report.json` for raw and decoded
values, reference checks and counters, and `result.svg` for the plot.

### Representation and conventions

* Start with the linked JSON examples in [results](results.md). Supply exact
  fractions as strings. Numeric arrays use packed arithmetic unless otherwise
  indicated. Raw words are unsigned decimal encodings of all 36 bits. A raw
  equality search distinguishes the two zeros. Arithmetic comparisons use
  numeric zero. A sign change requires adjacent nonzero values of opposite sign.
* Sequence (7.15) starts with a length, then elements 1 through n. For a
  full-word sequence the header occupies the high half of the preceding word.
  For example, the first two full words after a header at octal 0200 have
  operands 4202 and 4204. Formula (7.16) uses independent bases and lengths.
  Array cursors internally count from zero. Returned positions and matrix
  coordinates start at one. Returned addresses are actual machine operands
  in decimal, including the full-word flag. Zero denotes no match.
* Traversal order resolves ties. Fixed arithmetic stops on overflow. Packed
  arithmetic retains 28 magnitude bits. Verification allows absolute error
  2×10⁻⁶ or relative error 3×10⁻⁶. Exact counts, words and addresses have
  no tolerance. Unsupported dimensions, allocation failures, overflow,
  exhausted series budgets and failed comparisons invalidate the build.
  A run is bounded by 60 million tacts. Use a fresh output directory per job.

## Y283 · E01–E08

The shared [function](function.era) uses |x| below 2 and x²/2 otherwise.
**E01** evaluates x. **E02** prints the inclusive grid x + ih for i = 0…n
with n up to 64. **E03** stores the same grid of values. This uses E02's
grid despite the reference to E01 in the prompt. **E04** maps the function
over a supplied sequence. **E05** sums positive squares P. **E06** also
forms the negative elements' square sum N and returns both P − N and PN.
**E07** returns the address of the first element with |x| ≤ ε.

![Sequence traversal](E04/result.svg)

**E08** demonstrates each technique at least once. Compare the rows in
[worked results](results.md). The same logical input and outputs are used
in each pair. The timings include loading.

| Exercise | Alternative | Mechanism |
|---|---|---|
| 01 | switch | [Computed transfer](E08/switch.era) adds the branch index to a continuation |
| 02 | increment | Increment and test the grid index at the foot of the loop |
| 03 | decrement | Count remaining values down to zero |
| 04 | fixator | Advance the address of the current argument |
| 05 | offset | Add a moving displacement to a fixed base |
| 06 | loop | Use the Эра inner loop formula |
| 07 | fixator | Advance an indirect pointer until the bound holds |

## Y284 · E09–E16

**E09** returns (а) range, (б) the larger odd/even position sum,
(в) positive count, (г) sign changes and (д) Σ xᵢxᵢ₊₃.
**E10** uses the low-bit mask on signed short integers for (а) even sum,
(б) first odd address and (в) sum of the initial even subsequence until
the next running product would exceed ε. Stop that prefix at the first
failure. Continue collecting the other outputs. Intermediate products
and sums must fit 17 magnitude bits.

**E11** computes n! by repeated addition for 0…13. **E12** updates a
Pascal row backwards for C(n,m), 0 ≤ m ≤ n ≤ 37. Both use unscaled
full-word integers. The next central row would exceed 35 magnitude bits.

**E13** runs separate sine, cosine and arctangent series for |x| ≤ 3/4.
**E14** computes sine and cosine jointly for |x| ≤ 3. Angles are radians.
The [series control](series.era) reuses −x² and increases the order by two.
Divide the next sine and cosine terms by the next two factorial factors.
The arctangent update multiplies by the old odd order divided by the new
odd order. Stop after the latest term magnitude (the maximum in E14) reaches
epsilon. Specify 0 < epsilon ≤ 10⁻⁶ and 1…128 iterations. Direct rational
series sums verify results, and tests also call Smolnikov's floating routines.

![Joint series](E14/result.svg)

**E15** counts raw matches and **E16** replaces them in place. The
`standard` scan compares every word. The `minus-prime` variant calls the
[ordered search](minus.era) following Y41–42. It returns the first matching
address in a strided interval or zero. Resume one stride after the hit,
including when the replacement equals the key. This implements the
address-language operation as an Эра subroutine with ordinary Ural instructions.

![Search](E15/result.svg)

## Y284–286 · E17–E22

**E17** computes (а) angle cosine, (б) ‖X‖ − ‖Y‖, (в) maximum paired
product, (г) sign changes of those products, (д) equal component count
and (е) the lagged sum. Smolnikov's sqrt-fp computes both norms. An empty
vector is excluded. A zero norm clears `defined` and suppresses division.
The default lag sum uses xᵢyᵢ₋₁ for i = 2…n. The `literal` run uses the
printed 1…n−1 with a supplied `y0`. That sentinel is editorial.

**E18** selects odd X and even Y components, then exchanges X₂ with Y₁,
X₄ with Y₃ and so on. An unmatched tail remains intact. These are raw
word transfers. **E19** sums and then clears Y at matching X positions.
It supports both searches on the packed X codes.

**E20** extends Y94–95 to overlapping sequences. Specify zero-based source
and destination offsets in one raw buffer. Contiguous transfers choose
direction from the starting addresses. Strided and indirect transfers
gather into drum scratch before scattering. Destinations must be distinct.

![Overlapping transfer](E20/result.svg)

**E21** computes (а) all pair products summed, (б) positive products summed,
(в) equal sign count including zero with zero, (г) sum for i ≤ j and (д)
positive sum for i > j. Parts е and ж evaluate ab/(a²+b²) for i ≤ j with
b from position j and j+3 respectively. Omit out-of-range shifted indices.
A zero denominator clears that entry's validity bit and emits zero.
The default stores both tables in row order. The `print` variant prints
them consecutively with the same validity masks.

**E22** computes (а) the number of α entries occurring in β, (б) the
maximum frequency in β and corresponding α address, (в) the first α
address present and the first absent, and (г) all β addresses matching
the first hit. The default's absent search is an editorial interpretation.
The `literal` variant repeats the first search result as printed.
The `minus-prime` variant verifies the default by ordered searches.

## Y286–287 · E23–E31

Use a square `matrix` or nested `upper` rows of lengths n, n−1, …, 1.
The runner accepts orders 1…8 subject to available drum space. The
[initialization](rows.era) constructs biased pointers on the Ural.
For packed reads [fetch](fetch.era) selects row min(i,j) and uses
max(i,j) as the column. This mirrors a read without expanding storage.

| Exercise | Calculation |
|---|---|
| E23 | Positive strictly upper sum, maximum absolute column sum and index, trace and transpose. Compare copy with in-place `exchange`. |
| E24 | Address of the first word in column one present in any other column. |
| E25 | Replace all key words and save their one-based row and column lists. |
| E26 | Find the column with the highest frequency of one word and return that word and count. |
| E27 | Perform the first three E23 reductions on packed symmetric rows. |
| E28 | Compute A² by dense row and column products. |
| E29 | Read mirrored entries and store the upper triangle of A². |
| E30 | Expand into Ural workspace, select largest absolute pivots, swap row pointers and accumulate the signed pivot product. |
| E31 | Return the first maximum absolute column sum index from symmetric storage. |

E24–26 operate on raw words and have direct and `minus-prime` variants.
E30 is an editorial elimination algorithm. Compare the printed pivots
with exact rational elimination and the determinant with independent
cofactor expansion. Packed rounding can leave tiny residual pivots on
[singular inputs](E30/singular.json). Ill-conditioned cases can fail
verification. A small computed determinant alone does not establish rank.

![Packed symmetric square](E29/result.svg)

## Regression

Run `make test-era-exercises`, `make test-era-exercises-extended` or
`make test-era-chapter7`. The extended suite adds seeded differential
cases across the sequence, vector, search and matrix families. The full
CPU suite runs the standard exercise tests and the offscreen Qt suite boots
E15, E14 and E30 through the panel drives.
