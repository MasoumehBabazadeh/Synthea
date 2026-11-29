#!/usr/bin/env bash
# Build the Oman Synthea extension jar (ground-truth exporter).
# Usage: java/build.sh [path/to/synthea-with-dependencies.jar]
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
JAR="${1:-$HERE/../engine/synthea-with-dependencies.jar}"
OUT="$HERE/build"
rm -rf "$OUT" && mkdir -p "$OUT/classes"
javac --release 17 -cp "$JAR" -d "$OUT/classes" $(find "$HERE/src/main/java" -name '*.java')
cp -r "$HERE/src/main/resources/." "$OUT/classes/"
(cd "$OUT/classes" && jar cf "$HERE/oman-synthea-ext.jar" .)
rm -rf "$OUT"
echo "built $HERE/oman-synthea-ext.jar"
