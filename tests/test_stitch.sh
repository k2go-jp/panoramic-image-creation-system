#!/usr/bin/env bash
# scripts/stitch.sh を手元のテスト画像で通す。
# PICS_TESTDATA に grid/ (r{行}_c{列}.jpg) と grid.env (HFOV, PAN_STEP, TILT_STEP) を置く。
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DATA="${PICS_TESTDATA:-$HOME/Documents/GitHub/pics-testdata}"
if [[ ! -f "$DATA/grid.env" || ! -d "$DATA/grid" ]]; then
  echo "SKIP: テスト画像がありません ($DATA)"; exit 0
fi
set -a; source "$DATA/grid.env"; set +a
WORK="$(mktemp -d)"; trap 'rm -rf "$WORK"' EXIT
# README の例と同じく、入力は相対パスで渡す
(cd "$DATA" && bash "$HERE/scripts/stitch.sh" grid "$WORK")
[[ -f "$WORK/panorama.tif" ]] || { echo "FAIL: panorama.tif がない"; exit 1; }
W=$(vipsheader -f width "$WORK/panorama.tif"); H=$(vipsheader -f height "$WORK/panorama.tif")
ONE=$(vipsheader -f width "$(ls "$DATA"/grid/*.jpg | head -1)")
(( W > H )) || { echo "FAIL: 幅 $W が高さ $H 以下"; exit 1; }
(( W >= ONE * 3 )) || { echo "FAIL: 幅 $W が 1 枚の 3 倍 ($((ONE*3))) 未満"; exit 1; }
if [[ -n "${KEEP_PREVIEW:-}" ]]; then vips thumbnail "$WORK/panorama.tif" "$KEEP_PREVIEW" 2000; fi
echo "PASS: ${W}x${H}"
