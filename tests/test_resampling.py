"""Resampling: overlays on a different grid are carried onto the base image's grid."""

import numpy as np
import pytest
import SimpleITK as sitk

from conftest import assert_near, rgb
from ochre3d.cli import main

RED, GREEN, BLUE, BLACK = [255, 0, 0], [0, 255, 0], [0, 0, 255], [0, 0, 0]


@pytest.fixture
def base(image_file):
    """A black 4x4x4 base image at spacing 1, voxel centres at 0, 1, 2, 3 on each axis."""
    return image_file("base.nii.gz", np.zeros((4, 4, 4), np.float32))


@pytest.fixture
def out(tmp_path):
    return tmp_path / "out.nii.gz"


def test_coarser_label_overlay_is_resampled_by_nearest_neighbour(image_file, base, out):
    # A 2x2x2 overlay at spacing 2 with voxel centres at 0.5 and 2.5: base voxels 0 and 1
    # on an axis are nearest its voxel 0, base voxels 2 and 3 its voxel 1.
    labels = np.zeros((2, 2, 2), np.uint8)
    labels[0, 0, 0] = 1
    labels[0, 0, 1] = 2
    labels[1, 1, 1] = 3
    seg = image_file("seg.nii.gz", labels, spacing=(2.0, 2.0, 2.0), origin=(0.5, 0.5, 0.5))

    assert main([base, "--label", seg, "-o", str(out)]) == 0

    colours = rgb(out)
    assert colours.shape == (4, 4, 4, 3)
    assert sitk.ReadImage(str(out)).GetSpacing() == (1.0, 1.0, 1.0)
    assert colours[1, 1, 1].tolist() == RED  # (z, y, x) = (1, 1, 1): overlay voxel (0, 0, 0)
    assert colours[0, 0, 3].tolist() == GREEN  # x = 3: overlay voxel x = 1
    assert colours[2, 3, 2].tolist() == BLUE  # overlay voxel (1, 1, 1)
    assert colours[3, 0, 0].tolist() == BLACK  # overlay voxel (1, 0, 0) is label 0


def test_resampled_label_overlay_gets_a_note_naming_it(image_file, base, out, capsys):
    seg = image_file("seg.nii.gz", np.ones((2, 2, 2), np.uint8), spacing=(2.0, 2.0, 2.0))

    assert main([base, "--label", seg, "-o", str(out)]) == 0

    assert capsys.readouterr().err == (
        f"ochre3d: note: resampling label overlay {seg} onto the base image's grid\n"
    )


def test_label_overlay_on_the_base_grid_within_tolerance_gets_no_note(
    image_file, base, out, capsys
):
    seg = image_file("seg.nii.gz", np.ones((4, 4, 4), np.uint8), spacing=(1.0, 1.0, 1.0000001))

    assert main([base, "--label", seg, "-o", str(out)]) == 0

    assert capsys.readouterr().err == ""


def test_label_overlay_that_does_not_overlap_the_base_image_is_rejected(
    image_file, base, out, capsys
):
    # Its voxels cover x from 9.5 to 11.5; the base image's voxel centres stop at x = 3.
    seg = image_file("seg.nii.gz", np.ones((2, 2, 2), np.uint8), origin=(10.0, 0.0, 0.0))

    assert main([base, "--label", seg, "-o", str(out)]) != 0

    assert capsys.readouterr().err == (
        f"ochre3d: error: label overlay {seg} does not overlap the base image\n"
    )
    assert not out.exists()


def test_label_overlay_overlapping_only_at_its_edge_half_voxel_is_accepted(image_file, base, out):
    # Voxel centres from x = 3.4: its extent starts at 2.9, so it covers base voxel x = 3.
    seg = image_file("seg.nii.gz", np.ones((2, 2, 2), np.uint8), origin=(3.4, 0.0, 0.0))

    assert main([base, "--label", seg, "-o", str(out)]) == 0

    assert rgb(out)[0, 0, 3].tolist() == RED


def finer_overlay(dtype, value):
    """An 8x8x8 overlay at spacing 0.5: base voxel centres sample only its even indices, so
    value at (z, y, x) = (0, 0, 1) never reaches the colour volume."""
    array = np.zeros((8, 8, 8), dtype)
    array[0, 0, 0] = 1
    array[0, 0, 1] = value
    return array


def test_label_overlay_values_are_checked_before_resampling(image_file, base, out, capsys):
    seg = image_file("seg.nii.gz", finer_overlay(np.float32, 0.5), spacing=(0.5, 0.5, 0.5))

    assert main([base, "--label", seg, "-o", str(out)]) != 0

    assert "whole-number" in capsys.readouterr().err
    assert not out.exists()


def test_labels_missing_from_the_colour_map_are_found_before_resampling(
    image_file, tmp_path, base, out, capsys
):
    seg = image_file("seg.nii.gz", finer_overlay(np.uint8, 5), spacing=(0.5, 0.5, 0.5))
    label_file = tmp_path / "labels.txt"
    label_file.write_text('1 255 0 0 1 1 1 "One"\n')

    assert main([base, "--label", seg, "--cmap", str(label_file), "-o", str(out)]) == 0

    assert "drawn transparent: 5" in capsys.readouterr().err


def test_help_says_overlays_and_clip_masks_on_another_grid_are_resampled(capsys):
    assert main(["--help"]) == 0

    help_text = " ".join(capsys.readouterr().out.split())
    assert "on the base image's grid that limits" not in help_text
    assert "already registered" in help_text
    assert (
        "An overlay or clip mask on a different grid is resampled onto the base image's grid"
    ) in help_text
    assert (
        "label overlays and clip masks by nearest neighbour, intensity overlays linearly"
    ) in help_text
    assert "outside a clip mask's extent is outside its region" in help_text


def test_label_overlay_with_a_flipped_axis_is_resampled_by_physical_position(image_file, base, out):
    # x runs backwards from x = 3, so its voxel index x = 0 lies at base voxel x = 3.
    labels = np.zeros((4, 4, 4), np.uint8)
    labels[0, 0, 0] = 1
    flipped_x = (-1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0)
    seg = image_file("seg.nii.gz", labels, origin=(3.0, 0.0, 0.0), direction=flipped_x)

    assert main([base, "--label", seg, "-o", str(out)]) == 0

    colours = rgb(out)
    assert colours[0, 0, 3].tolist() == RED
    assert colours[0, 0, 0].tolist() == BLACK


def coarse_in_x(values_at_0_and_3, **grid):
    """An intensity overlay with voxel centres at x = 0 and x = 3 (spacing 3), and the base
    image's grid along y and z, so only x is interpolated."""
    array = np.zeros((4, 4, 2), np.float32)
    array[..., 0], array[..., 1] = values_at_0_and_3
    return array


@pytest.fixture
def blue_to_white(tmp_path):
    """A colour-stop file whose colour at position t is (t, t, 1)."""
    path = tmp_path / "stops.txt"
    path.write_text("0 0 0 1\n1 1 1 1\n")
    return str(path)


def test_coarser_intensity_overlay_is_resampled_linearly(image_file, base, out, blue_to_white):
    # Values 1 at x = 0 and 4 at x = 3 give 1, 2, 3, 4 at base voxels x = 0..3: positions
    # 0, 1/3, 2/3 and 1 in the colour map.
    zstat = image_file("zstat.nii.gz", coarse_in_x((1, 4)), spacing=(3.0, 1.0, 1.0))

    assert main([base, "--intensity", zstat, "--cmap", blue_to_white, "-o", str(out)]) == 0

    row = rgb(out)[2, 1]
    assert_near(row[0].tolist(), [0, 0, 255])
    assert_near(row[1].tolist(), [85, 85, 255])
    assert_near(row[2].tolist(), [170, 170, 255])
    assert_near(row[3].tolist(), [255, 255, 255])


def test_resampled_intensity_overlay_gets_a_note_naming_it(image_file, base, out, capsys):
    zstat = image_file("zstat.nii.gz", coarse_in_x((1, 4)), spacing=(3.0, 1.0, 1.0))

    assert main([base, "--intensity", zstat, "-o", str(out)]) == 0

    assert capsys.readouterr().err == (
        f"ochre3d: note: resampling intensity overlay {zstat} onto the base image's grid\n"
    )


def test_intensity_overlay_that_does_not_overlap_the_base_image_is_rejected(
    image_file, base, out, capsys
):
    zstat = image_file("zstat.nii.gz", np.ones((2, 2, 2), np.float32), origin=(0.0, 0.0, -9.0))

    assert main([base, "--intensity", zstat, "-o", str(out)]) != 0

    assert capsys.readouterr().err == (
        f"ochre3d: error: intensity overlay {zstat} does not overlap the base image\n"
    )
    assert not out.exists()


def test_base_voxels_outside_an_intensity_overlays_extent_are_transparent(image_file, base, out):
    # A single overlay voxel at x = 0 covers base voxel x = 0 only.
    zstat = image_file("zstat.nii.gz", np.full((4, 4, 1), 2.0, np.float32))

    assert main([base, "--intensity", zstat, "-o", str(out)]) == 0

    row = rgb(out)[0, 0]
    assert row[0].tolist() == [255, 255, 255]  # hot at position 1
    assert row[1:].tolist() == [BLACK] * 3


def test_resampled_intensity_overlay_is_coloured_from_its_resampled_values(
    image_file, base, out, blue_to_white
):
    # ADR 0003: interpolating 3 at x = 3 with 0 at x = 0 gives 0, 1, 2, 3, so the edge
    # fringe (1) is shown and sets the bottom of the colour map's range.
    zstat = image_file("zstat.nii.gz", coarse_in_x((0, 3)), spacing=(3.0, 1.0, 1.0))

    assert main([base, "--intensity", zstat, "--cmap", blue_to_white, "-o", str(out)]) == 0

    row = rgb(out)[0, 0]
    assert row[0].tolist() == BLACK  # 0: transparent
    assert_near(row[1].tolist(), [0, 0, 255])  # 1: position 0
    assert_near(row[2].tolist(), [128, 128, 255])  # 2: position 1/2
    assert_near(row[3].tolist(), [255, 255, 255])  # 3: position 1


@pytest.fixture
def red_everywhere(image_file):
    """A label overlay of label 1 (red) on every base voxel, to show where clipping keeps it."""
    return image_file("seg.nii.gz", np.ones((4, 4, 4), np.uint8))


def test_coarser_clip_mask_is_resampled_by_nearest_neighbour(image_file, base, red_everywhere, out):
    # Spacing 2 with voxel centres at 0.5 and 2.5: its voxel (0, 0, 0) covers base voxels
    # 0 and 1 along each axis.
    mask = np.zeros((2, 2, 2), np.uint8)
    mask[0, 0, 0] = 1
    clip_mask = image_file(
        "clip_mask.nii.gz", mask, spacing=(2.0, 2.0, 2.0), origin=(0.5, 0.5, 0.5)
    )

    assert main([base, "--label", red_everywhere, "--clip", clip_mask, "-o", str(out)]) == 0

    colours = rgb(out)
    assert colours[1, 0, 1].tolist() == RED
    assert colours[0, 1, 0].tolist() == RED
    assert colours[0, 0, 2].tolist() == BLACK
    assert colours[2, 1, 1].tolist() == BLACK


def test_resampled_clip_mask_gets_a_note_naming_it(image_file, base, red_everywhere, out, capsys):
    clip_mask = image_file("clip_mask.nii.gz", np.ones((2, 2, 2), np.uint8), spacing=(2, 2, 2))

    assert main([base, "--label", red_everywhere, "--clip", clip_mask, "-o", str(out)]) == 0

    assert capsys.readouterr().err == (
        f"ochre3d: note: resampling clip mask {clip_mask} onto the base image's grid\n"
    )


def test_clip_mask_that_does_not_overlap_the_base_image_is_rejected(
    image_file, base, red_everywhere, out, capsys
):
    clip_mask = image_file("clip_mask.nii.gz", np.ones((2, 2, 2), np.uint8), origin=(0, 9, 0))

    assert main([base, "--label", red_everywhere, "--clip", clip_mask, "-o", str(out)]) != 0

    assert capsys.readouterr().err == (
        f"ochre3d: error: clip mask {clip_mask} does not overlap the base image\n"
    )
    assert not out.exists()


def test_clip_mask_values_are_checked_before_resampling(
    image_file, base, red_everywhere, out, capsys
):
    clip_mask = image_file(
        "clip_mask.nii.gz", finer_overlay(np.float32, 0.5), spacing=(0.5, 0.5, 0.5)
    )

    assert main([base, "--label", red_everywhere, "--clip", clip_mask, "-o", str(out)]) != 0

    assert "whole-number" in capsys.readouterr().err
    assert not out.exists()


@pytest.mark.parametrize(
    "mode, shown_at_x",
    [("inside", [True, False, False, False]), ("outside", [False, True, True, True])],
)
def test_base_voxels_outside_a_clip_masks_extent_are_outside_its_region(
    image_file, base, red_everywhere, out, mode, shown_at_x
):
    # All zeros, covering base voxel x = 0 only: with --clip-labels 0 its region is x = 0,
    # and x = 1..3, beyond its extent, are outside the region although resampling fills
    # them with 0.
    clip_mask = image_file("clip_mask.nii.gz", np.zeros((4, 4, 1), np.uint8))
    argv = [base, "--label", red_everywhere, "--clip", clip_mask, "--clip-labels", "0"]

    assert main([*argv, "--clip-mode", mode, "-o", str(out)]) == 0

    assert rgb(out)[2, 2].tolist() == [RED if shown else BLACK for shown in shown_at_x]


def test_labels_lost_in_resampling_are_named_in_a_warning(image_file, base, out, capsys):
    # finer_overlay keeps label 1 where the base samples it; 12 at x = 1 and 7 at y = 1
    # are never sampled.
    labels = finer_overlay(np.uint8, 12)
    labels[0, 1, 0] = 7
    seg = image_file("seg.nii.gz", labels, spacing=(0.5, 0.5, 0.5))

    assert main([base, "--label", seg, "-o", str(out)]) == 0

    assert capsys.readouterr().err.splitlines() == [
        f"ochre3d: note: resampling label overlay {seg} onto the base image's grid",
        f"ochre3d: warning: label overlay {seg} loses labels in resampling onto the base "
        "image's grid: 7, 12",
    ]


def test_chosen_clip_labels_lost_in_resampling_are_named_in_a_warning(
    image_file, base, red_everywhere, out, capsys
):
    # Label 1 is sampled; 5 (at x = 1) and 6 (at y = 1) are not. 6 isn't chosen, and 9 is
    # chosen but was never in the clip mask, so only 5 is lost.
    mask = finer_overlay(np.uint8, 5)
    mask[0, 1, 0] = 6
    clip_mask = image_file("clip_mask.nii.gz", mask, spacing=(0.5, 0.5, 0.5))
    argv = [base, "--label", red_everywhere, "--clip", clip_mask, "--clip-labels", "1", "5"]

    assert main([*argv, "9", "-o", str(out)]) == 0

    assert capsys.readouterr().err.splitlines() == [
        f"ochre3d: note: resampling clip mask {clip_mask} onto the base image's grid",
        f"ochre3d: warning: clip mask {clip_mask} loses labels in resampling onto the base "
        "image's grid: 5",
    ]


def test_clip_mask_whose_non_zero_region_is_lost_in_resampling_gets_a_warning(
    image_file, base, red_everywhere, out, capsys
):
    mask = np.zeros((8, 8, 8), np.uint8)
    mask[0, 0, 1] = 1  # never sampled by the base image
    clip_mask = image_file("clip_mask.nii.gz", mask, spacing=(0.5, 0.5, 0.5))

    assert main([base, "--label", red_everywhere, "--clip", clip_mask, "-o", str(out)]) == 0

    assert capsys.readouterr().err.splitlines() == [
        f"ochre3d: note: resampling clip mask {clip_mask} onto the base image's grid",
        f"ochre3d: warning: clip mask {clip_mask} loses its non-zero region in resampling onto "
        "the base image's grid",
    ]
