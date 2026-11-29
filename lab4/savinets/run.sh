#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
build=$(mktemp -d "${TMPDIR:-/tmp}/kisb-lab4.XXXXXXXX")
trap 'rm -rf -- "$build"' EXIT
flags=(-std=c++17 -O2 -Wall -Wextra -Wconversion -Wshadow -Werror)
if [[ ${SANITIZE:-0} == 1 ]]; then
    flags+=(-O1 -g -fno-omit-frame-pointer -fsanitize=address,undefined)
fi
"${CXX:-c++}" "${flags[@]}" src/*.cpp -o "$build/lab4"
if [[ ${1:-} == test ]]; then
    python3 tests/check.py "$build/lab4"
else
    "$build/lab4" "$@"
fi
