#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -f "$tmp/ural-run" "$tmp/manual" "$tmp/loader.upt" && rmdir "$tmp"' EXIT
python3 tests/loader.py >"$tmp/loader.upt"
cmp tests/loader.upt "$tmp/loader.upt"
"${CXX:-c++}" -std=c++17 -Wall -Wextra ${CXXFLAGS:-} -Ilibural -Iecvm \
    tests/manual.cpp ecvm/ural_cpu.cpp libural/ural.cpp -o "$tmp/manual"
"$tmp/manual"
"${CXX:-c++}" -std=c++17 -Wall -Wextra ${CXXFLAGS:-} -Ilibural -Iecvm \
    tools/ural-run.cpp ecvm/ural_cpu.cpp libural/ural.cpp -o "$tmp/ural-run"
result=$("$tmp/ural-run" tests/loader.upt)
printf '%s\n' "$result" | python3 -c '
import json, sys
s = json.load(sys.stdin)
assert (s["reason"], s["pc"], s["printer"], s["tapeError"]) == ("halt", "0012", [], 0)
'
