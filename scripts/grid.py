#!/usr/bin/env python3
"""画像管理: 行×列に撮った静止画のファイル名と、格子からの角度の初期値。

ファイル名は r{行}_c{列}.jpg (行と列は 1 始まり)。行は上から下、列は左から右。

  grid.py list FOLDER
      画像のパスを (行, 列) の順に 1 行ずつ出す。
  grid.py angles PTO --pan-step S --tilt-step T
      PTO の各画像に、格子の位置から計算した yaw と pitch を書き込む。
"""
import argparse
import re
import sys
from pathlib import Path

NAME = re.compile(r"^r(\d+)_c(\d+)\.jpe?g$", re.IGNORECASE)
IMAGE_LINE = re.compile(r'^i\s.*\bn"([^"]+)"')


def parse_name(name):
    m = NAME.match(name)
    if not m or int(m.group(1)) < 1 or int(m.group(2)) < 1:
        raise ValueError(name)
    return int(m.group(1)), int(m.group(2))


def list_images(folder):
    found, bad = [], []
    for p in Path(folder).iterdir():
        if p.name.startswith(".") or not p.is_file():
            continue
        try:
            found.append((*parse_name(p.name), p))
        except ValueError:
            bad.append(p.name)
    if bad:
        raise ValueError("ファイル名が r{行}_c{列}.jpg ではありません: " + ", ".join(sorted(bad)))
    return sorted(found)


def initial_angles(row, col, rows, cols, pan_step, tilt_step):
    yaw = (col - (cols + 1) / 2) * pan_step
    pitch = ((rows + 1) / 2 - row) * tilt_step
    return float(yaw), float(pitch)


def _set(line, key, value):
    return re.sub(rf"(?<=\s){key}[^\s]*", f"{key}{value}", line, count=1)


def apply_angles(pto_text, angles):
    lines = pto_text.splitlines(keepends=True)
    idx = [i for i, ln in enumerate(lines) if ln.startswith("i ")]
    if len(idx) != len(angles):
        raise ValueError(f"画像は {len(idx)} 枚、角度は {len(angles)} 組です")
    for i, (yaw, pitch) in zip(idx, angles):
        line = _set(lines[i], "y", yaw)
        line = _set(line, "p", pitch)
        lines[i] = _set(line, "r", 0)
    return "".join(lines)


def _angles_for_pto(pto_text, pan_step, tilt_step):
    cells = [parse_name(Path(m.group(1)).name)
             for m in map(IMAGE_LINE.match, pto_text.splitlines()) if m]
    rows = max(r for r, _ in cells)
    cols = max(c for _, c in cells)
    return [initial_angles(r, c, rows, cols, pan_step, tilt_step) for r, c in cells]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("list")
    p.add_argument("folder")
    p = sub.add_parser("angles")
    p.add_argument("pto")
    p.add_argument("--pan-step", type=float, required=True, help="列の間隔 (度)")
    p.add_argument("--tilt-step", type=float, required=True, help="行の間隔 (度)")
    args = ap.parse_args(argv)
    try:
        if args.cmd == "list":
            for _, _, path in list_images(args.folder):
                print(path)
        else:
            pto = Path(args.pto)
            text = pto.read_text()
            pto.write_text(apply_angles(text, _angles_for_pto(text, args.pan_step, args.tilt_step)))
    except ValueError as e:
        print(f"grid.py: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
