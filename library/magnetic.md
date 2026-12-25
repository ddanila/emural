# Record and load the Ural library

[Runnable tape](media/runnable.umt) · [Manifest](media/runnable.json) ·
[Printed tape](media/printed.umt) · [Manifest](media/printed.json) ·
[Loader](media/loader.upt) · [Demo](media/demo.upt)

Each magnetic image contains ПФК in zone 0011, ten floating routines
in 0066–0077 and ten fixed routines in 0166–0177. The runnable tape
applies [three reviewed corrections](reconstruction.md). Manifest
lengths count 18-bit halves in decimal. Corrections give octal offsets
from the start of the zone. SHA-256 covers the serialized zone including
its header and final newline.

## Reproduce the workflow

Run these commands from the repository root.

```sh
make historical-loader
make test-magnetic test-historical-loader
```

The first target includes `make library-tape`. It builds two recording
programs and two reference images in `build/media`. Each punched program
boots, writes all 21 zones using 31/03 and stops after 2,168 logical
tacts. The build compares both recorded images byte for byte with their
references before running the loader and demo. To operate manually with
the headless runner, use the following commands after building.

```sh
cd build/media
../ural-run record-runnable.upt --magnetic-write --dump-magnetic my.umt
../ural-run loader.upt --magnetic my.umt --resume-at 0005 --resume-at 3720 --dump-drum final.mem
../ural-run demo.upt --magnetic my.umt --resume-at 0005
```

Mounting with `--magnetic` defaults to read-only. Add `--magnetic-write`
to edit a copy or use it alone for blank tape. Recording requires a
distinct `--dump-magnetic` destination. Only completed zones are exported.
A blank medium with no completed zone produces no file. An interrupted
replacement leaves the previous zone intact. Keep the output separate
from inputs, traces and drum dumps. Each `--resume-at` names the executed
37 instruction in octal, one per expected stop in order. Other stops
remain visible. Use `--retry-magnetic` separately for read-only retry jobs.

## Operate the Qt console

1. Start with a clear drum. Open **Магнитная лента** and choose **Новая**
   for blank writable media. Mount `record-runnable.upt` in the punched
   drive and press **Начальный пуск**. After the halt, save the 21 zones
   with **Сохранить как…**. Alternatively, open the ready-made
   `runnable.umt` with **Открыть**. Existing images mount protected.
2. Reset and clear the drum before the loader run. Keep the magnetic
   tape mounted. Load `loader.upt` in the punched drive. Press **Начальный
   пуск**, then **Пуск** at 0005 and again at 3720 after checking +0.
   The final halt at 3731 shows checksum `523767333650` in direct code
   in R. The command counter shows the next address at each halt.
3. For the separate calculation, reset, clear the drum and start
   `demo.upt` with the runnable magnetic tape. Resume once at 0005.
   The printer receives `160342031701` and `101103000614`. These encode
   0.707106782 and 0.412180318 in packed decimal.

The drive shows head, octal zone, direction, progress and an asterisk
for unsaved changes. Its protection switch controls media permission.
The console's magnetic **блокировка записи** independently inhibits
recording. Release **остановка при обращении** to resume a magnetic
access from search (Z5). Drum protection applies to reads into memory.
Pause and resume retain partial recordings. Reset cancels them.
Finish or reset a transfer before changing media. Closing the drive
ejects it after handling unsaved changes. Reopen it from the punched drive.

## What survives and what was reconstructed

M numbers identify one-based scans of [Smolnikov](../reference/SHA256SUMS).
The [annotated source](loader.asm) and [listing](media/loader.lst)
preserve M262–263, printed pages 261–262. M261 gives the memory map.
The book omits the application and its numbers. All decks use substitute
zones 4–6, with unused application locations zero-filled. Zone 6 contains
96 labelled test fractions. For index i from 0 to 95 take the remainder
of (16 + 48i) divided by 127, replace zero by 127, and divide by 128.
The first two are ⅛ and ½. The converter writes the fractions back at
5500–5776. The maximum measured absolute error is two units of 2⁻³⁵.

| Deck | Changes and observed result |
|---|---|
| [Literal](media/literal.upt) | The first group ends at 0072, leaving 0073 empty. Conversion overwrites ПФК at 3710–3717. The sine loader enters damaged code and halts at 3713 with these inputs. |
| [Loader](media/loader.upt) | Read through 0073. At 0055 jump to the [zone 5 reconstruction](reload.asm) which performs the displaced loop test and reloads and checks ПФК after the last iteration. |
| [Demo](media/demo.upt) | The reconstructed loader branches from 0073 to the [zone 4 application](demo.asm). It calls sine at 1320, exp(X)/4 at 1364 and the printer at 3732 twice. |

The successful loader reads magnetic zones 0011, 0176, 0011, 0173,
0170 and 0177 in that order. The exponential overwrites the spent sine
trailer. The printer replaces part of ПФК. Its checker stops with +0 at
3720 on the runnable tape and −0 at 3722 on the printed one. Resuming
the success stop sums full cells 4000–7774 and writes the result at
7776. The [regression](../tests/library_loader.py) independently sums
the drum and compares the three relocated bodies and all inputs. The
checksum is specific to these reconstructed fixtures.

## Recording model

M139–143 and K34 distinguish input via 01 and 02 from output via 03.
The first address selects width. The third instruction supplies the
inclusive end, wrapping through 0000. A full transfer requires even
endpoints. The two heads have separate zone ranges 0000–0177 and
1000–1177. A new recording replaces the entire addressed zone.

M142 advances the end in the command register by four for recording.
The model shows this adjustment modulo 4000 while retaining the width
bit and records only through the specified endpoint. The printed
limit of 3772 numbers and the example from 4006 through 4000 leave
the units ambiguous. We limit short recordings to 3772 halves and
full recordings to an address span of 3772 (1776 full words). The
existing reader continues to accept up to 2048 halves per zone.

M142–143 describe a faulty repeated selection of the endpoint that
can issue an extra 01 and raise φ. The emulator retains the corrected
behavior. Seek time, physical motion and erase gaps are outside this
logical model. Trace events distinguish seek, record start, data,
commit, completed reads and failures.
