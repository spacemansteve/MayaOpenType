#!/bin/sh
set -eu
cd "$(dirname "$0")"
python -m pytest -q
python verify.py
python check_repertoire.py
python -m mot reference --tokens 'A vj B hj C' --svg build/precedence.svg > build/placements.json
if [ "$(uname -s)" = Darwin ] && command -v swift >/dev/null; then
    swift -module-cache-path "$PWD/build/swift-cache" native.swift build/maya.ttf > build/native.txt
    cat build/native.txt
fi
