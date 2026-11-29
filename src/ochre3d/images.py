"""Reading, checking and writing images."""

from pathlib import Path

import numpy as np
import SimpleITK as sitk

from ochre3d.errors import OchreError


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
