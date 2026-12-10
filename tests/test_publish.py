import json
import shutil
from pathlib import Path

import pytest

from publish import add, index

T = "2026-01-02T03:00:00Z"


def make_work(path, width):
    (path / "tiles" / "TileGroup0").mkdir(parents=True)
    (path / "tiles" / "ImageProperties.xml").write_text(
        f'<IMAGE_PROPERTIES WIDTH="{width}" HEIGHT="1000" NUMTILES="23" NUMIMAGES="1" VERSION="1.8" TILESIZE="256" />')
    (path / "tiles" / "TileGroup0" / "0-0-0.avif").write_bytes(b"x")
    (path / "preview.jpg").write_bytes(b"x")
    return path


@pytest.fixture
def site(tmp_path):
    return tmp_path / "site"


@pytest.fixture
def work(tmp_path):
    return make_work(tmp_path / "w1", 3000)


@pytest.fixture
def work2(tmp_path):
    return make_work(tmp_path / "w2", 4000)


def runs(site):
    return json.loads((site / "runs.json").read_text())


def test_add_and_index(site, work, work2):
    add(site, work, "a", "2026-01-02T03:00:00Z")
    add(site, work2, "b", "2026-01-03T03:00:00Z")
    assert [r["id"] for r in runs(site)] == ["b", "a"]
    assert runs(site)[1] == {"id": "a", "taken_at": "2026-01-02T03:00:00Z", "width_px": 3000, "height_px": 1000,
                             "levels": 5, "tile_prefix": "panoramas/a/tiles", "preview": "panoramas/a/preview.jpg"}
    assert (site / "panoramas" / "a" / "tiles" / "TileGroup0" / "0-0-0.avif").exists()
    (site / "runs.json").unlink()
    assert [r["id"] for r in index(site)] == ["b", "a"]


def test_duplicate_id_refused(site, work):
    add(site, work, "a", T)
    before = (site / "runs.json").read_text()
    with pytest.raises(FileExistsError):
        add(site, work, "a", T)
    assert (site / "runs.json").read_text() == before


def test_replace(site, work, work2):
    add(site, work, "a", T)
    add(site, work2, "a", T, replace=True)
    assert [(r["id"], r["width_px"]) for r in runs(site)] == [("a", 4000)]


def test_failed_copy_leaves_index(site, work, work2, monkeypatch):
    add(site, work, "a", T)
    before = (site / "runs.json").read_text()

    def boom(*a, **k):
        raise RuntimeError("copy failed")
    monkeypatch.setattr(shutil, "copytree", boom)
    with pytest.raises(RuntimeError):
        add(site, work2, "b", T)
    assert (site / "runs.json").read_text() == before
    assert [p.name for p in (site / "panoramas").iterdir()] == ["a"]


def test_bad_id_refused(site, work):
    with pytest.raises(ValueError):
        add(site, work, "../x", T)


def test_files_readable_by_web_server(site, work):
    import os
    import stat
    old = os.umask(0o022)
    try:
        add(site, work, "a", T)
    finally:
        os.umask(old)
    mode = lambda p: stat.S_IMODE(p.stat().st_mode)
    assert mode(site / "runs.json") == 0o644
    assert mode(site / "panoramas" / "a") == 0o755
    assert mode(site / "panoramas" / "a" / "run.json") == 0o644


def test_taken_at_validated_and_normalized(site, work, work2):
    with pytest.raises(ValueError):
        add(site, work, "a", "yesterday")
    run = add(site, work2, "b", "2026-01-02T12:00:00+09:00")
    assert run["taken_at"] == "2026-01-02T03:00:00Z"


def test_failed_replace_keeps_old(site, work, work2, monkeypatch):
    import os
    add(site, work, "a", T)
    before = (site / "runs.json").read_text()
    real = os.replace
    calls = []

    def flaky(src, dst):
        calls.append(dst)
        if Path(src).name.startswith(".a.") and Path(dst).name == "a" and "failed" not in calls:
            calls.append("failed")  # 新しい版を所定の場所に置くところで 1 回だけ失敗させる
            raise OSError("disk full")
        return real(src, dst)
    monkeypatch.setattr(os, "replace", flaky)
    with pytest.raises(OSError):
        add(site, work2, "a", T, replace=True)
    monkeypatch.setattr(os, "replace", real)
    assert json.loads((site / "panoramas" / "a" / "run.json").read_text())["width_px"] == 3000
    assert (site / "runs.json").read_text() == before
