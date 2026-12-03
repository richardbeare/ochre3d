"""--cycle: a label file's colours used in line order as a cyclic label colour map."""

import numpy as np
import pytest

from conftest import rgb, voxels
from ochre3d.cli import main
from test_overlay_errors import assert_fails

# Base voxels in flat order: 0, 100, 200, 0, ... drawn with the default window 0..200 as
# grey 0, 128, 255.
BASE = [0, 100, 200, 0, 0, 0, 0, 0]

ITKSNAP_FILE = (
    "# ITK-SnAP Label Description File\n"
    '    0     0    0    0        0  0  0    "Clear Label"\n'
    '    5   255    0    0        1  1  1    "Red"\n'
    '    9     0  255    0        1  1  1    "Green"\n'
    '    2     0    0  255        1  1  1    "Blue"\n'
)

FREESURFER_FILE = (
    "#No. Label Name:   R   G   B   A\n"
    "0   Unknown        0   0   0   0\n"
    "5   Red          255   0   0   0\n"
    "9   Green          0 255   0   0\n"
    "2   Blue           0   0 255   0\n"
)


def run(image_file, tmp_path, labels, *options, expect=0):
    base = image_file("base.nii.gz", voxels(BASE))
    seg = image_file("seg.nii.gz", voxels(labels, dtype=np.uint16))
    out = tmp_path / "out.nii.gz"
    assert main([base, "--label", seg, *options, "-o", str(out)]) == expect
    return rgb(out).reshape(-1, 3).tolist()


@pytest.mark.parametrize("text", [ITKSNAP_FILE, FREESURFER_FILE], ids=["itk-snap", "freesurfer"])
def test_cycle_uses_the_file_colours_in_line_order(image_file, tmp_path, text):
    cmap = tmp_path / "labels.txt"
    cmap.write_text(text)
    colours = run(image_file, tmp_path, [1, 0, 2, 3, 4, 7, 0, 0], "--cmap", str(cmap), "--cycle")
    assert colours[0] == [255, 0, 0]  # label 1: first non-zero line (index 5)
    assert colours[1] == [128, 128, 128]  # label 0: base shows through
    assert colours[2] == [0, 255, 0]  # label 2: second line (index 9), not index 2's blue
    assert colours[3] == [0, 0, 255]  # label 3: third line
    assert colours[4] == [255, 0, 0]  # label 4 wraps to the first
    assert colours[5] == [255, 0, 0]  # label 7 wraps twice


def test_cycle_allows_repeated_indices_and_does_not_warn(image_file, tmp_path, capsys):
    cmap = tmp_path / "labels.txt"
    cmap.write_text("1   Red   255 0 0 0\n1   Green   0 255 0 0\n")
    colours = run(image_file, tmp_path, [1, 2, 3, 0, 0, 0, 0, 0], "--cmap", str(cmap), "--cycle")
    assert colours[:3] == [[255, 0, 0], [0, 255, 0], [255, 0, 0]]
    assert capsys.readouterr().err == ""


def test_cycle_takes_opacity(image_file, tmp_path):
    cmap = tmp_path / "labels.txt"
    cmap.write_text(FREESURFER_FILE)
    argv = ["--cmap", str(cmap), "--cycle", "--opacity", "0.5"]
    colours = run(image_file, tmp_path, [0, 1, 0, 0, 0, 0, 0, 0], *argv)
    assert colours[1] == [191, 64, 64]  # red at 0.5 over grey 0.5


@pytest.fixture
def base(image_file):
    return image_file("base.nii.gz", voxels(BASE))


@pytest.fixture
def seg(image_file):
    return image_file("seg.nii.gz", voxels([1, 0, 0, 0, 0, 0, 0, 0], dtype=np.uint8))


@pytest.fixture
def out(tmp_path):
    return tmp_path / "out.nii.gz"


def test_cycle_on_an_intensity_overlay_is_an_error(image_file, base, out, capsys):
    zstat = image_file("zstat.nii.gz", voxels([1.5, 0, 0, 0, 0, 0, 0, 0]))
    argv = [base, "--intensity", zstat, "--cycle", "-o", str(out)]
    assert_fails(capsys, argv, out, "--cycle", "label overlay")


def test_cycle_without_cmap_is_an_error(base, seg, out, capsys):
    assert_fails(
        capsys, [base, "--label", seg, "--cycle", "-o", str(out)], out, "--cycle", "--cmap"
    )


@pytest.mark.parametrize("name", ["tab10", "itksnap", "no/such/file.txt"])
def test_cycle_with_a_name_or_missing_file_is_an_error(base, seg, out, capsys, name):
    argv = [base, "--label", seg, "--cmap", name, "--cycle", "-o", str(out)]
    assert_fails(capsys, argv, out, "--cycle", repr(name), "existing label file")


def test_cycle_with_no_non_zero_index_line_is_an_error(tmp_path, base, seg, out, capsys):
    cmap = tmp_path / "labels.txt"
    cmap.write_text("0   Unknown   0 0 0 0\n")
    argv = [base, "--label", seg, "--cmap", str(cmap), "--cycle", "-o", str(out)]
    assert_fails(capsys, argv, out, str(cmap), "non-zero index")


def test_cycle_twice_is_an_error(tmp_path, base, seg, out, capsys):
    cmap = tmp_path / "labels.txt"
    cmap.write_text(FREESURFER_FILE)
    argv = [base, "--label", seg, "--cmap", str(cmap), "--cycle", "--cycle", "-o", str(out)]
    assert_fails(capsys, argv, out, "--cycle", "more than once")


def test_cycle_before_any_overlay_is_an_error(base, seg, out, capsys):
    argv = [base, "--cycle", "--label", seg, "-o", str(out)]
    assert_fails(capsys, argv, out, "--cycle")


def test_cycle_does_not_take_a_value(tmp_path, base, seg, out, capsys):
    # --cycle is a flag: what follows it is read as usual, so a stray word is a second base.
    cmap = tmp_path / "labels.txt"
    cmap.write_text(FREESURFER_FILE)
    argv = [base, "--label", seg, "--cmap", str(cmap), "--cycle", "yes", "-o", str(out)]
    assert_fails(capsys, argv, out, "yes")


def test_help_describes_cycle(capsys):
    assert main(["--help"]) == 0
    text = capsys.readouterr().out
    assert "[--cycle]" in text
    assert "--cycle " in text
