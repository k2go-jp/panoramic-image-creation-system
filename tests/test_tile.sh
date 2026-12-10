#!/usr/bin/env bash
# scripts/tile.sh を 3000x1000 の合成画像で確かめる。
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORK="$(mktemp -d)"; trap 'rm -rf "$WORK"' EXIT
vips xyz "$WORK/xy.v" 3000 1000
vips cast "$WORK/xy.v" "$WORK/panorama.tif" uchar
bash "$HERE/scripts/tile.sh" "$WORK" > "$WORK/tile.out"
P="$WORK/tiles/ImageProperties.xml"
fail() { echo "FAIL: $*"; exit 1; }
grep -q 'WIDTH="3000"' "$P" || fail "WIDTH"
grep -q 'HEIGHT="1000"' "$P" || fail "HEIGHT"
N=$(sed -n 's/.*NUMTILES="\([0-9]*\)".*/\1/p' "$P")
A=$(find "$WORK/tiles" -name '*.avif' | wc -l | tr -d ' ')
[[ "$N" == "$A" ]] || fail "avif $A 枚、NUMTILES $N"
[[ -z "$(find "$WORK" -name '*.png')" ]] || fail "png が残っている"
[[ -f "$WORK/preview.jpg" ]] || fail "preview.jpg がない"
echo "PASS: $A tiles"
