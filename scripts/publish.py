#!/usr/bin/env python3
"""登録: タイルを公開フォルダに置き、一覧ファイル runs.json を作り直す。

  publish.py add SITE WORK_DIR --id ID --taken-at 2026-01-02T03:00:00Z [--replace]
  publish.py index SITE

SITE の構成:
  SITE/panoramas/<ID>/tiles/      Zoomify タイル (tile.sh の出力)
  SITE/panoramas/<ID>/preview.jpg
  SITE/panoramas/<ID>/run.json    この 1 件の記録
  SITE/runs.json                  全件の run.json を撮影日時の新しい順に並べた配列

runs.json はいつでも run.json から作り直せる。書き込みは一時ファイルに書いてから
置き換えるので、途中で止まっても前の状態が残る。
"""
import argparse
import fcntl
import json
import math
import os
import re
import shutil
import sys
import tempfile
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")


def image_properties(tiles):
    text = (Path(tiles) / "ImageProperties.xml").read_text()
    get = lambda key: int(re.search(rf'{key}="(\d+)"', text).group(1))
    return get("WIDTH"), get("HEIGHT"), get("TILESIZE")


def zoomify_levels(width, height, tile):
    levels = 1
    while width > tile or height > tile:
        width, height = math.ceil(width / 2), math.ceil(height / 2)
        levels += 1
    return levels


def _umask():
    mask = os.umask(0)
    os.umask(mask)
    return mask


def utc_iso(text):
    """ISO 8601 の日時を UTC の YYYY-MM-DDTHH:MM:SSZ にそろえる (時差の書き方が違っても並べ替えられるように)。"""
    try:
        t = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError(f"撮影日時を ISO 8601 で指定してください: {text}") from None
    if t.tzinfo is None:
        raise ValueError(f"撮影日時に時差 (Z や +09:00) を付けてください: {text}")
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@contextmanager
def locked(site):
    site.mkdir(parents=True, exist_ok=True)
    with open(site / ".lock", "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield


def write_json(path, value):
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix="." + path.name)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(value, f, ensure_ascii=False, indent=1)
    os.chmod(tmp, 0o666 & ~_umask())  # mkstemp は 0600 で作るので、Web サーバーが読めるように戻す
    os.replace(tmp, path)


def _index(site):
    runs = []
    for f in (site / "panoramas").glob("*/run.json"):
        if not f.parent.name.startswith("."):
            runs.append(json.loads(f.read_text(encoding="utf-8")))
    runs.sort(key=lambda r: (r["taken_at"], r["id"]), reverse=True)
    write_json(site / "runs.json", runs)
    return runs


def index(site):
    site = Path(site)
    with locked(site):
        return _index(site)


def add(site, work, run_id, taken_at, replace=False):
    site, work = Path(site), Path(work)
    if not ID.match(run_id):
        raise ValueError(f"id に使えない文字があります: {run_id}")
    taken_at = utc_iso(taken_at)
    width, height, tile = image_properties(work / "tiles")
    run = {
        "id": run_id, "taken_at": taken_at, "width_px": width, "height_px": height,
        "levels": zoomify_levels(width, height, tile),
        "tile_prefix": f"panoramas/{run_id}/tiles", "preview": f"panoramas/{run_id}/preview.jpg",
    }
    with locked(site):
        panoramas = site / "panoramas"
        panoramas.mkdir(exist_ok=True)
        dest = panoramas / run_id
        if dest.exists() and not replace:
            raise FileExistsError(f"{run_id} は登録済みです (置き換えるときは --replace)")
        tmp = Path(tempfile.mkdtemp(dir=panoramas, prefix=f".{run_id}."))
        os.chmod(tmp, 0o777 & ~_umask())  # mkdtemp は 0700 で作るので戻す
        old = None
        try:
            shutil.copytree(work / "tiles", tmp / "tiles")
            shutil.copy2(work / "preview.jpg", tmp / "preview.jpg")
            write_json(tmp / "run.json", run)
            if dest.exists():
                old = panoramas / f".{run_id}.old"
                shutil.rmtree(old, ignore_errors=True)
                os.replace(dest, old)
            os.replace(tmp, dest)
        except BaseException:
            if old and old.exists() and not dest.exists():
                os.replace(old, dest)  # 前の版を戻す
            shutil.rmtree(tmp, ignore_errors=True)
            raise
        if old:
            shutil.rmtree(old)
        _index(site)
    return run


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("add")
    p.add_argument("site")
    p.add_argument("work")
    p.add_argument("--id", required=True)
    p.add_argument("--taken-at", required=True, help="撮影日時 (ISO 8601、例 2026-01-02T03:00:00Z)")
    p.add_argument("--replace", action="store_true")
    p = sub.add_parser("index")
    p.add_argument("site")
    args = ap.parse_args(argv)
    try:
        if args.cmd == "add":
            run = add(args.site, args.work, args.id, args.taken_at, args.replace)
            print(f"登録しました: {run['id']} ({run['width_px']}x{run['height_px']}, {run['levels']} 段階)")
        else:
            print(f"runs.json: {len(index(args.site))} 件")
    except (ValueError, FileExistsError, FileNotFoundError) as e:
        print(f"publish.py: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
