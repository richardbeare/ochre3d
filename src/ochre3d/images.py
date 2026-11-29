"""Reading, checking and writing images."""

from pathlib import Path

import numpy as np
import SimpleITK as sitk

from ochre3d.errors import OchreError

# Spacing, origin and direction within this (relative or absolute) tolerance count as equal.
GRID_TOLERANCE = 1e-5


def read_scalar_volume(path: str, role: str) -> sitk.Image:
    """Read a single-component 3D image, or fail naming the file and its role ("base image")."""
    if not Path(path).is_file():
        raise OchreError(f"{role} {path} does not exist")
    try:
        image = sitk.ReadImage(path)
    except RuntimeError:
        raise OchreError(f"cannot read {role} {path}: not an image SimpleITK can read") from None
    if image.GetDimension() != 3:
        raise OchreError(f"{role} {path} must be a 3D image, but it is {image.GetDimension()}D")
    if image.GetNumberOfComponentsPerPixel() != 1:
        raise OchreError(
            f"{role} {path} must have one component per voxel, "
            f"but it has {image.GetNumberOfComponentsPerPixel()}"
        )
    return image


def check_same_grid(image: sitk.Image, base: sitk.Image, path: str, role: str) -> None:
    """Fail naming the file and property unless image lies on the base image's grid."""
    if image.GetSize() != base.GetSize():
        raise OchreError(
            f"{role} {path} does not match the base image's size: "
            f"{image.GetSize()} versus {base.GetSize()}"
        )
    for name, get in (
        ("spacing", sitk.Image.GetSpacing),
        ("origin", sitk.Image.GetOrigin),
        ("direction", sitk.Image.GetDirection),
    ):
        if not np.allclose(get(image), get(base), rtol=GRID_TOLERANCE, atol=GRID_TOLERANCE):
            raise OchreError(
                f"{role} {path} does not match the base image's {name}: "
                f"{_for_message(get(image))} versus {_for_message(get(base))}"
            )


def whole_number_values(image: sitk.Image, path: str, role: str) -> np.ndarray:
    """The image's voxels as int64, failing naming the file unless every voxel is a whole
    number within the int64 range."""
    values = sitk.GetArrayViewFromImage(image)
    if not np.issubdtype(values.dtype, np.integer):
        if not np.all(np.isfinite(values) & (values == np.round(values))):
            raise OchreError(f"{role} {path} must hold whole-number values only")
    # The limits are powers of two, exactly representable as floats, so the comparisons are
    # exact for float images too.
    if values.size and (values.max() >= 2**63 or values.min() < -(2**63)):
        raise OchreError(f"{role} {path} has values too large to use (beyond 64-bit integers)")
    return values.astype(np.int64)


def label_values(image: sitk.Image, path: str, role: str) -> np.ndarray:
    """The image's voxels as int64 labels, failing naming the file unless every voxel is a
    whole number of 0 or more."""
    values = whole_number_values(image, path, role)
    if values.size and values.min() < 0:
        raise OchreError(f"{role} {path} has negative label values; labels must be 0 or more")
    return values


def write_colour_volume(rgb: np.ndarray, grid: sitk.Image, path: str) -> None:
    """Write an RGB array (z, y, x, 3) as a vector image on grid's spacing, origin and direction."""
    # Checked here because some SimpleITK writers print their own error for a missing directory.
    directory = Path(path).parent
    if not directory.is_dir():
        raise OchreError(f"cannot write colour volume {path}: directory {directory} does not exist")
    colour = sitk.GetImageFromArray(rgb, isVector=True)
    colour.CopyInformation(grid)
    try:
        sitk.WriteImage(colour, path)
    except RuntimeError:
        Path(path).unlink(missing_ok=True)
        raise OchreError(f"cannot write colour volume {path}") from None


def _for_message(values: tuple[float, ...]) -> tuple[float, ...]:
    return tuple(round(v, 6) for v in values)
