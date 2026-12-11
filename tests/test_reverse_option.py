"""--reverse: an intensity overlay's colour map run from position 1 to 0, so the most
negative value of a negative map takes the colour map's top colour."""

import pytest

from conftest import rgb, voxels
from ochre3d.cli import main
from test_overlay_errors import assert_fails

BASE = [0, 100, 200, 200, 200, 200, 200, 200]


def run(image_file, tmp_path, values, *options):
    base = image_file("base.nii.gz", voxels(BASE))
    zstat = image_file("zstat.nii.gz", voxels(values))
    out = tmp_path / "out.nii.gz"
    assert main([base, "--intensity", zstat, *options, "-o", str(out)]) == 0
    return rgb(out).reshape(-1, 3).tolist()


def test_reverse_gives_the_most_negative_value_the_top_colour(image_file, tmp_path):
    colours = run(image_file, tmp_path, [-7.5, 0, -3.0, 0, 0, 0, 0, 0], "--reverse")
    assert colours[0] == [255, 255, 255]  # most negative: hot at 1
    assert colours[1] == [128, 128, 128]  # zero: base shows through
    assert colours[2] == [11, 0, 0]  # least negative: hot at 0


def test_reverse_matches_matplotlibs_reversed_map(image_file, tmp_path):
    values = [1, 2, 3, 4, 5, 6, 7, 8]
    assert run(image_file, tmp_path, values, "--cmap", "viridis", "--reverse") == run(
        image_file, tmp_path, values, "--cmap", "viridis_r"
    )


def test_reverse_applies_to_a_colour_stop_file(image_file, tmp_path):
    stops = tmp_path / "stops.txt"
    stops.write_text("0 0 0 1\n1 1 0 0\n")
    colours = run(image_file, tmp_path, [2, 4, 0, 0, 0, 0, 0, 0], "--cmap", str(stops), "--reverse")
    assert colours[0] == [255, 0, 0]  # lowest value: the file's last stop
    assert colours[1] == [0, 0, 255]  # highest value: the file's first stop


@pytest.fixture
def base(image_file):
    return image_file("base.nii.gz", voxels(BASE))


@pytest.fixture
def out(tmp_path):
    return tmp_path / "out.nii.gz"


def test_reverse_on_a_label_overlay_is_an_error(image_file, base, out, capsys):
    seg = image_file("seg.nii.gz", voxels([1, 0, 0, 0, 0, 0, 0, 0]))
    argv = [base, "--label", seg, "--reverse", "-o", str(out)]
    assert_fails(capsys, argv, out, "--reverse", "intensity overlay")


def test_reverse_twice_is_an_error(image_file, base, out, capsys):
    zstat = image_file("zstat.nii.gz", voxels([1, 0, 0, 0, 0, 0, 0, 0]))
    argv = [base, "--intensity", zstat, "--reverse", "--reverse", "-o", str(out)]
    assert_fails(capsys, argv, out, "--reverse", "more than once")


def test_reverse_before_any_overlay_is_an_error(image_file, base, out, capsys):
    zstat = image_file("zstat.nii.gz", voxels([1, 0, 0, 0, 0, 0, 0, 0]))
    argv = [base, "--reverse", "--intensity", zstat, "-o", str(out)]
    assert_fails(capsys, argv, out, "--reverse")


def test_help_describes_reverse(capsys):
    assert main(["--help"]) == 0
    text = capsys.readouterr().out
    assert "[--reverse]" in text
    assert "--reverse " in text
