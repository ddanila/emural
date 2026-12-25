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

The [additional textbook register](../examples/historical/README.md)
covers Kitov and Krinitsky (1959) and Yushchenko (1963). These PDFs
have a [separate checksum file](historical.sha256) for local copies.

## Local Russian OCR with PP-OCRv5

The current outputs live under `ocr/ppocr/`. The pipeline reads the original
DjVu files and uses two neural networks locally through RapidOCR and OpenVINO.
The first detects text regions. The second recognizes East Slavic text.
Neither stage reads any earlier Tesseract output. The partial fifth book is
already text in `wiki/kopyssky_pirogov_1.md`.

### Setup

Use Python 3.12 with DjVuLibre (`ddjvu` and `djvused`), GNU `sha256sum`,
and DejaVu Sans at `/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf`.
From this directory, install the runtime and download the two ONNX models
once. The hashes come from RapidOCR 3.10.1's model manifest.

```sh
uv venv --python 3.12 ocr/vision-env
uv pip install --python ocr/vision-env/bin/python -r requirements-ocr.txt
mkdir -p ocr/models
base=https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0/onnx/PP-OCRv5
curl -fSL --output-dir ocr/models -O "$base/det/ch_PP-OCRv5_det_mobile.onnx"
curl -fSL --output-dir ocr/models -O "$base/rec/eslav_PP-OCRv5_rec_mobile.onnx"
(cd ocr/models && sha256sum -c ../../MODEL_SHA256SUMS)
```

### Offline recognition and export

```sh
ocr/vision-env/bin/python recognize.py
ocr/vision-env/bin/python export_ocr.py
```

Recognition checks source and model hashes, rotates sideways figures, and
reduces the unusually large scans starting at page 166 of volume 2 by a
factor of three. It retries fragmented lines of prose as a single crop when
the boxes are close together. It accepts a retry only if confidence rises
to at least 0.85 and the length changes by at most 10%.

Each book has three outputs under `ocr/ppocr/`.

- The PDF shows grayscale scans with a hidden, searchable text layer.
- UTF-8 text uses form feeds between pages. Scan numbers start at 1 and
  may differ from printed page numbers.
- The CSV lists each page's character count, mean region score, and count
  of regions below 0.8. It flags pages under 100 characters or with a
  mean score below 0.8. Scores are model estimates, not measured accuracy.

The cache under `pages/<book>/` within that directory contains raw detections
in `NNNN.json` and the selected readings in `NNNN.rows` as JSON arrays of
rows. Each region in a row stores `[left, top, right, bottom, text, score]`
in pixels relative to the rendered page. Reruns reuse these files. Move both
files aside to repeat a page or the entire directory to change models.

Check machine words, formulas, and schematic labels against the scans.
The recognizer sometimes confuses Cyrillic, Latin, and numeric characters.
Use the original DjVu for fine schematic details.

## Compare a single page

The shared [manual-ocr toolkit](https://github.com/ddanila/manual-ocr)
records [the Zhdanyuk trial and its limitations](https://github.com/ddanila/manual-ocr/blob/84f4e403cb405871a03f7636e89f5231607643c0/FINDINGS.md).
From its checkout beside EMURAL, prepare the same crop and reference with

```sh
python3 examples.py ural ../emural/reference runs/zhdanyuk-3
```

This checks the DjVu edition and uses the offline wiki. Follow the
[model setup](https://github.com/ddanila/manual-ocr/blob/84f4e403cb405871a03f7636e89f5231607643c0/SETUP.md)
to compare readings on the crop. These trials leave the book PDFs intact.

## Source register

[scans.csv](scans.csv) indexes the physical scans in reading order. T means
volume 2 (`tu2.djvu`), Z means Zhdanyuk (`zhdanyuk_ural_pult.djvu`).
The [edition hashes](SHA256SUMS) bind these keys to the local images. Use
one-based scan numbers in the searchable PDF or DjVu. For example, Z13
is printed page 12.

The folio column follows the printed sequence, including inferred numbers on
illustrations. A dash indicates a plate outside that sequence or a page for
which no number was assigned. F and T in the illustration column mean
figure and table. A question mark marks a provisional identification by
sequence. Sections separated by a slash share a page. The queue is the
original PP-OCR triage flag. A blank flag gives no assurance of accuracy.

Review states apply to content. Unchecked pages have only catalog information.
Partial means selected claims or passages were checked against the scan.
Verified is reserved for an entire checked page. Unresolved means a specific
reading or identification still needs evidence. Keep these distinctions when
adding excerpts. Check the register with `python3 reference/check.py` from the
repository root. Add `--local` to verify the scans and OCR report alignment.

**Pagination exception.** T164 (p. 148) refers to figures 8.46, 8.47
and 8.48. T165 carries 8.46, T166 starts at p. 150, and T169 carries
8.48. No separate scan has been identified for p. 149 or 8.47. Keep this
gap open when reconstructing normalization timing. The register follows
the contents on T240 and Z21. Page numbers on inserts are deliberately
left unassigned where they would shift later folios.

## Reviewed evidence

Start with the [operator and arithmetic reference](manuals.md). Its
[Russian passages](transcriptions.md) cover selected readings. The
[audit](audit.md) maps these to source files and executable checks.
The links use the same scan IDs as the register. T36 remains open over
the sign in the mixed addition example.

The review started with local PP-OCRv5, checked the pages visually and
compared selected crops against independent local Qwen3-VL readings.
See the [shared OCR tools and crop results](https://github.com/ddanila/manual-ocr/blob/b5597ac/FINDINGS.md).
Z13's packed decimal line matched both readings. T34 required visual
correction of both, using the repeated operand in the register row.
Keep Tesseract for historical comparison only. Retain the DjVu, rendered
pages, raw readings, queues and model files locally. Publish checked
text with its scan number and mark incomplete coverage explicitly.
