#!/usr/bin/env bash
# Rebuild the Oman simulation and exporter extension with JDK 17+.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
JAR="${1:-${SYNTHEA_JAR:-$HERE/../engine/synthea-with-dependencies.jar}}"
OUT="$(mktemp -d)"
trap 'rm -rf "$OUT"' EXIT
mkdir -p "$OUT/classes"
find "$HERE/src/main/java" -name '*.java' -print0 | xargs -0 javac -proc:none --release 17 -cp "$JAR" -d "$OUT/classes"
cp -R "$HERE/src/main/resources/." "$OUT/classes/"
jar --create --file "$OUT/extension.jar" --date=2025-01-01T00:00:00Z -C "$OUT/classes" .
mv "$OUT/extension.jar" "$HERE/oman-synthea-ext.jar"
echo "built $HERE/oman-synthea-ext.jar"
