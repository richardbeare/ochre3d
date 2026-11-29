"""The base image drawn as an opaque windowed greyscale colour volume."""

import numpy as np
import SimpleITK as sitk

from conftest import rgb, voxels
from ochre3d.cli import main


def test_default_window_spans_base_image_min_to_max(image_file, tmp_path):
    base = image_file("base.nii.gz", voxels([0, 25, 50, 100, 0, 0, 0, 0]))
    out = tmp_path / "out.nii.gz"

    assert main([base, "-o", str(out)]) == 0

    colours = rgb(out)
    assert colours[0, 0, 0].tolist() == [0, 0, 0]
    assert colours[0, 0, 1].tolist() == [64, 64, 64]  # 0.25 * 255 = 63.75
    assert colours[0, 1, 0].tolist() == [128, 128, 128]  # 0.5 * 255 = 127.5
    assert colours[0, 1, 1].tolist() == [255, 255, 255]


def test_base_image_with_min_equal_to_max_is_drawn_black(image_file, tmp_path):
    base = image_file("base.nii.gz", np.full((2, 2, 2), 7.0, dtype=np.float32))
    out = tmp_path / "out.nii.gz"

    assert main([base, "-o", str(out)]) == 0

    assert (rgb(out) == 0).all()


def test_colour_volume_is_8_bit_rgb_on_the_base_image_grid(image_file, tmp_path):
    direction = (0.0, 1.0, 0.0, -1.0, 0.0, 0.0, 0.0, 0.0, 1.0)
    base = image_file(
        "base.nii.gz",
        np.arange(24, dtype=np.int16).reshape(2, 3, 4),
        spacing=(0.5, 1.5, 2.0),
        origin=(10.0, -20.0, 30.0),
        direction=direction,
    )
    out = tmp_path / "out.nii.gz"

    assert main([base, "-o", str(out)]) == 0

    colour = sitk.ReadImage(str(out))
    assert colour.GetPixelID() == sitk.sitkVectorUInt8
    assert colour.GetNumberOfComponentsPerPixel() == 3
    assert colour.GetSize() == (4, 3, 2)
    assert colour.GetSpacing() == (0.5, 1.5, 2.0)
    assert colour.GetOrigin() == (10.0, -20.0, 30.0)
    assert np.allclose(colour.GetDirection(), direction)


def test_window_clamps_below_to_black_and_above_to_white(image_file, tmp_path):
    base = image_file("base.nii.gz", voxels([-50, 100, 150, 200, 300, 1000, 0, 0]))
    out = tmp_path / "out.nii.gz"

    assert main([base, "--window", "100", "300", "-o", str(out)]) == 0

    colours = rgb(out)
    assert colours[0, 0, 0].tolist() == [0, 0, 0]  # below LOW
    assert colours[0, 0, 1].tolist() == [0, 0, 0]  # at LOW
    assert colours[0, 1, 0].tolist() == [64, 64, 64]  # 0.25 * 255 = 63.75
    assert colours[0, 1, 1].tolist() == [128, 128, 128]  # 0.5 * 255 = 127.5
    assert colours[1, 0, 0].tolist() == [255, 255, 255]  # at HIGH
    assert colours[1, 0, 1].tolist() == [255, 255, 255]  # above HIGH


def test_window_accepts_fractional_and_negative_bounds(image_file, tmp_path):
    base = image_file("base.nii.gz", voxels([-1.0, -0.5, 0.0, 0.5, 1, 1, 1, 1]))
    out = tmp_path / "out.nii.gz"

    assert main([base, "--window", "-1", "0.0", "-o", str(out)]) == 0

    colours = rgb(out)
    assert colours[0, 0, 0].tolist() == [0, 0, 0]
    assert colours[0, 0, 1].tolist() == [128, 128, 128]
    assert colours[0, 1, 0].tolist() == [255, 255, 255]


def test_reads_any_simpleitk_format_and_writes_format_from_output_extension(image_file, tmp_path):
    base = image_file("base.nrrd", voxels([0, 10, 0, 0, 0, 0, 0, 0], dtype=np.uint8))
    out = tmp_path / "out.mha"

    assert main([base, "-o", str(out)]) == 0

    colour = sitk.ReadImage(str(out), imageIO="MetaImageIO")
    assert colour.GetPixelID() == sitk.sitkVectorUInt8
    assert sitk.GetArrayFromImage(colour)[0, 0, 1].tolist() == [255, 255, 255]


def test_options_may_come_before_the_base_image(image_file, tmp_path):
    base = image_file("base.nii.gz", voxels([0, 50, 100, 100, 0, 0, 0, 0]))
    out = tmp_path / "out.nii.gz"

    assert main(["-o", str(out), "--window", "0", "200", base]) == 0

    assert rgb(out)[0, 1, 0].tolist() == [128, 128, 128]


def test_nan_voxels_are_black_and_do_not_affect_the_default_window(image_file, tmp_path):
    # MetaImage keeps NaN; the NIfTI writer replaces it with 0.
    base = image_file("base.mha", voxels([np.nan, 0, 50, 100, 0, 0, 0, 0]))
    out = tmp_path / "out.nii.gz"

    assert main([base, "-o", str(out)]) == 0

    colours = rgb(out)
    assert colours[0, 0, 0].tolist() == [0, 0, 0]
    assert colours[0, 1, 0].tolist() == [128, 128, 128]
    assert colours[0, 1, 1].tolist() == [255, 255, 255]
