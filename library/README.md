# Smolnikov’s standard subroutines

The original fixed-point logarithm computes **ln(X)/32**. The transcription
passes the printed checksum. On 100,000 distinct positive machine inputs
the routine always returned, but **2,015 outputs exceeded the published
absolute error bound**. Seven of those inputs triggered overflow.

## Run the original words

From the repository root, run `make log32`. The two printed results should
be `405427103002` and `413056206000`. They represent negative fractions
in direct code. The final halt loads zero, so read the printer array.
The target generates a drum image, bootable punched tape and trace in
`build/`. Both images also work in Qt.

For a custom run, provide one or more 12-digit octal input words and an
even octal base. The following example includes the smallest positive
fraction, one half and the largest positive fraction.

```sh
make
python3 tools/smolnikov.py --base 1200 000000000001 200000000000 377777777777 -o build/my.mem
build/ural-run build/my.mem --trace build/my.trace
python3 tools/smolnikov.py 200000000000 -o build/my.upt
build/ural-run build/my.upt
```

[Original relative words](log32.oct) · [Annotated assembly](log32.asm) ·
[Address listing](log32.lst) · [Library catalogue](catalogue.csv)

## Source map and conventions

M refers to one-based scans of Smolnikov’s *Программирование на машине
«Урал»*, T to technical description volume 2. See the [edition
hashes](../reference/SHA256SUMS). In this section of Smolnikov printed
pages are scan numbers minus one. The catalogue covers M249–325,
including the start of the bibliography. The two sets of ten routines
each count sine and cosine together. Addresses, zones, memory lengths and
words are octal. Scan IDs, errors and tact counts use decimal.

* **Indexed** records locate routines and summarize published claims.
  A dash means no value recorded. Scratch ranges for untested routines
  give the common allocation, with individual usage still to check.
* **Reviewed** covers the calling convention and layout. **Mask** marks a
  checked relocation example. **Checksum** indicates transcribed words
  checked against the book, without validating the function.
* **Relocated** records agreement with the offline model. **Relocated-M256**
  requires the signed-zero option. **Executed** covers ПФК itself.
* **Tested-discrepancies** marks the logarithm, the only routine with a
  full numerical campaign. No M-20 instructions or library binaries enter
  the reconstruction. The [Koshechka Б-9 study](https://github.com/ddanila/koshechka/blob/main/RESEARCH.md#historical-programming-and-libraries)
  supplied the approach of testing published words against independent mathematics.

M254 and M281 give the fixed-point call. Place the return address in
3771, load X into S and jump to the base. The exit pair 30 3771 / 22 0000
modifies the fetched jump. The stored instruction remains intact. The
generated caller at 0020 adds PRINT at each return address and a final
HALT. The routine uses four full scratch cells at 3710, 3712, 3714 and 3716.
Both signed zeros and negative arguments halt at relative 0034. The
next PC is then base + 0035. M289–290 describe the floating convention
with mantissa q at 7774 and exponent p in S, scaled by 2⁻¹⁷.

### Checking and relocating

Each .oct row starts with a half address (absolute for ПФК) followed by up to eight
18-bit words. Pair adjacent halves high first. M281 covers 0000–0034.
M282 supplies 0035–0053 and the trailer. Check all words preceding the
final full checksum, including parameters, before relocating. The tests
also assemble the annotated source and compare every half and listing line.

M255–257 place the relocation masks in reverse storage order, then the
last modifiable offset and the span back to the first. Read S₁ from
its highest magnitude bit. A continuation uses the low one as a marker
after 34 selection bits. Ignore trailing fill after the final selection.
The two-mask arcsine example on M287–289 independently checks the
transition. For log32 the mask is 363460657777 and the range is 0001–0027.
The [tool](../tools/smolnikov.py) adds the base to the 13 selected
commands, preserving the index and full-word bits. It rejects bad checksums,
invalid mask ranges, nonlocal targets, odd bases and overlaps. Only the
relocated body is installed. Memory is reserved for the whole source
including the trailer during placement.

This is the offline equivalent used for these listings. M259–263 describe
the historical ПФК at 3660–3777, with entry 3660 for its own checksum,
3700 for library formation, work at 0002–0011, and return to k+0005.
A checksum failure stops with the zone command for retry. The decimal
output routine loads last because it reuses part of the same memory.
The `make log32` tape contains pre-relocated code. Run [`make pfk`](pfk.md)
to execute the original checker and relocator with logical magnetic input.
The arcsine case exposes a disagreement over SHIFT on negative zero.

### Evidence that changed the CPU

| Listing | Printed checksum | Previous CPU model | Current CPU and independent sum |
|---|---|---|---|
| [Tangent](tan.oct), M279 | 522073220625 | 522073220625 | 522073220625 |
| [Fixed logarithm](log32.oct), M281–282 | 001776403237 | 401776403236 | 001776403237 |
| [Floating logarithm](ln.oct), M314–315 | 143027217125 | 543027217124 | 143027217125 |

The first divergence on the fixed listing occurs when carry wraps across
the accumulator. T35, T70 and T127–128 route this carry into the lowest
of six extra positions. Keeping it there changes the low digit after
conversion. T68, T168 and T171 route the overflow position directly to
the stored sign while the sign trigger controls fraction inversion.
This explains the other changed digit. The CPU tests execute 26, 16 and
02 and compare with a separate sum reduced modulo 2⁴³ − 1. The earlier
synthetic checksum example now prints 400000000007 on positive overflow.
No historical constant was changed.

### OCR review

PP-OCRv5 supplied the initial index. Visual checks covered the call,
commands, data, masks and checksums of the three transcribed listings.
Targeted local Qwen3-VL 4B readings of M281–282 were mixed. The command
crop degenerated into repeated zeros. For the last half of the checksum
Qwen proposed 403337. The scan, PP-OCR and independent calculation agree
on 403237. M281 at 0011 reads 01 4042 despite the fragmented PP-OCR
opcode. Keep the raw scans and model outputs local. See the [OCR
workflow](../reference/README.md) for tooling and model provenance.

## Numerical and timing audit

Run `make test` for the routine CI campaign or `make test-library-extended`
for the larger one. [Tests](../tests/library.py) use the production CPU
with default overflow handling. Inputs include normalization boundaries,
neighbors of powers of two and of the reduced polynomial center, the
two positive endpoints, and seeded samples across all 35 exponent bands.
Calls reuse the same routine with distinct return addresses. Separate
drum and tape checks at 0100, 1200 and 3400 inspect writes, command
preservation, S on return, control flow and the loop counter.

M280 claims an absolute error at most 2⁻³³, or four units of the final
fraction bit. The reference uses 70-digit decimal ln on the exact
represented value. One unit is 2⁻³⁵. These measurements describe samples.

| Run | Ordinary inputs | Above bound among ordinary | Worst ordinary error in units | Overflow inputs | Unexpected stops |
|---|---:|---:|---:|---:|---:|
| [4,096](log32-4096.json) | 4,089 | 136 | 4.816250 | 7 | 0 |
| [100,000](log32-100000.json) | 99,993 | 2,008 | 5.323480 | 7 | 0 |

* **Overflow.** For raw positive magnitudes 1–7 the normalization exponent
  is −34, −33 or −32. At relative 0002 the first division forms p/32.
  Its magnitude reaches or exceeds one. The CPU sets φ and skips 0003,
  producing a large error in each case. Blocking φ prevents the skip
  but cannot restore a normal fixed-point quotient. The worst observed
  absolute error was about 0.704 at 000000000007. Historical quotient
  behavior outside the representable range remains uncertain.
* **Ordinary results.** All 99,993 agree with a separate integer evaluation
  of the printed octal polynomial with rounding at each operation. The
  largest absolute error was 1.54934 × 10⁻¹⁰ at 000002002330. Even X = 1/2
  misses the bound by about 0.045 units. M280 gives a₃ as 0.009405453323.
  M282 gives 002323625250 (about 0.009428342106). M315 uses 002320625250
  in the related floating routine. These readings were checked separately.
  The fixed listing retains its own checksum-confirmed value. The evidence
  does not establish which coefficients the author used for the error claim.
* **Timing.** M280 gives 34 working tacts. Ordinary traces show 34 through
  30 3771 and 35 through the return jump. There are 28 instructions on
  that path, with one extra tact for normalization and three extra for
  each division. The overflow path takes 34 including the jump. Caller,
  printing, bootstrap and stop are excluded. The book’s counting convention
  remains open.

The checked reports pin these discrepancies. A change in the measurements
requires renewed investigation. Passing CI means the published words and
observed behavior are reproducible.
