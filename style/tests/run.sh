#!/bin/sh
# Compiles each style test twice and fails on an error or on a warning in the log of the last run.
set -eu
cd "$(dirname "$0")/.."
out=$(mktemp -d)
status=0
for test in tests/bedrock-reference/*.tex; do
    name=$(basename "$test" .tex)
    for run in 1 2; do
        if ! TEXINPUTS=.: pdflatex -interaction=nonstopmode -halt-on-error -output-directory="$out" "$test" >/dev/null; then
            echo "$name: $(grep -m1 '^!' "$out/$name.log")"
            status=1
            continue 2
        fi
    done
    if grep -q 'Warning' "$out/$name.log"; then
        echo "$name:"
        grep -A2 'Warning' "$out/$name.log"
        status=1
    fi
done
rm -rf "$out"
exit $status
