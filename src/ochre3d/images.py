"""Reading, checking and writing images."""

import math
from pathlib import Path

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


def read_colour_volume(path: str) -> sitk.Image:
    """Read a colour volume (3D, 3-component, unsigned 8-bit), or fail naming the file."""
    if not Path(path).is_file():
        raise OchreError(f"colour volume {path} does not exist")
    try:
        image = sitk.ReadImage(path)
    except RuntimeError:
        raise OchreError(f"cannot read {path}: not an image SimpleITK can read") from None
    if (
        image.GetDimension() != 3
        or image.GetNumberOfComponentsPerPixel() != 3
        or image.GetPixelID() != sitk.sitkVectorUInt8
    ):
        raise OchreError(
            f"{path} is not a colour volume: expected a 3D image with 8-bit RGB voxels, "
            f"as ochre3d writes, but it is {image.GetDimension()}D with "
            f"{image.GetNumberOfComponentsPerPixel()} {image.GetPixelIDTypeAsString()} "
            "component(s) per voxel"
        )
    return image


def on_same_grid(image: sitk.Image, base: sitk.Image) -> bool:
    """Whether image has the base image's size, and its spacing, origin and direction within
    the grid tolerance."""
    return image.GetSize() == base.GetSize() and all(
        math.isclose(a, b, rel_tol=GRID_TOLERANCE, abs_tol=GRID_TOLERANCE)
        for get in (sitk.Image.GetSpacing, sitk.Image.GetOrigin, sitk.Image.GetDirection)
        for a, b in zip(get(image), get(base), strict=True)
    )


def resample_nearest(image: sitk.Image, base: sitk.Image) -> sitk.Image:
    """The image carried onto the base image's grid by physical position, nearest neighbour,
    0 outside its extent."""
    return sitk.Resample(
        image, base, sitk.Transform(), sitk.sitkNearestNeighbor, 0, image.GetPixelID()
    )


def resample_linear(image: sitk.Image, base: sitk.Image) -> sitk.Image:
    """The image carried onto the base image's grid by physical position, as Float32 with
    linear interpolation, 0 outside its extent."""
    return sitk.Resample(image, base, sitk.Transform(), sitk.sitkLinear, 0, sitk.sitkFloat32)


def coverage(image: sitk.Image, base: sitk.Image) -> sitk.Image:
    """A UInt8 image on the base image's grid: 1 where the base image's voxel centres lie
    within the image's extent (its voxel centres plus or minus half a voxel along each
    axis), 0 elsewhere."""
    ones = sitk.Image(image.GetSize(), sitk.sitkUInt8) + 1
    ones.CopyInformation(image)
    return resample_nearest(ones, base)


def overlaps(image: sitk.Image, base: sitk.Image) -> bool:
    """Whether any of the base image's voxel centres lies within the image's extent."""
    return any_voxel(coverage(image, base))


def any_voxel(mask: sitk.Image) -> bool:
    """Whether any voxel of the image is non-zero."""
    return _maximum(mask) > 0


def whole_number_values(image: sitk.Image, path: str, role: str) -> sitk.Image:
    """The image as Int64, failing naming the file unless every voxel is a whole number
    within the int64 range."""
    floating = image.GetPixelID() in (sitk.sitkFloat32, sitk.sitkFloat64)
    if floating and _maximum((image != image) | (sitk.Abs(image) == math.inf)) > 0:
        raise OchreError(f"{role} {path} must hold whole-number values only")
    # The limits are powers of two, exactly representable as floats, so the comparisons are
    # exact (for uint64 images the extrema are reported as doubles, so values within about
    # 1000 of 2**63 are also refused).
    extrema = sitk.MinimumMaximumImageFilter()
    extrema.Execute(image)
    if extrema.GetMaximum() >= 2**63 or extrema.GetMinimum() < -(2**63):
        raise OchreError(f"{role} {path} has values too large to use (beyond 64-bit integers)")
    values = sitk.Cast(image, sitk.sitkInt64)
    # Casting truncates, so a voxel is whole when casting it back gives the same value.
    if floating and _maximum(sitk.Cast(values, image.GetPixelID()) != image) > 0:
        raise OchreError(f"{role} {path} must hold whole-number values only")
    return values


def label_values(image: sitk.Image, path: str, role: str) -> sitk.Image:
    """The image as Int64 labels, failing naming the file unless every voxel is a whole
    number of 0 or more."""
    values = whole_number_values(image, path, role)
    extrema = sitk.MinimumMaximumImageFilter()
    extrema.Execute(values)
    if extrema.GetMinimum() < 0:
        raise OchreError(f"{role} {path} has negative label values; labels must be 0 or more")
    return values


def _maximum(image: sitk.Image) -> float:
    extrema = sitk.MinimumMaximumImageFilter()
    extrema.Execute(image)
    return extrema.GetMaximum()


def write_colour_volume(colour: sitk.Image, path: str) -> None:
    """Write the colour volume, an RGB vector image, to path."""
    # Checked here because some SimpleITK writers print their own error for a missing directory.
    directory = Path(path).parent
    if not directory.is_dir():
        raise OchreError(f"cannot write colour volume {path}: directory {directory} does not exist")
    try:
        sitk.WriteImage(colour, path)
    except RuntimeError:
        Path(path).unlink(missing_ok=True)
        raise OchreError(f"cannot write colour volume {path}") from None


def check_png_path(path: str) -> None:
    """Fail unless path names a PNG file in a directory that exists."""
    if Path(path).suffix.lower() != ".png":
        raise OchreError(f"output {path} must be a .png file")
    directory = Path(path).parent
    if not directory.is_dir():
        raise OchreError(f"cannot write {path}: directory {directory} does not exist")


def write_png(picture: sitk.Image, path: str) -> None:
    """Write a 2D RGB picture to path as a PNG."""
    try:
        sitk.WriteImage(picture, path, imageIO="PNGImageIO")
    except RuntimeError:
        Path(path).unlink(missing_ok=True)
        raise OchreError(f"cannot write {path}") from None
