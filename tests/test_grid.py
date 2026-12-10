import pytest

from grid import apply_angles, initial_angles, list_images, parse_name


def test_parse_name():
    assert parse_name("r2_c13.jpg") == (2, 13)
    assert parse_name("r1_c1.JPEG") == (1, 1)


def test_rejects_unknown_name(tmp_path):
    (tmp_path / "r1_c1.jpg").touch()
    (tmp_path / "IMG_0001.jpg").touch()
    (tmp_path / ".DS_Store").touch()
    with pytest.raises(ValueError, match="IMG_0001.jpg"):
        list_images(tmp_path)


def test_initial_angles_centered():
    assert initial_angles(1, 1, rows=3, cols=5, pan_step=2.0, tilt_step=1.5) == (-4.0, 1.5)
    assert initial_angles(2, 3, rows=3, cols=5, pan_step=2.0, tilt_step=1.5) == (0.0, 0.0)


def test_missing_cell_keeps_others(tmp_path):
    for r, c in [(1, 1), (1, 2), (2, 1)]:  # r2_c2 is missing
        (tmp_path / f"r{r}_c{c}.jpg").touch()
    found = list_images(tmp_path)
    assert [(r, c) for r, c, _ in found] == [(1, 1), (1, 2), (2, 1)]
    assert initial_angles(2, 1, rows=2, cols=2, pan_step=2.0, tilt_step=2.0) == (-1.0, -1.0)


def test_apply_angles():
    pto = ('p f2 w100 h50 v90\n'
           'i w10 h10 f0 v5 r1.5 p0 y0 n"a.jpg"\n'
           'i w10 h10 f0 v5 r0 p0 y0 n"b.jpg"\n')
    line = apply_angles(pto, [(-1.0, 0.5), (1.0, 0.5)]).splitlines()[1]
    assert " y-1.0 " in line and " p0.5 " in line and " r0 " in line
    with pytest.raises(ValueError):
        apply_angles(pto, [(0.0, 0.0)])
