# Published Ural programs

Run `make historical` to assemble all eight programs under `build/historical`
and boot the Euler job. Run `make test-historical` to check the contents of
the drum after both direct loading and the punched bootstrap. To inspect a run,

```sh
build/ural-run build/historical/sparse.upt --dump-drum build/sparse.mem --trace build/sparse.trace
```

These are instantiations of symbolic listings. Addresses and data are octal.
Page numbers, iteration counts and tacts are decimal. The punched images use
the emulator's bootstrap. No original media were recovered.

## Kitov and Krinitsky, 1959

[Электронные цифровые машины и программирование](https://www.computer-museum.ru/books/ecm_i_prog.pdf)
uses the same printed and PDF page numbers. See pp. 145–151 for the Ural
instruction conventions and pp. 187–191 for Euler integration with correction.
The [assembly](euler.asm) implements offsets a+1 through a+61 on p. 191.
We assign a=0020, b=4200, c=4130 and b′=0120. The book omits the output
operators. We append a halt at 0102 and inspect the stored sequence.

Use the table's 3776+2n at 0025. The prose below it gives 4000+(n−2),
which would count half as many pairs for n=900. The indexed store starts
at 4202, ending at 7610. Two subprograms temporarily put jumps in 0037
and 0044 and restore both from the zero at 0000.

The [integer check](../../tests/historical_jobs.py) starts x and y at 1/64.
For each step it evaluates x + (5/2¹⁷)/(x²+y²), predicts y with step 0.01,
advances x by 0.01/64, then corrects y using both slopes. It rounds each
product separately, including the two half-slopes. All outputs match for
1, 10 and 900 steps. The last full word for 900 is **321761227110**.
The emulator uses 58,506 tacts directly and 58,634 with the bootstrap.

## E. L. Yushchenko, 1963

[Адресное программирование](https://files.infoua.net/yushchenko/Adresnoe-programmirovanie_EYushchenko_1963.pdf)
chapter VI, pp. 194–234, is PDF pages 197–237. The examples below use our
data and addresses. Examples 1–6 return via the p. 227 convention to a
harness halt. Example 7 ends with its own 37.

| Printed pages | Example and fixture | Default check |
|---|---|---|
| 226–227 | 1A [Full-word sum](sum.asm), equations 6.6 and 6.7 | 4100 = 160000000007 |
| 229 | 2 [Horner polynomial](horner.asm) | 0103 = 060000 |
| 229 | 3A [Sum up to first negative](prefix.asm) | 0103 = 140000 |
| 230 | 4Б [Indirect sum](gather.asm) | 0103 = 160000 |
| 230–231 | 5 [Strided transfer](stride.asm) | Source stride 2, destination stride 3, n+1 copies |
| 231 | 6 [Irregular transfer](copy.asm) | 0151, 0165, 0132 receive 100000, 440000, 020000 |
| 232–234 | 7 [Sparse matrix times vector](sparse.asm) | 0141–0143 receive 044000, 410000, 044000 |

**Reconstruction at p. 234.** The scan leaves operands blank at l+0020
and l+0023. We infer γ and τ+1. Repeated subtraction leaves the one-based
column in β+i and the zero-based row in c. Equality produces negative zero
and takes the branch. This makes the last column n, including at the end of
the matrix. The printed store also uses τ+1. Tests use integer division and
remainder independently, check the overwritten β array and exercise nonzero
initial output cells. The inferred operands remain editorial.

Chapter V §4, pp. 163–193 (PDF 166–196), describes the ПП-Урал-Эра
translator and its algorithms. Run the [algorithmic reconstruction](../../reference/books/era.md)
with `make era-demo`. No original executable translator deck has been verified.

## Recheck the editions

Keep PDFs local at the paths in the [hash register](../../reference/historical.sha256).
From the repository root, search the embedded text with Poppler and verify
instructions against rendered pages. Text extraction loses some operands,
minus signs and subscripts.

```sh
sha256sum -c reference/historical.sha256
pdftotext -layout build/kitov1959/kitov.pdf build/kitov1959/book.txt
pdftotext -layout build/yushchenko1963/y1963.pdf build/yushchenko1963/book.txt
```

The [full textbook register](../../reference/books/README.md) includes
search instructions, the [CPU evidence](../../reference/books/audit.md)
and [ПП-Урал-Эра field encoding](../../reference/books/era.md).
`make test-historical` also replays the 33 address forms in Yushchenko
pp. 222–225 and selected operation examples.
