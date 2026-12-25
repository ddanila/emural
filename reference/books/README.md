# Two complete textbook editions

The [page register](pages.csv) covers all 295 pages of Kitov and Krinitsky
(1959, **KK**) and all 292 pages of Yushchenko (1963, **Y**). A citation
like Y216 means the one-based PDF page. KK is separate from the K series
of Krinitsky excerpts. See [source links and editions](../../examples/historical/README.md)
and [hashes](../historical.sha256).

[Sections](sections.csv) supplies editorial English search headings for
both books. It includes the general material and the chapters on other
machines. The page register uses the latest section beginning on or before
a folio. Where sections share a page, check the end of the preceding
section too. KK151 finishes the Ural instruction table discussion and
starts chapter VI. KK192 compares program lengths and starts the manual
programming block. The contents omit a chapter number there, so the
section key uses `manual`. The table of contents itself is KK2–7.

KK folios follow PDF numbers. For Y, PDF 4–28 correspond to printed 3–27.
Y29–30 repeat printed 26–27, then Y31–291 correspond to printed 28–288.
The printed sequence includes inferred folios on pages without visible
numbers. This mapping includes the second copy of both pages, keeping
the original order. Y1–3 and Y292 have no assigned folio.

## Search and reproduce

Use Python 3.10+ and Poppler with the [existing neural OCR environment](../README.md#setup).
Put the two source PDFs in the paths specified in the hash register.
From the repository root run

```sh
make books
python3 reference/books.py --search 'Урал'
python3 reference/books.py --search 'алгоритм'
python3 reference/books.py --local
```

The build checks both PDFs and model hashes, renders every page
at 180 dpi with PyMuPDF and runs PP-OCRv5 on the CPU. Detection boxes
and recognized rows remain under `reference/ocr/ppocr/pages/{kitov,y1963}`.
Searchable copies with the neural layer appear in
`reference/ocr/ppocr/kitov.pdf` and `reference/ocr/ppocr/y1963.pdf`.
These grayscale renderings retain the source page order. Use the originals
for visual checks. Export also writes adjacent text files and CSV reports
using the original OCR pipeline's shorter 100-character sparse threshold.
Cached pages resume automatically. Move these directories aside before
changing models or rendering. Poppler independently extracts the embedded
text. The warning about shared object groups in Y did not prevent extraction
of all 292 pages. Neither reading depends on Tesseract.

`build/books/text.jsonl` holds both readings for each page. The four local
text files `{KK,Y}-{embedded,ppocr}.txt` use form feeds between pages.
Search reports the first matching context per reading and page, ignoring
case and normalizing ё and line-end hyphenation. The plain `python3 reference/books.py`
check needs no PDFs or models. The local check compares cached readings
and fresh PDF extraction with the index and local text. Different tool
versions can change counts. Review the diff before publishing a rebuild.

Both text layers are provisional. KK128–134 and KK149–150 have almost
no embedded text. The independent reading recovers searchable table
content on all nine. Columns report stripped text lengths, regions below
0.8 confidence, sparse readings under 150 characters and mean OCR score
below 0.8. The Ural flag records a literal substring in either reading,
including false positives such as *натуральный*. It is not a relevance
judgment.

[Review notes](review.csv) identify particular readings. **Indexed**
means automated coverage, **partial** marks selected evidence, and
**unresolved** flags a specific conflict or missing reading. None of these
states certifies a whole page. Only reviewed passages, reconstructed
programs and metadata are committed. The PDFs and automatic text stay local.

## How the books inform the emulator

| Material | Use |
|---|---|
| KK §§1–25 | Historical context, binary arithmetic, logic and implementation. KK106 specifically describes Ural. |
| KK §§26–30 | Separate Strela and M-3 conventions from Ural §30. See the [machine audit](audit.md). |
| KK §§31–39 | General programming, scaling, libraries and the [Euler replay](../../examples/historical/euler.asm). The following two-address program is for M-3. |
| KK §§40–55 | Checking, numerical methods, program transformations, PP-S and applications. These do not identify a Ural binary. |
| Y I–IV | Address rank, sequence traversal and library methods provide the notation for VI. |
| Y V | [ПП-Урал-Эра](era.md) and its input encoding. |
| Y VI | [Instruction evidence](audit.md), [address forms and operation examples](../../tests/address_language.py) and [programs 1–7](../../examples/historical/README.md). |
| Y VII | [Application and exercise catalogue](applications.csv) and [seven executable reconstructions](../../examples/era/apps/README.md). |

### Chapter VII inventory

The catalogue uses inclusive PDF ranges. Shared boundary pages belong
to both entries. Y238–287 contain seven application sections followed
by exercises through number 31. Y283 ends with an unnumbered instruction
to rework examples 1–7 using different programming techniques. Y284 starts
at 9. **E08 is an inferred catalogue slot** for the unnumbered material.
The scans do not establish whether a separate exercise was lost.

Reviewed entries record a visual check of the relevant algorithm or
exercise prompt. The [application guide](../../examples/era/apps/overlays.md) maps the
selected readings on Y244–281 to the four overlay jobs and records the
conflicts and editorial choices. Exercise solutions remain open.
The implementation column names a directory under `examples/era/apps`.
