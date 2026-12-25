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
phase and stop reason. See [CPU types](ecvm/ural_cpu.hpp) for enum order.
Other rows identify execution, drum writes, tape seeks and print events.
The [audit](reference/audit.md) lists timing approximations, unsupported
operations and remaining evidence gaps.

## Original screenshots

![panel](https://github.com/starling13/emural/assets/19434095/877c78d2-4ae5-499d-b039-fba764f00715)
![pult](https://github.com/starling13/emural/assets/19434095/35a9020c-c5b4-4d32-a9a5-8e0822e3ace0)
