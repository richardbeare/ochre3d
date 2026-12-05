"""Resampling: overlays on a different grid are carried onto the base image's grid."""

import numpy as np
import pytest
import SimpleITK as sitk

from conftest import rgb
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


def test_help_says_label_overlays_on_another_grid_are_resampled(capsys):
    assert main(["--help"]) == 0

    help_text = " ".join(capsys.readouterr().out.split())
    assert "each must be a 3D image on the base image's grid" not in help_text
    resampled = "A label overlay on a different grid is resampled onto the base image's grid"
    assert resampled in help_text
    assert "nearest neighbour" in help_text
    assert "already registered" in help_text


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
