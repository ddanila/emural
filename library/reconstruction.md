# Smolnikov’s twenty standard routines

The [catalogue](catalogue.csv) gives the zone, calling convention, published
domain and scan range for each routine. M numbers count scans in the
[local DjVu edition](../reference/SHA256SUMS), one above the printed
page in this chapter. Each linked octal file preserves the printed
halfwords, including trailers. The runnable versions use the three
explicit edits below. The CPU and the original ПФК are unchanged.

## Run a single call

From the repository root, build the runner and try these examples.

```sh
make build/ural-run
python3 tools/standard.py sqrt 100000000000 --magnetic -o build/root.upt
build/ural-run build/root.upt --magnetic build/root.umt
python3 tools/standard.py cbrt 440000000000 -o build/cube.mem
build/ural-run build/cube.mem
python3 tools/standard.py cbrt-fp 200000000000 --exponent 400002 -o build/fp.upt
build/ural-run build/fp.upt
```

Read the JSON printer array. The square root of ¼ prints `200000000000`
(½). The cube root of −⅛ prints `577777777777`, one unit in the last
place toward zero from −½. The floating cube root of ⅛ prints
`400000000000` and `200000000000`, meaning order −0 and mantissa ½.

* Use the catalogue ID and a 36-bit direct-code word in octal. The high
  bit is the sign and the other 35 bits give the magnitude scaled by 2⁻³⁵.
  For floating routines pass the signed 18-bit order as `--exponent`.
  The input is q × 2ᵖ. The caller saves q at 7774 and passes p in S.
  Ordinary floating results print p in the high half, then q.
* For decimal mantissas, pack nine digits as hexadecimal nibbles, shift
  right once and add the sign. Use an even final digit for lossless
  input. For example, 0.500000000 becomes `120000000000` octal. For
  decimal order r use two packed digits shifted left nine places in the
  short word, with a separate sign. Order +3 is `003000`. The output
  converters print their own results, order first for floating output.
* Use `--cosine` with either sine routine. Fixed input is in turns and
  cosine enters at base+1 (M276). Floating input is in radians and
  cosine clears base+0021 after relocation (M308).
* A `.mem` or ordinary `.upt` uses offline formation. With `--magnetic`,
  the punched caller reads zone 0011 and executes [ПФК](pfk.md) on the
  selected zone. The fixed output converter occupies 3710–3773 and
  loads last, replacing part of ПФК. Its entry is 3732. The caller
  runs its load checker separately in tests because it halts for the
  operator. Set an even `--base` from 0100 with enough space below
  3660 for the complete zone when using ПФК.

## Source and execution record

| Function | Fixed words | Floating words |
|---|---|---|
| Decimal input | [M266–267](from-decimal.oct) | [M293–295](from-decimal-fp.oct) |
| Decimal output | [M269–270](to-decimal.oct) | [M299–302](to-decimal-fp.oct) |
| Square root | [M271–272](sqrt.oct) | [M303–304](sqrt-fp.oct) |
| Cube root | [M274–275](cbrt.oct) | [M305–307](cbrt-fp.oct) |
| Sine and cosine | [M277–278](sincos.oct) | [M308–310](sincos-fp.oct) |
| Tangent | [M279](tan.oct) | [M311–313](tan-fp.oct) |
| Natural logarithm | [M281–282, divided by 32](log32.oct) | [M314–315](ln.oct) |
| Exponential | [M283–284, divided by 4](exp4.oct) | [M316–318](exp-fp.oct) |
| Arctangent | [M285–286](atan.oct) | [M319–321](atan-fp.oct) |
| Arcsine | [M287–289, divided by 2](asin2.oct) | [M322–324](asin-fp.oct) |

Seventeen printed checksums agree. [pfk.listing](../tools/pfk.py) accepts
`printed=True` to retrieve the literal version. Default loading verifies
each old value before applying the following editorial readings.

| Zone | Printed | Runnable | Evidence |
|---|---|---|---|
| 0072 | 0007 = 064055 | 064056 | M312 labels the operand 1/π. M313 places that full word at 0056. This change restores the printed checksum. |
| 0066 | 0142–0143 = 000075 000076 | 000076 000075 | M324 reverses last and span. The masks cover 0001 through 0076. Swapping the pair restores the printed checksum. |
| 0177 | 3772–3773 = 731023240213 | 351027160217 | Both the M269 checker and the independent sum over 3710–3771 give the latter. Only the checksum is changed. The cause of the disagreement remains open. |

The two relative originals halt at 3736 in ПФК. The fixed original
halts at 3722 with minus zero. The revised checksum takes the positive
zero stop at 3720. The runner reports the next PC in each case.

M271 counts 037 halfwords for square root. M272 pads 0037 with zero,
so its mask starts at 0040. Floating cube root has a clear final mask
bit on M307. When the loop expires, 3761 falls through to 3762 and
patches 0047 anyway. The offline relocator follows this behavior.
No change to the printed mask or checksum is necessary.

## Validation and limitations

Run `make test-standard` for [formation and retries](../tests/pfk_jobs.py)
and [numerical calls](../tests/standard_jobs.py). All 19 relative zones run
at three placements through ПФК. The tests compare the selected locations
with local references in the code and compare the entire relocated image
with offline formation. Every routine has at least one result compared
across drum, punched tape and magnetic loading. Both root variants cover
2⁻¹ through 2⁻³⁵, both signed zeros and negative arguments. The ordinary
root samples use absolute and relative tolerances of 2 × 2⁻³⁵. Other
elementary functions use 2 × 10⁻⁸. These are regression tolerances.
Only [log32](README.md) has a 100,000-input study.

* M305 specifies signed zero for floating cube root. At order zero the
  printed four iterations instead give magnitude `062442607715` for
  either zero input, about 0.19753. Negative square roots stop as expected.
* Floating decimal input skips the power loop at r = 0 and still reads
  3730. The caller seeds that pair with 1 − 2⁻³⁵ for this case. A cleared
  pair yields zero for input ½. This initialization is a reconstruction.
* Floating exp(−½) gives about 0.606524712 against 0.606530660.
  The tests preserve this difference.
* Run the emulator with `--block-phi` to prevent the overflow skip for
  reciprocal paths. The flag leaves the overflow indicator set. Tested
  examples include floating atan(1.25), tan(1.25), tan(5), fixed sine at
  −¾ turn and floating decimal output of 2.5. At default settings
  tan(1.25) reaches 5,000 tacts without returning, and 2.5 prints a
  mantissa of 0.625 instead of 0.25 at order +1. The tests exercise both
  settings. The historical panel setting for these cases is unresolved.
