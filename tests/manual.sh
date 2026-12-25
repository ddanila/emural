#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -f "$tmp/ural-run" "$tmp/manual" "$tmp/loader.upt" && rmdir "$tmp"' EXIT
python3 reference/check.py
python3 reference/books.py
python3 tools/catalog.py --check
python3 tests/loader.py >"$tmp/loader.upt"
cmp tests/loader.upt "$tmp/loader.upt"
"${CXX:-c++}" -std=c++17 -Wall -Wextra ${CXXFLAGS:-} -Ilibural -Iecvm \
    tests/manual.cpp ecvm/ural_cpu.cpp libural/ural.cpp -o "$tmp/manual"
"$tmp/manual"
"${CXX:-c++}" -std=c++17 -Wall -Wextra ${CXXFLAGS:-} -Ilibural -Iecvm \
    tools/ural-run.cpp ecvm/ural_cpu.cpp libural/ural.cpp -o "$tmp/ural-run"
python3 tests/accuracy.py "$tmp/ural-run"
python3 tests/programs.py "$tmp/ural-run"
python3 tests/library.py "$tmp/ural-run"
python3 tests/pfk_jobs.py "$tmp/ural-run"
python3 tests/standard_jobs.py "$tmp/ural-run"
python3 tests/historical_jobs.py "$tmp/ural-run"
python3 tests/address_language.py "$tmp/ural-run"
python3 tests/magnetic.py "$tmp/ural-run"
python3 tests/library_loader.py "$tmp/ural-run"
python3 tests/era_jobs.py "$tmp/ural-run"
python3 tests/era_applications.py "$tmp/ural-run"
python3 tests/chapter7.py "$tmp/ural-run"
python3 tests/exercises.py "$tmp/ural-run"
