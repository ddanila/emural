# Ural reference books

The [EMURAL bibliography](https://github.com/starling13/emural/wiki/en_books)
lists five Russian-language works. The local collection uses the wiki snapshot
`4ea0e04ec1cab3adfe06f60cda15bc14713c00f6`. The scans and offline wiki
are excluded from Git.

| Work | Source | Pages in scan |
| --- | --- | ---: |
| Technical description, volume 2 | [tu2.djvu](https://www.starling13.su/emural/docs/tu2.djvu) | 241 |
| Krinitsky et al., Programming (excerpts) | [krinitsky_progr.djvu](https://www.starling13.su/emural/docs/krinitsky_progr.djvu) | 38 |
| Zhdanyuk, Control panel manual | [zhdanyuk_ural_pult.djvu](https://www.starling13.su/emural/docs/zhdanyuk_ural_pult.djvu) | 24 |
| Smolnikov, Programming the Ural | [Smolnikov_programmirovanie_ural.djvu](https://www.starling13.su/emural/docs/Smolnikov_programmirovanie_ural.djvu) | 331 |
| Kopyssky and Pirogov, Ural, issue 1 (1958) | [Partial transcription](https://github.com/starling13/emural/wiki/kopyssky_pirogov_1) | — |

The fifth entry ends mid-sentence in the wiki and has no linked scan.
The offline copy includes its illustration and the [Zhdanyuk transcription](https://github.com/starling13/emural/wiki/zhdanyuk_pult).

Run `sha256sum -c SHA256SUMS` here to check local scans. The linked server
presented a certificate for `starling13.su` without the `www` hostname.
The downloads used HTTPS with certificate verification disabled. These
hashes record the bytes received and cannot authenticate the publisher.

## Local Russian OCR

Run `python3 recognize.py` from this directory with Python 3, Pillow,
DjVuLibre (`ddjvu` and `djvused`), Poppler (`pdfunite` and `pdftotext`),
GNU `sha256sum`, and Tesseract 5 with Russian language data installed.
The script checks the four scans against the manifest and runs offline.
The initial run used Tesseract 5.5.0 and a local `rus.traineddata` with
SHA-256 `e16e5e036cce1d9ec2b00063cf8b54472625b9e14d893a169e2b0dedeb4df225`.
For a custom model, point `TESSDATA_PREFIX` at a directory containing the
model, `pdf.ttf`, and the Tesseract `configs` directory.

Each book has three local outputs in `ocr/`, named after the source scan.

- The searchable PDF shows grayscale scans with a hidden text layer. Sideways
  figures are rotated for reading. Starting at scan 166 of volume 2, the
  images are reduced by a factor of three to match the preceding pages.
  Use the original DjVu for fine schematic details.
- The UTF-8 text file separates pages with form feeds. Scan numbers start
  at 1 and can differ from printed page numbers.
- The CSV lists word counts and mean Tesseract word confidence. It flags
  pages with fewer than 20 words or mean confidence below 70. These flags
  help prioritize review. They do not measure transcription accuracy.

Per-page text, PDFs, and TSV word coordinates are in `ocr/pages/<book>/`.
Rerunning reuses complete page sets. Move a page's files out of that
directory to recognize it again, or move the whole book directory after
changing models. Check formulas, octal values, and diagram labels against
the scans before using them. The fifth book is already available as text
in `wiki/kopyssky_pirogov_1.md`.
