# Panoramic image creation system

### 概要

カメラの向きを少しずつ変えながら行×列の格子状に撮影した静止画をつなぎ合わせ、1枚のパノラマ画像を作ります。そのパノラマ画像をピラミッドタイルに分割し、Webブラウザで拡大・縮小しながら閲覧できるようにするシステムです。

次の4つのシステムで構成されています。

- **画像管理システム**: パノラマ画像を作成するための元画像を、ファイル名で行と列の位置ごとに管理する(`scripts/grid.py`)
- **パノラマ画像生成システム**: 元画像をスティッチングし、1枚のパノラマ画像を作成する(`scripts/stitch.sh`)
- **ピラミッドタイル生成システム**: パノラマ画像を縮小段階ごとのタイルに分割し、一覧に登録する(`scripts/tile.sh`、`scripts/publish.py`)
- **Webアプリ**: ピラミッドタイル化された画像を閲覧する(`web/`)

------------

### 処理の流れ

```
撮影した静止画 (r{行}_c{列}.jpg)
   │  画像管理: 行と列の番号から、各画像の向きの初期値を決める
   ▼
stitch.sh ──▶ WORK/panorama.tif
   │  対応点の検出 → 向きの最適化 → 円筒図法への投影 → 継ぎ目の合成
   ▼
tile.sh ──▶ WORK/tiles/ (Zoomify 形式、AVIF)、WORK/preview.jpg
   ▼
publish.py ──▶ SITE/panoramas/<ID>/、SITE/runs.json
   ▼
web/ ──▶ ブラウザで閲覧 (撮影日時の切り替え、拡大・縮小、移動)
```

------------

### 動作環境

- macOS または Linux
- [Hugin](https://hugin.sourceforge.io/)
  - 使うコマンドは pto_gen、cpfind、cpclean、pto_var、autooptimiser、pano_modify、nona です。
  - macOS では Hugin.app を入れれば、そこに含まれるコマンドを使います。
- 継ぎ目の合成に [multiblend](https://horman.net/multiblend/) か enblend のどちらか
  - multiblend があればそれを使い、なければ enblend を使います。
- [libvips](https://www.libvips.org/) 8.10 以上
- avifenc([libavif](https://github.com/AOMediaCodec/libavif))
- Python 3.9 以上
  - 標準ライブラリのみを使います。テストには pytest が必要です。
- Node.js 20 以上(Webアプリ)

------------

### 入力画像の並べ方

1つのフォルダに、次の名前で静止画を置きます。

```
r{行}_c{列}.jpg      例: r1_c1.jpg、r1_c2.jpg、…、r3_c12.jpg
```

- 行と列は 1 から数えます。行は上から下、列は左から右です。
- 拡張子は `.jpg`、`.jpeg` のどちらでも構いません。大文字と小文字は区別しません。
- 撮れなかった位置があっても、残りの画像で合成します。
- 名前が規則に合わないファイルがあると、そのファイル名を表示して止まります。

撮影条件として、次の3つの値を使います。

| 変数 | 意味 |
|---|---|
| `HFOV` | 1枚の水平画角(度) |
| `PAN_STEP` | 隣り合う列の間の、水平方向の角度の差(度) |
| `TILT_STEP` | 隣り合う行の間の、垂直方向の角度の差(度) |

隣り合う画像どうしが、縦横とも2〜3割ほど重なるように撮影してください。

------------

### 実行手順

値は例です。撮影条件に合わせて変えてください。

```sh
# 1. パノラマ画像を作る
HFOV=10 PAN_STEP=7 TILT_STEP=4 scripts/stitch.sh images/ work/20260102

# 2. ピラミッドタイルを作る
scripts/tile.sh work/20260102

# 3. 一覧に登録する (同じ ID を作り直すときは --replace)
scripts/publish.py add site work/20260102 --id 20260102 --taken-at 2026-01-02T03:00:00Z

# 4. Webアプリで見る
cd web
npm install
mkdir -p public
ln -s ../../site public/site      # 開発時: site/ を /site として配信する
npm run dev                       # http://localhost:3000/
```

- 各段階の出力は `work/<ID>/<段階>.log` に残ります。
- Webアプリを静的なファイルとして書き出すときは、`npm run build` を実行します。`web/out/` ができます。
  - `out/` と `site/` を同じWebサーバーで配信してください。
  - `site/` の場所が `/site` でないときは、ビルドするときに `NEXT_PUBLIC_SITE_URL` で指定します。
  - `public/site` のリンクを残したままビルドすると、`out/site/` にタイルが丸ごと複製されます。配信用に分けたいときは、リンクを外してからビルドしてください。

------------

### 出力の形式

```
site/
  runs.json                     全件を撮影日時の新しい順に並べた一覧
  panoramas/<ID>/
    run.json                    この1件の記録
    preview.jpg                 幅 2048 の縮小画像
    tiles/ImageProperties.xml   Zoomify の画像情報
    tiles/TileGroup<n>/<z>-<x>-<y>.avif   256×256 のタイル
```

`runs.json` の1件は次の形です。

```json
{
 "id": "20260102",
 "taken_at": "2026-01-02T03:00:00Z",
 "width_px": 12000,
 "height_px": 3000,
 "levels": 7,
 "tile_prefix": "panoramas/20260102/tiles",
 "preview": "panoramas/20260102/preview.jpg"
}
```

- `taken_at` は UTC にそろえて記録します。`--taken-at` には時差の付いた ISO 8601(`Z` や `+09:00`)を指定してください。
- `runs.json` は、各 `run.json` からいつでも作り直せます(`scripts/publish.py index site`)。
- 登録は一時フォルダに書いてから置き換えるので、途中で止まっても前の状態が残ります。

------------

### テスト

```sh
python3 -m pytest
bash tests/test_tile.sh
bash tests/test_stitch.sh
```

`tests/test_stitch.sh` を動かすには、テスト画像が必要です。`PICS_TESTDATA` で指定したフォルダ(既定は `~/Documents/GitHub/pics-testdata`)に、次の2つを置いてください。

- `grid/`: `r{行}_c{列}.jpg` の画像
- `grid.env`: `HFOV`、`PAN_STEP`、`TILT_STEP` の値

テスト画像がないときは、このテストは飛ばされます。

------------

### 注意

- 対応点は、画像の中の模様を手がかりに探します。次のような画像では対応点が少なくなり、継ぎ目がずれたり、合成に失敗したりすることがあります。
  - 画角の狭い画像
  - 空や霧などで模様の少ない画像
- 撮影中に明るさが変わると、画像ごとの明るさの差が継ぎ目に残ることがあります。

## ライセンス

MIT License です。詳しくは [LICENSE](LICENSE) をご覧ください。

------------

© K2GO
