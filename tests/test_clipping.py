"""Clipping an overlay to the inside (Duff-Porter In) or outside (Out) of a clip mask."""

import numpy as np

from conftest import rgb, voxels
from ochre3d.cli import main

# Base voxels in flat order: 0, 100, 200, 200, ... drawn with the default window 0..200 as
# grey 0, 128, 255, 255, ...
BASE = [0, 100, 200, 200, 200, 200, 200, 200]
GREY = [[0, 0, 0], [128, 128, 128], [255, 255, 255], [255, 255, 255]]
RED = [255, 0, 0]


def first_four(path):
    return rgb(path).reshape(-1, 3)[:4].tolist()


def test_inside_keeps_the_overlay_only_in_the_clip_mask_and_never_draws_it(image_file, tmp_path):
    base = image_file("base.nii.gz", voxels(BASE))
    seg = image_file("seg.nii.gz", voxels([1, 1, 0, 1, 1, 1, 1, 1], dtype=np.uint8))
    clip_mask = image_file("clip_mask.nii.gz", voxels([1, 0, 1, 0, 0, 0, 0, 0], dtype=np.uint8))
    out = tmp_path / "out.nii.gz"

    assert main([base, "--label", seg, "--clip", clip_mask, "-o", str(out)]) == 0

    assert first_four(out) == [RED, GREY[1], GREY[2], GREY[3]]


def test_outside_keeps_the_overlay_only_outside_the_clip_mask(image_file, tmp_path):
    base = image_file("base.nii.gz", voxels(BASE))
    seg = image_file("seg.nii.gz", voxels([1, 1, 0, 1, 1, 1, 1, 1], dtype=np.uint8))
    clip_mask = image_file("clip_mask.nii.gz", voxels([1, 0, 1, 0, 0, 0, 0, 0], dtype=np.uint8))
    out = tmp_path / "out.nii.gz"

    argv = [base, "--label", seg, "--clip", clip_mask, "--clip-mode", "outside", "-o", str(out)]
    assert main(argv) == 0

    assert first_four(out) == [GREY[0], RED, GREY[2], RED]


def test_explicit_inside_matches_the_default(image_file, tmp_path):
    base = image_file("base.nii.gz", voxels(BASE))
    seg = image_file("seg.nii.gz", voxels([1, 1, 0, 1, 1, 1, 1, 1], dtype=np.uint8))
    clip_mask = image_file("clip_mask.nii.gz", voxels([1, 0, 1, 0, 0, 0, 0, 0], dtype=np.uint8))
    out = tmp_path / "out.nii.gz"

    argv = [base, "--label", seg, "--clip-mode", "inside", "--clip", clip_mask, "-o", str(out)]
    assert main(argv) == 0

    assert first_four(out) == [RED, GREY[1], GREY[2], GREY[3]]


def test_clip_labels_choose_the_region_from_label_values(image_file, tmp_path):
    base = image_file("base.nii.gz", voxels(BASE))
    seg = image_file("seg.nii.gz", voxels([1, 1, 1, 1, 1, 1, 1, 1], dtype=np.uint8))
    clip_mask = image_file("clip_mask.nii.gz", voxels([17, 5, 3, 17, 0, 0, 0, 0], dtype=np.uint8))
    out = tmp_path / "out.nii.gz"

    argv = [base, "--label", seg, "--clip", clip_mask, "--clip-labels", "17", "-o", str(out)]
    assert main(argv) == 0

    assert first_four(out) == [RED, GREY[1], GREY[2], RED]


def test_several_clip_labels_make_one_region(image_file, tmp_path):
    base = image_file("base.nii.gz", voxels(BASE))
    seg = image_file("seg.nii.gz", voxels([1, 1, 1, 1, 1, 1, 1, 1], dtype=np.uint8))
    clip_mask = image_file("clip_mask.nii.gz", voxels([17, 5, 3, 17, 0, 0, 0, 0], dtype=np.uint8))
    out = tmp_path / "out.nii.gz"

    argv = [base, "--label", seg, "--clip", clip_mask, "--clip-labels", "5", "17"]
    argv += ["--clip-mode", "outside", "-o", str(out)]
    assert main(argv) == 0

    assert first_four(out) == [GREY[0], GREY[1], RED, GREY[3]]


def test_clipping_multiplies_the_overlay_opacity(image_file, tmp_path):
    base = image_file("base.nii.gz", voxels(BASE))
    seg = image_file("seg.nii.gz", voxels([1, 1, 1, 1, 1, 1, 1, 1], dtype=np.uint8))
    clip_mask = image_file("clip_mask.nii.gz", voxels([0, 1, 0, 0, 0, 0, 0, 0], dtype=np.uint8))
    out = tmp_path / "out.nii.gz"

    argv = [base, "--label", seg, "--opacity", "0.5", "--clip", clip_mask, "-o", str(out)]
    assert main(argv) == 0

    # Red at 0.5 over grey 0.5 inside the clip mask: (0.75, 0.25, 0.25).
    assert first_four(out) == [GREY[0], [191, 64, 64], GREY[2], GREY[3]]


def test_one_file_can_be_a_displayed_overlay_and_another_overlays_clip_mask(image_file, tmp_path):
    base = image_file("base.nii.gz", voxels(BASE))
    seg = image_file("seg.nii.gz", voxels([1, 2, 2, 0, 0, 0, 0, 0], dtype=np.uint8))
    zstat = image_file("zstat.nii.gz", voxels([5, 5, 0, 5, 0, 0, 0, 0]))
    out = tmp_path / "out.nii.gz"

    argv = [base, "--label", seg, "--intensity", zstat, "--clip", seg, "--clip-labels", "2"]
    assert main([*argv, "-o", str(out)]) == 0

    colours = first_four(out)
    assert colours[0] == RED  # label 1; activation clipped away
    assert colours[1] == [255, 255, 255]  # inside label 2: hot at t = 1 on top
    assert colours[2] == [0, 255, 0]  # label 2 (green); no activation
    assert colours[3] == GREY[3]  # activation outside label 2 clipped away


def test_whole_number_float_and_negative_clip_masks_are_accepted(image_file, tmp_path):
    base = image_file("base.nii.gz", voxels(BASE))
    seg = image_file("seg.nii.gz", voxels([1, 1, 1, 1, 1, 1, 1, 1], dtype=np.uint8))
    clip_mask = image_file("clip_mask.nii.gz", voxels([-1, 2, 0, -1, 0, 0, 0, 0], dtype=np.float32))
    out = tmp_path / "out.nii.gz"

    argv = [base, "--label", seg, "--clip", clip_mask, "--clip-labels", "-1", "-o", str(out)]
    assert main(argv) == 0

    assert first_four(out) == [RED, GREY[1], GREY[2], RED]
