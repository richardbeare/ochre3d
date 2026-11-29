"""Intensity overlays coloured with matplotlib colour maps over their non-zero value range.

Reference colours, from matplotlib's published colour map data:
  hot:     t=0 -> (0.0416, 0, 0) = [11, 0, 0];   t=1 -> white [255, 255, 255]
  viridis: t=0 -> (0.267004, 0.004874, 0.329415) = [68, 1, 84]
           t=1 -> (0.993248, 0.906157, 0.143936) = [253, 231, 37]
  gray:    t -> (t, t, t), so t=0.5 -> [128, 128, 128]
"""

import numpy as np

from conftest import rgb, voxels
from ochre3d.cli import main

# Base voxels in flat order: 0, 100, 200, 200, ... drawn with the default window 0..200 as
# grey 0, 128, 255, 255.
BASE = [0, 100, 200, 200, 200, 200, 200, 200]


def test_zero_is_transparent_and_hot_runs_from_lowest_non_zero_to_highest(image_file, tmp_path):
    base = image_file("base.nii.gz", voxels(BASE))
    zstat = image_file("zstat.nii.gz", voxels([3.0, 0, 7.5, 0, 0, 0, 0, 0]))
    out = tmp_path / "out.nii.gz"

    assert main([base, "--intensity", zstat, "-o", str(out)]) == 0

    colours = rgb(out).reshape(-1, 3).tolist()
    assert colours[0] == [11, 0, 0]  # lowest non-zero value: hot at 0
    assert colours[1] == [128, 128, 128]  # zero: base shows through
    assert colours[2] == [255, 255, 255]  # highest value: hot at 1
    assert colours[3] == [255, 255, 255]  # zero over the white base


def test_cmap_names_any_matplotlib_colour_map(image_file, tmp_path):
    base = image_file("base.nii.gz", voxels(BASE))
    zstat = image_file("zstat.nii.gz", voxels([1.0, 2.0, 0, 0, 0, 0, 0, 0]))
    out = tmp_path / "out.nii.gz"

    assert main([base, "--intensity", zstat, "--cmap", "viridis", "-o", str(out)]) == 0

    colours = rgb(out).reshape(-1, 3).tolist()
    assert colours[0] == [68, 1, 84]
    assert colours[1] == [253, 231, 37]


def test_colour_position_is_linear_between_lowest_non_zero_and_highest(image_file, tmp_path):
    base = image_file("base.nii.gz", voxels(BASE))
    zstat = image_file("zstat.nii.gz", voxels([0, 0, 10, 20, 30, 0, 0, 0]))
    out = tmp_path / "out.nii.gz"

    assert main([base, "--intensity", zstat, "--cmap", "gray", "-o", str(out)]) == 0

    colours = rgb(out).reshape(-1, 3).tolist()
    assert colours[2] == [0, 0, 0]  # t = 0
    assert colours[3] == [128, 128, 128]  # t = 0.5
    assert colours[4] == [255, 255, 255]  # t = 1


def test_negative_values_take_part_in_the_range(image_file, tmp_path):
    base = image_file("base.nii.gz", voxels(BASE))
    zstat = image_file("zstat.nii.gz", voxels([0, 0, -4, 0, 4, 0, 0, 0]))
    out = tmp_path / "out.nii.gz"

    assert main([base, "--intensity", zstat, "--cmap", "gray", "-o", str(out)]) == 0

    colours = rgb(out).reshape(-1, 3).tolist()
    assert colours[2] == [0, 0, 0]  # -4 is the lowest non-zero value: t = 0
    assert colours[4] == [255, 255, 255]


def test_a_single_non_zero_value_is_coloured_at_the_top_of_the_map(image_file, tmp_path):
    base = image_file("base.nii.gz", voxels(BASE))
    zstat = image_file("zstat.nii.gz", voxels([5, 5, 0, 0, 0, 0, 0, 0]))
    out = tmp_path / "out.nii.gz"

    assert main([base, "--intensity", zstat, "--cmap", "viridis", "-o", str(out)]) == 0

    colours = rgb(out).reshape(-1, 3).tolist()
    assert colours[0] == colours[1] == [253, 231, 37]


def test_intensity_and_label_overlays_stack_in_order_with_opacity(image_file, tmp_path):
    base = image_file("base.nii.gz", voxels(BASE))
    seg = image_file("seg.nii.gz", voxels([1, 1, 0, 0, 0, 0, 0, 0], dtype=np.uint8))
    zstat = image_file("zstat.nii.gz", voxels([0, 9, 9, 0, 0, 0, 0, 0]))
    out = tmp_path / "out.nii.gz"

    argv = [base, "--label", seg, "--intensity", zstat, "--opacity", "0.5", "-o", str(out)]
    assert main(argv) == 0

    colours = rgb(out).reshape(-1, 3).tolist()
    assert colours[0] == [255, 0, 0]  # label red; intensity zero
    assert colours[1] == [255, 128, 128]  # hot white at 0.5 over red: (1, 0.5, 0.5)
    assert colours[2] == [255, 255, 255]  # hot white at 0.5 over the white base


def test_nan_voxels_are_transparent_and_ignored_by_the_range(image_file, tmp_path):
    base = image_file("base.nii.gz", voxels(BASE))
    # MetaImage keeps NaN; the NIfTI writer replaces it with 0.
    zstat = image_file("zstat.mha", voxels([0, np.nan, 2, 4, 0, 0, 0, 0]))
    out = tmp_path / "out.nii.gz"

    assert main([base, "--intensity", zstat, "--cmap", "gray", "-o", str(out)]) == 0

    colours = rgb(out).reshape(-1, 3).tolist()
    assert colours[1] == [128, 128, 128]  # NaN: base shows through
    assert colours[2] == [0, 0, 0]
    assert colours[3] == [255, 255, 255]


def test_integer_intensity_images_are_accepted(image_file, tmp_path):
    base = image_file("base.nii.gz", voxels(BASE))
    zstat = image_file("zstat.nii.gz", voxels([1, 2, 0, 0, 0, 0, 0, 0], dtype=np.int16))
    out = tmp_path / "out.nii.gz"

    assert main([base, "--intensity", zstat, "--cmap", "viridis", "-o", str(out)]) == 0

    assert rgb(out).reshape(-1, 3)[:2].tolist() == [[68, 1, 84], [253, 231, 37]]


def test_runs_with_no_display(image_file, tmp_path, monkeypatch, capsys):
    for variable in ("DISPLAY", "WAYLAND_DISPLAY", "MPLBACKEND"):
        monkeypatch.delenv(variable, raising=False)
    base = image_file("base.nii.gz", voxels(BASE))
    zstat = image_file("zstat.nii.gz", voxels([1, 2, 0, 0, 0, 0, 0, 0]))
    out = tmp_path / "out.nii.gz"

    assert main([base, "--intensity", zstat, "-o", str(out)]) == 0

    assert capsys.readouterr().err == ""
    assert rgb(out)[0, 0, 1].tolist() == [255, 255, 255]
