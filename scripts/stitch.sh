#!/usr/bin/env bash
# パノラマ画像生成: 行×列に撮った静止画を 1 枚のパノラマ画像 (TIFF) に合成する。
#
#   HFOV=… PAN_STEP=… TILT_STEP=… stitch.sh SOURCE_DIR WORK_DIR
#
#   SOURCE_DIR  r{行}_c{列}.jpg が入ったフォルダ
#   WORK_DIR    作業フォルダ。WORK_DIR/panorama.tif ができる
#   HFOV        1 枚の水平画角 (度)
#   PAN_STEP    列の間隔 (度)
#   TILT_STEP   行の間隔 (度)
#
# 各段階の出力は WORK_DIR/<段階>.log に残る。
set -euo pipefail

SOURCE_DIR="${1:?SOURCE_DIR}"
WORK_DIR="${2:?WORK_DIR}"
: "${HFOV:?HFOV (1 枚の水平画角、度) を指定してください}"
: "${PAN_STEP:?PAN_STEP (列の間隔、度) を指定してください}"
: "${TILT_STEP:?TILT_STEP (行の間隔、度) を指定してください}"

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
[[ -d /Applications/Hugin/tools_mac ]] && export PATH="/Applications/Hugin/tools_mac:$PATH"
for cmd in pto_gen cpfind cpclean pto_var autooptimiser pano_modify nona; do
  command -v "$cmd" >/dev/null || { echo "$cmd が見つかりません。Hugin を入れてください" >&2; exit 1; }
done
if command -v multiblend >/dev/null; then BLEND=multiblend
elif command -v enblend >/dev/null; then BLEND=enblend
else echo "multiblend か enblend が必要です" >&2; exit 1; fi

[[ -d "$SOURCE_DIR" ]] || { echo "フォルダがありません: $SOURCE_DIR" >&2; exit 1; }
SOURCE_DIR="$(cd "$SOURCE_DIR" && pwd)"
mkdir -p "$WORK_DIR"
WORK_DIR="$(cd "$WORK_DIR" && pwd)"
IMAGES=()
while IFS= read -r line; do IMAGES+=("$line"); done < <(python3 "$HERE/grid.py" list "$SOURCE_DIR")
(( ${#IMAGES[@]} >= 2 )) || { echo "画像が 2 枚未満です: $SOURCE_DIR" >&2; exit 1; }
echo "=== ${#IMAGES[@]} 枚を合成 ($BLEND) ==="

cd "$WORK_DIR"
run() {  # 段階名 コマンド…  (出力は <段階名>.log、画面には最後の 1 行)
  local name="$1"; shift
  echo "--- $name"
  if ! "$@" > "$name.log" 2>&1; then
    tail -20 "$name.log" >&2; echo "失敗: $name" >&2; exit 1
  fi
  tail -1 "$name.log"
}

# 1. 画像を並べた設定ファイルを作り、格子の位置から角度の初期値を入れる
run pto_gen pto_gen -f "$HFOV" -o pano.pto "${IMAGES[@]}"
run grid python3 "$HERE/grid.py" angles pano.pto --pan-step "$PAN_STEP" --tilt-step "$TILT_STEP"

# 2. 初期値で重なっている組だけから対応点を探し、外れた点を除く
run cpfind cpfind --prealigned -o pano_cp.pto pano.pto
run cpclean cpclean -o pano_clean.pto pano_cp.pto

# 3. 最初の画像を基準に、各画像の向き (yaw, pitch, roll) を最適化する
run pto_var pto_var --opt 'y,p,r,!y0,!p0,!r0' -o pano_var.pto pano_clean.pto
run autooptimiser autooptimiser -n -o pano_opt.pto pano_var.pto

# 4. 円筒図法で、画像のある範囲に合わせてキャンバスを決める
run pano_modify pano_modify --projection=1 --fov=AUTO --canvas=AUTO --crop=AUTO -o pano_final.pto pano_opt.pto

# 5. 1 枚ずつ投影し直し、継ぎ目をなじませて 1 枚にする
rm -f remap*.tif
run nona nona -m TIFF_m -o remap pano_final.pto
if [[ "$BLEND" == multiblend ]]; then
  run blend multiblend -o panorama.tif remap*.tif
else
  run blend enblend -o panorama.tif remap*.tif
fi
rm -f remap*.tif
echo "=== $WORK_DIR/panorama.tif ==="
