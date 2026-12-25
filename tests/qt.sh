#!/bin/sh
# Build both applications and exercise the panel without a desktop.
set -eu
cd "$(dirname "$0")/.."
src=$PWD
build=${BUILD_DIR:-"$src/build/qt"}
mkdir -p "$build/panel"
build=$(cd "$build" && pwd)
(
    cd "$build"
    qmake6 "$src/emural.pro"
    make -j"${JOBS:-3}"
    cd panel
    qmake6 "$src/ecvm/ecvm.pro" CONFIG+=panel_tests
    make -j"${JOBS:-3}"
)
python3 tools/ural.py asm examples/sequential.asm -o "$build/panel/test.mem"
python3 tools/era.py build examples/era/demo.era -o "$build/panel/era"
make build/ural-run
python3 tools/era_apps.py sigma -o "$build/panel/sigma"
python3 tools/era_apps.py square -o "$build/panel/square"
python3 tools/era_exercises.py E15 --variant minus-prime -o "$build/panel/E15"
python3 tools/era_exercises.py E14 -o "$build/panel/E14"
python3 tools/era_exercises.py E30 -o "$build/panel/E30"
QT_QPA_PLATFORM=${QT_QPA_PLATFORM:-offscreen} "$build/panel/panel-tests" "$build/panel/test.mem" "$build/panel/era/translate.upt" "$build/panel/era/reload.upt" \
    "$build/panel/sigma/native.umt" "$build/panel/sigma/reload.upt" \
    "$build/panel/square/native.umt" "$build/panel/square/reload.upt" "$build/panel"
