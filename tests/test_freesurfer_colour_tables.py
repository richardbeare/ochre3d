"""Label overlays coloured from a FreeSurfer colour table (FreeSurferColorLUT.txt layout), a
keyed label colour map like an ITK-SNAP label description file."""

import numpy as np

from conftest import rgb, voxels
from ochre3d.cli import main

# Base voxels in flat order: 0, 100, 200, 0, ... drawn with the default window 0..200 as
# grey 0, 128, 255.
BASE = [0, 100, 200, 0, 0, 0, 0, 0]

# The start of FreeSurferColorLUT.txt as FreeSurfer ships it.
HEADER = """\
#$Id: FreeSurferColorLUT.txt,v 1.105 2015/07/29 18:24:56 zkaufman Exp $

#No. Label Name:                            R   G   B   A

0   Unknown                                 0   0   0   0
"""


def lut(tmp_path, body, name="FreeSurferColorLUT.txt"):
    path = tmp_path / name
    path.write_text(HEADER + body)
    return str(path)


def run(image_file, tmp_path, labels, cmap, *options):
    base = image_file("base.nii.gz", voxels(BASE))
    seg = image_file("seg.nii.gz", voxels(labels, dtype=np.uint16))
    out = tmp_path / "out.nii.gz"
    assert main([base, "--label", seg, "--cmap", cmap, *options, "-o", str(out)]) == 0
    return rgb(out).reshape(-1, 3).tolist()


def test_label_colours_come_from_the_freesurfer_colour_table(image_file, tmp_path):
    cmap = lut(
        tmp_path,
        "17  Left-Hippocampus                        220 216 20  0\n"
        "1035    ctx-lh-insula                       255 192 32  0\n",
    )
    colours = run(image_file, tmp_path, [17, 0, 1035, 0, 0, 0, 0, 0], cmap)
    assert colours[0] == [220, 216, 20]
    assert colours[1] == [128, 128, 128]  # label 0: base shows through
    assert colours[2] == [255, 192, 32]


def test_unknown_label_0_is_not_drawn(image_file, tmp_path):
    cmap = lut(tmp_path, "2   Left-Cerebral-White-Matter              245 245 245 0\n")
    colours = run(image_file, tmp_path, [0, 0, 0, 0, 0, 0, 0, 0], cmap)
    assert colours[:3] == [[0, 0, 0], [128, 128, 128], [255, 255, 255]]


def test_the_a_column_is_ignored_in_favour_of_opacity(image_file, tmp_path):
    cmap = lut(tmp_path, "1   Red                                     255 0   0   255\n")
    colours = run(image_file, tmp_path, [0, 1, 0, 0, 0, 0, 0, 0], cmap, "--opacity", "0.5")
    assert colours[1] == [191, 64, 64]  # red at 0.5 over grey 0.5


def test_labels_missing_from_the_table_are_transparent_with_a_warning(image_file, tmp_path, capsys):
    cmap = lut(tmp_path, "1   Red                                     255 0   0   0\n")
    colours = run(image_file, tmp_path, [1, 7, 0, 0, 0, 0, 0, 0], cmap)
    assert colours[0] == [255, 0, 0]
    assert colours[1] == [128, 128, 128]
    warnings = capsys.readouterr().err.strip().splitlines()
    assert len(warnings) == 1
    assert "drawn transparent: 7" in warnings[0]


def test_windows_line_endings_and_trailing_spaces_are_accepted(image_file, tmp_path):
    cmap = tmp_path / "lut.txt"
    cmap.write_bytes(b"# comment\r\n1   Red   255 0 0 0   \r\n")
    colours = run(image_file, tmp_path, [1, 0, 0, 0, 0, 0, 0, 0], str(cmap))
    assert colours[0] == [255, 0, 0]
