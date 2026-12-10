#!/usr/bin/env bash
# ピラミッドタイル生成: パノラマ画像を Zoomify 形式の AVIF タイルに分割する。
#
#   tile.sh WORK_DIR
#
#   入力  WORK_DIR/panorama.tif
#   出力  WORK_DIR/tiles/ImageProperties.xml と TileGroup*/z-x-y.avif (256px)
#         WORK_DIR/preview.jpg (幅 2048 の縮小画像)
#
# libvips で PNG のタイルを作り、avifenc で AVIF に変換する
# (libvips の AVIF 出力は、ビルドによっては使えないため)。
set -euo pipefail

WORK_DIR="${1:?WORK_DIR}"
TIF="$WORK_DIR/panorama.tif"
[[ -f "$TIF" ]] || { echo "$TIF がありません" >&2; exit 1; }
for cmd in vips avifenc; do
  command -v "$cmd" >/dev/null || { echo "$cmd が見つかりません" >&2; exit 1; }
done
JOBS="${JOBS:-$(getconf _NPROCESSORS_ONLN 2>/dev/null || echo 4)}"

cd "$WORK_DIR"
rm -rf tiles tiles_png _flat.v

# 透明な部分 (画像の外) を黒にする
vips flatten panorama.tif _flat.v --background "0 0 0"
vips thumbnail _flat.v "preview.jpg[Q=90,strip]" 2048

vips dzsave _flat.v tiles_png --layout zoomify --tile-size 256 --overlap 0 --suffix ".png"
rm -f _flat.v

mkdir -p tiles
cp tiles_png/ImageProperties.xml tiles/
( cd tiles_png && find . -name '*.png' ) | sed 's|^\./||' | xargs -P "$JOBS" -I{} sh -c '
  out="tiles/${1%.png}.avif"
  mkdir -p "$(dirname "$out")"
  avifenc -q 60 -s 8 --jobs 1 "tiles_png/$1" "$out" >/dev/null
' _ {}
rm -rf tiles_png

echo "tiles: $(find tiles -name '*.avif' | wc -l | tr -d ' ')  $(sed -n 's/.*\(WIDTH="[0-9]*" HEIGHT="[0-9]*"\).*/\1/p' tiles/ImageProperties.xml)"
