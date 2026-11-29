"""Label overlays coloured from ITK-SNAP's default table, composited with Over."""

import numpy as np

from conftest import rgb, voxels
from ochre3d.cli import main

# Base voxels in flat order: 0, 100, 200, 0, ... drawn with the default window 0..200 as
# grey 0, 128, 255.
BASE = [0, 100, 200, 0, 0, 0, 0, 0]


def test_label_overlay_colours_labels_and_leaves_label_0_transparent(image_file, tmp_path):
    base = image_file("base.nii.gz", voxels(BASE))
    labels = image_file("seg.nii.gz", voxels([1, 0, 2, 3, 0, 0, 0, 0], dtype=np.uint8))
    out = tmp_path / "out.nii.gz"

    assert main([base, "--label", labels, "-o", str(out)]) == 0

    colours = rgb(out).reshape(-1, 3).tolist()
    assert colours[0] == [255, 0, 0]  # label 1: ITK-SNAP #FF0000
    assert colours[1] == [128, 128, 128]  # label 0: base shows through
    assert colours[2] == [0, 255, 0]  # label 2: #00FF00
    assert colours[3] == [0, 0, 255]  # label 3: #0000FF


def test_opacity_blends_label_colour_with_the_result_beneath(image_file, tmp_path):
    base = image_file("base.nii.gz", voxels(BASE))
    labels = image_file("seg.nii.gz", voxels([0, 1, 2, 0, 0, 0, 0, 0], dtype=np.uint8))
    out = tmp_path / "out.nii.gz"

    assert main([base, "--label", labels, "--opacity", "0.5", "-o", str(out)]) == 0

    colours = rgb(out).reshape(-1, 3).tolist()
    assert colours[1] == [191, 64, 64]  # red half over grey 0.5: (0.75, 0.25, 0.25)
    assert colours[2] == [128, 255, 128]  # green half over white: (0.5, 1, 0.5)


def test_opacity_0_leaves_the_base_unchanged(image_file, tmp_path):
    base = image_file("base.nii.gz", voxels(BASE))
    labels = image_file("seg.nii.gz", voxels([1, 1, 1, 1, 1, 1, 1, 1], dtype=np.uint8))
    out = tmp_path / "out.nii.gz"

    assert main([base, "--label", labels, "--opacity", "0", "-o", str(out)]) == 0

    assert rgb(out).reshape(-1, 3)[:3].tolist() == [[0, 0, 0], [128, 128, 128], [255, 255, 255]]


def test_later_overlays_sit_on_top_and_transparent_voxels_show_what_is_beneath(
    image_file, tmp_path
):
    base = image_file("base.nii.gz", voxels(BASE))
    lower = image_file("lower.nii.gz", voxels([1, 1, 0, 0, 0, 0, 0, 0], dtype=np.uint8))
    upper = image_file("upper.nii.gz", voxels([2, 0, 0, 0, 0, 0, 0, 0], dtype=np.uint8))
    out = tmp_path / "out.nii.gz"

    assert main([base, "--label", lower, "--label", upper, "-o", str(out)]) == 0

    colours = rgb(out).reshape(-1, 3).tolist()
    assert colours[0] == [0, 255, 0]  # upper's green over lower's red
    assert colours[1] == [255, 0, 0]  # upper transparent: lower's red
    assert colours[2] == [255, 255, 255]  # both transparent: white base


def test_each_overlay_has_its_own_opacity_in_the_stack(image_file, tmp_path):
    base = image_file("base.nii.gz", voxels(BASE))
    lower = image_file("lower.nii.gz", voxels([1, 0, 0, 0, 0, 0, 0, 0], dtype=np.uint8))
    upper = image_file("upper.nii.gz", voxels([2, 0, 0, 0, 0, 0, 0, 0], dtype=np.uint8))
    out = tmp_path / "out.nii.gz"

    argv = [base, "--label", lower, "--label", upper, "--opacity", "0.5", "-o", str(out)]
    assert main(argv) == 0

    # Opaque red, then green at 0.5 over it: (0.5, 0.5, 0).
    assert rgb(out)[0, 0, 0].tolist() == [128, 128, 0]


def test_default_label_colours_cycle_past_the_end_of_the_table(image_file, tmp_path):
    base = image_file("base.nii.gz", voxels(BASE))
    labels = image_file("seg.nii.gz", voxels([129, 130, 131, 132, 261, 0, 0, 0], dtype=np.uint16))
    out = tmp_path / "out.nii.gz"

    assert main([base, "--label", labels, "-o", str(out)]) == 0

    colours = rgb(out).reshape(-1, 3).tolist()
    assert colours[0] == [152, 251, 152]  # label 129: #98FB98
    assert colours[1] == [160, 82, 45]  # label 130, last entry: #A0522D
    assert colours[2] == [255, 0, 0]  # label 131 wraps to label 1's #FF0000
    assert colours[3] == [0, 255, 0]  # label 132: #00FF00
    assert colours[4] == [255, 0, 0]  # label 261 wraps twice


def test_binary_mask_shows_in_a_single_colour(image_file, tmp_path):
    base = image_file("base.nii.gz", voxels(BASE))
    mask = image_file("mask.nii.gz", voxels([1, 1, 0, 1, 0, 0, 0, 0], dtype=np.uint8))
    out = tmp_path / "out.nii.gz"

    assert main([base, "--label", mask, "-o", str(out)]) == 0

    colours = rgb(out).reshape(-1, 3).tolist()
    assert colours[0] == colours[1] == colours[3] == [255, 0, 0]
    assert colours[2] == [255, 255, 255]


def test_floating_point_label_image_of_whole_numbers_is_accepted(image_file, tmp_path):
    base = image_file("base.nii.gz", voxels(BASE))
    labels = image_file("seg.nii.gz", voxels([1, 0, 2, 0, 0, 0, 0, 0], dtype=np.float32))
    out = tmp_path / "out.nii.gz"

    assert main([base, "--label", labels, "-o", str(out)]) == 0

    colours = rgb(out).reshape(-1, 3).tolist()
    assert colours[0] == [255, 0, 0]
    assert colours[2] == [0, 255, 0]
