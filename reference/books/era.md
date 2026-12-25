# ПП-Урал-Эра

Y166–196 (printed 163–193) describes a Ural-1 translator. The source
gives algorithms and some generated instructions. No original executable
deck has been established. Keep this translator distinct from the PP-S
discussion in KK and the executable [ПФК relocator](../../library/pfk.md).

## Inspect the input encoding

[Field codec](../../tools/era.py) · [tests](../../tests/address_language.py)

```sh
python3 tools/era.py pack prime prime addr=7256 store addr=0011 dot halt end
python3 tools/era.py unpack 212117 725616 170011 153730
```

This synthetic packing example crosses a cell boundary inside an address.
The first command produces the four cells passed to the second. The tool
packs numeric pairs, table tags and four-digit address or integer fields,
high pair first. It retains zero padding when unpacking. It checks the
segment size but does not parse the grammar or compile a program.

* Y169–170, table 4. Each short cell holds three two-digit octal fields.
  Ordinary operators occupy 01–14. An address or number has a tag (17 or
  40) followed by two fields carrying four octal digits. A boundary may
  divide the payload. Do not insert padding between its halves. The tag 43
  introduces a count and then native instructions starting at a fresh cell.
* Y171–174. Parentheses and expression order matter. Nested loops restrict
  access to the outer parameter. Calls include a return cell. A native
  operator is copied into the working program. Codes 44 and 45 delimit
  operations performed through the floating interpreter.
* Y174–175 and Y195–196. Exponent bits occupy 1–6, exponent sign 7,
  mantissa bits 8–35 and its sign 36. The printed entry template at k
  is `20 (k+2) / 16 3734 / 22 3445`. The generated zero ends interpretation.
  This layout differs from separate mantissa and exponent conventions.

## Memory and control

Addresses below are octal. Y166–168 distinguish address assignment and
storage allocation from code generation. Input starts at 2340 and a
segment holds 0440 short cells. The generated program starts at 2200
and progressively overlays consumed input. The working area starts at
1662, with a pointer initialized at 1720 and a seed instruction 02 0000.
The printed bounds share endpoints, so do not allocate them all as
independent inclusive ranges.

Y168–169 describe setting an address stop at 1402 and assigning 2200
to cell 0006 to run a single-zone result in memory. At the stop the
operator replaces translator storage with the program data before
transferring control. These are instructions for a historical installation.

Y175–178 identify working pointers and the central dispatch algorithm.
Y179–194 cover token processing, address and bracket handling, labels,
control flow and zone completion. Y193 distinguishes end-of-zone and
end-of-input processing. A faithful translator reconstruction still
requires checked algorithms, address allocation, forward-reference
resolution, I/O and an independently verified output program.
