# EMURAL

EMURAL emulates the Soviet Ural vacuum-tube computer. This fork includes
a Qt 6 console, a headless CPU test suite and a
[manual-based audit](reference/audit.md). See the [operator reference](reference/manuals.md),
[Russian excerpts](reference/transcriptions.md) and [scan register](reference/scans.csv).

## Linux quick start

Use GCC or Clang with C++17 and 128-bit integer support, Python 3, make,
Qt 6 Widgets and Qt Test. On Ubuntu install `build-essential python3 qt6-base-dev qmake6`.

```sh
./tests/manual.sh
./tests/qt.sh
./build/qt/ecvm/emural
```

The first command needs no Qt. The second builds both applications with
qmake6 and runs the panel test offscreen. Set `JOBS` for build concurrency
or `BUILD_DIR` to choose another build tree. The key device is
`build/qt/keydev/keydev`. To build without tests, run the following
from the repository root.

```sh
mkdir -p build/qt
(cd build/qt && qmake6 ../../emural.pro && make -j3)
```

## Write and run a Ural program

```sh
make
python3 tools/ural.py asm examples/sequential.asm -o build/loop.mem --tape build/loop.upt
build/ural-run build/loop.mem
```

Look for ten printed values and a halt after 32 tacts. In the Qt drum
window choose **Load drum image…** and select `build/loop.mem`. Loading
replaces the drum and resets the CPU. Leave panel modes off. Single-step
once to see F = 7766 and the change from 420111 to 420100. The two
read-only columns decode the stored halves. To exercise the bootstrap,
mount `build/loop.upt` and use the initial start controls below.

See the [nine examples and tool guide](examples/README.md), [instruction
card](isa/card.md) and [evidence notes](reference/isa.md). Open
`isa/index.html` locally for an offline searchable reference.
Run `python3 tools/catalog.py` after editing `isa/instructions.json`.

## Run published Ural programs

Run `make historical-loader` to [record the 21-zone library and replay
Smolnikov’s loader](library/magnetic.md). The Qt console also accepts the
[ready-made magnetic tape](library/media/runnable.umt) and
[punched demo](library/media/demo.upt).

Run `make test-standard` to check [all 20 Smolnikov routines](library/reconstruction.md),
including fixed and floating roots, decimal conversions and both trigonometric
entry points. The guide explains how to generate a single-call job.

Run `make era-exercises` to build the [31 Chapter VII exercises](examples/era/exercises/README.md)
and the application workbook in `build/chapter7.md`. [Worked results](examples/era/exercises/results.md) include reload timings and memory usage.

Run `make era-apps` to execute [Yushchenko’s chapter VII applications](examples/era/apps/README.md)
for table lookup, piecewise sums, production planning, weighted windows,
linear programming, shop scheduling and square assembly. Each job checks
the host and Ural-native translations and verifies three loading paths.

Run `make era-demo` to boot the reconstructed [ПП-Урал-Эра translator](reference/books/era.md),
compare the native magnetic recording with the host compiler and execute
a packed polynomial, a Smolnikov call and a three-zone loop program.

Run `make pfk` for [Smolnikov’s ПФК](library/pfk.md). It boots a caller,
reads two logical magnetic zones, relocates the logarithm on the emulated
CPU and prints `405427103002`. Run `make historical` to build the
[Kitov–Krinitsky and Yushchenko programs](examples/historical/README.md)
and boot the 900-step Euler job. Both suites are included in `make test`.
See the [complete textbook index](reference/books/README.md) for all 587 PDF pages and the instruction audit.


Run `make log32` to execute Smolnikov’s fixed-point logarithm on 1/2
and 1/4 from both drum and tape. The [library guide](library/README.md)
links the original octal words, annotated listing, chapter VI inventory
and measured differences from the book. Run `make test-library-extended`
for the 100,000-input comparison.

## Load the demonstration program

1. Open the **Punch tape device** window and use the folder button to
   load [tests/loader.upt](tests/loader.upt). Leave the two print modes,
   address stop and tape interlock off.
2. On a fresh machine the drum is clear. To erase it again, focus the
   main keyboard window and hold **F6 and F7** together for one second.
   Press **Начальный сброс**, then **Начальный пуск**.
3. Watch the operation lamps hold 31 during input. Zone 2 supplies the
   loader, zone 3 starts with 37 0000 at 0011 and zone 4 contains packed
   decimal data. Allow about 15 seconds. The indicator window should
   report **Команда 37**, counter 0012 and decoder 37 (octal).
4. To inspect the first decimal value, set the command keys to **02 5724**,
   press the left **И**, then **Однотактный режим**. Use **Вз** to
   release keys. With both format switches set to decimal, press the
   one-shot accumulator print button. The printer should show **−937689432**
   with the decimal point implied.

For a listing, position the counter with 22 0002 and single step, select
print I, then press Пуск. Stop with Остановка. Print II executes commands
and prints each command followed by its result. Switch printing off before
another boot.

## Diagnostics

Use `./build/qt/ecvm/emural --trace build/run.log` to record a session.
The file is replaced on startup. Each line starts with a decimal tact
number and event name, followed by octal values. A state row records
counter, command, decoder, accumulator, arithmetic register, status,
phase, stop reason, original command and F. A selected row gives the
original command and F before the tact. An execute row gives the PC
and effective command. See [CPU types](ecvm/ural_cpu.hpp) for enum order.
Other rows identify execution, drum writes, tape seeks and print events.
The [audit](reference/audit.md) lists timing approximations, unsupported
operations and remaining evidence gaps.

## Original screenshots

![panel](https://github.com/starling13/emural/assets/19434095/877c78d2-4ae5-499d-b039-fba764f00715)
![pult](https://github.com/starling13/emural/assets/19434095/35a9020c-c5b4-4d32-a9a5-8e0822e3ace0)
