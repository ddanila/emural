#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -f "$tmp/manual" && rmdir "$tmp"' EXIT
python3 reference/check.py
"${CXX:-c++}" -std=c++17 -Wall -Wextra ${CXXFLAGS:-} -Ilibural -Iecvm \
    tests/manual.cpp ecvm/ural_cpu.cpp libural/ural.cpp -o "$tmp/manual"
"$tmp/manual"
