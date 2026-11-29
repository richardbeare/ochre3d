"""Label overlays coloured from a user's ITK-SNAP label description file."""

import numpy as np

from conftest import rgb, voxels
from ochre3d.cli import main

# Base voxels in flat order: 0, 100, 200, 0, ... drawn with the default window 0..200 as
# grey 0, 128, 255.
BASE = [0, 100, 200, 0, 0, 0, 0, 0]

HEADER = """\
################################################
# ITK-SnAP Label Description File
# File format:
# IDX   -R-  -G-  -B-  -A--  VIS MSH  LABEL
################################################
"""


def label_file(tmp_path, body, name="labels.txt"):
    path = tmp_path / name
    path.write_text(HEADER + body)
    return str(path)


def test_label_colours_come_from_the_label_description_file(image_file, tmp_path):
    base = image_file("base.nii.gz", voxels(BASE))
    labels = image_file("seg.nii.gz", voxels([1, 0, 2, 0, 0, 0, 0, 0], dtype=np.uint8))
    cmap = label_file(
        tmp_path,
        '    1    10   20   30        1  1  1    "Left hippocampus"\n'
        '    2   200  100   50        1  1  1    "Right hippocampus"\n',
    )
    out = tmp_path / "out.nii.gz"

    assert main([base, "--label", labels, "--cmap", cmap, "-o", str(out)]) == 0

    colours = rgb(out).reshape(-1, 3).tolist()
    assert colours[0] == [10, 20, 30]
    assert colours[1] == [128, 128, 128]  # label 0: base shows through
    assert colours[2] == [200, 100, 50]


def test_file_alpha_and_visibility_are_ignored_in_favour_of_opacity(image_file, tmp_path):
    base = image_file("base.nii.gz", voxels(BASE))
    labels = image_file("seg.nii.gz", voxels([0, 1, 0, 0, 0, 0, 0, 0], dtype=np.uint8))
    cmap = label_file(tmp_path, '    1   255    0    0     0.25  0  0    "Hidden in ITK-SNAP"\n')
    out = tmp_path / "out.nii.gz"

    argv = [base, "--label", labels, "--cmap", cmap, "--opacity", "0.5", "-o", str(out)]
    assert main(argv) == 0

    # Red at the overlay's 0.5 over grey 0.5: (0.75, 0.25, 0.25).
    assert rgb(out)[0, 0, 1].tolist() == [191, 64, 64]


def test_label_0_stays_transparent_even_if_the_file_colours_it(image_file, tmp_path):
    base = image_file("base.nii.gz", voxels(BASE))
    labels = image_file("seg.nii.gz", voxels([0, 0, 0, 0, 0, 0, 0, 0], dtype=np.uint8))
    cmap = label_file(tmp_path, '    0   255  255    0        1  1  1    "Clear Label"\n')
    out = tmp_path / "out.nii.gz"

    assert main([base, "--label", labels, "--cmap", cmap, "-o", str(out)]) == 0

    assert rgb(out).reshape(-1, 3)[:3].tolist() == [[0, 0, 0], [128, 128, 128], [255, 255, 255]]


def test_labels_missing_from_the_file_are_transparent_with_one_warning_naming_them(
    image_file, tmp_path, capsys
):
    base = image_file("base.nii.gz", voxels(BASE))
    labels = image_file("seg.nii.gz", voxels([1, 5, 3, 3, 5, 0, 0, 0], dtype=np.uint8))
    cmap = label_file(
        tmp_path,
        '    1   255    0    0        1  1  1    "Shown"\n'
        '    2     0  255    0        1  1  1    "Not in this image"\n',
    )
    out = tmp_path / "out.nii.gz"

    assert main([base, "--label", labels, "--cmap", cmap, "-o", str(out)]) == 0

    colours = rgb(out).reshape(-1, 3).tolist()
    assert colours[0] == [255, 0, 0]
    assert colours[1] == [128, 128, 128]  # label 5 missing: base shows through
    assert colours[2] == [255, 255, 255]  # label 3 missing: base shows through
    warnings = capsys.readouterr().err.strip().splitlines()
    assert len(warnings) == 1
    assert warnings[0].startswith("ochre3d: warning: ")
    assert labels in warnings[0]
    assert "3, 5" in warnings[0]


def test_no_warning_when_the_file_lists_every_label_present(image_file, tmp_path, capsys):
    base = image_file("base.nii.gz", voxels(BASE))
    labels = image_file("seg.nii.gz", voxels([1, 0, 0, 0, 0, 0, 0, 0], dtype=np.uint8))
    cmap = label_file(tmp_path, '    1   255    0    0        1  1  1    "Only label"\n')
    out = tmp_path / "out.nii.gz"

    assert main([base, "--label", labels, "--cmap", cmap, "-o", str(out)]) == 0

    assert capsys.readouterr().err == ""


def test_reads_files_as_itk_snap_saves_them(image_file, tmp_path):
    # Layout from ITK-SNAP's ColorLabelTable::SaveToFile: fixed-width columns, alpha with two
    # significant digits, Windows line endings tolerated.
    base = image_file("base.nii.gz", voxels(BASE))
    labels = image_file("seg.nii.gz", voxels([1, 2, 0, 0, 0, 0, 0, 0], dtype=np.uint8))
    cmap = tmp_path / "saved.txt"
    cmap.write_bytes(
        (
            HEADER
            + '    0     0    0    0        0  0  0    "Clear Label"\r\n'
            + '    1   102  205  170     0.5  1  1    "Label with spaces"\r\n'
            + '    2     0    0  128        1  1  0    "Label 2"\r\n'
        ).encode()
    )
    out = tmp_path / "out.nii.gz"

    assert main([base, "--label", labels, "--cmap", str(cmap), "-o", str(out)]) == 0

    colours = rgb(out).reshape(-1, 3).tolist()
    assert colours[0] == [102, 205, 170]
    assert colours[1] == [0, 0, 128]


def test_label_names_in_any_encoding_are_accepted(image_file, tmp_path):
    # ITK-SNAP writes names as raw bytes, e.g. Latin-1 on Windows; names aren't used.
    base = image_file("base.nii.gz", voxels(BASE))
    labels = image_file("seg.nii.gz", voxels([1, 0, 0, 0, 0, 0, 0, 0], dtype=np.uint8))
    cmap = tmp_path / "latin1.txt"
    cmap.write_bytes(
        (HEADER + '    1    10   20   30        1  1  1    "Thélamus"\n').encode("latin-1")
    )
    out = tmp_path / "out.nii.gz"

    assert main([base, "--label", labels, "--cmap", str(cmap), "-o", str(out)]) == 0

    assert rgb(out)[0, 0, 0].tolist() == [10, 20, 30]
