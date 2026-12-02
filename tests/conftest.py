"""Helpers for building tiny input images and reading the colour volume back."""

import numpy as np
import pytest
import SimpleITK as sitk


@pytest.fixture
def image_file(tmp_path):
    """Write a numpy array (indexed z, y, x) as an image in tmp_path and return its path."""

    def write(name, array, spacing=(1.0, 1.0, 1.0), origin=(0.0, 0.0, 0.0), direction=None):
        image = sitk.GetImageFromArray(np.asarray(array))
        image.SetSpacing(spacing)
        image.SetOrigin(origin)
        if direction is not None:
            image.SetDirection(direction)
        path = tmp_path / name
        sitk.WriteImage(image, str(path))
        return str(path)

    return write


def voxels(values, shape=(2, 2, 2), dtype=np.float32):
    """A small volume whose voxels, in flat order, take the given values."""
    return np.array(values, dtype=dtype).reshape(shape)


def rgb(path):
    """The colour volume at path as a (z, y, x, 3) array."""
    return sitk.GetArrayFromImage(sitk.ReadImage(str(path)))


def assert_near(colour, expected, tolerance=1):
    """Assert an RGB colour is within tolerance of expected in every channel: colour maps
    are sampled into a 256-entry table, so mid-map colours can move by one 8-bit step."""
    assert all(abs(a - e) <= tolerance for a, e in zip(colour, expected, strict=True)), (
        f"{colour} is not within {tolerance} of {expected}"
    )
