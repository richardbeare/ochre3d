"""Render a base image and an overlay stack into a colour volume.

All voxel work is SimpleITK image arithmetic in Float32 (ADR 0002). Every image here lies on
the base image's grid.
"""

from collections.abc import Sequence
from dataclasses import dataclass, replace
from typing import Literal

import numpy as np
import SimpleITK as sitk

ClipMode = Literal["inside", "outside"]
"""Duff-Porter In ("inside") or Out ("outside"): which side of a clip mask's region to keep."""


def image_from_array(array: np.ndarray, grid: sitk.Image) -> sitk.Image:
    """A Float32 image of a (z, y, x) array on grid's spacing, origin and direction.

    TEMPORARY: the one place numpy image data comes back into SimpleITK, while intensity colour
    maps are still computed in numpy. Removed by issue 03 of simpleitk-pipeline.
    """
    image = sitk.GetImageFromArray(np.asarray(array, dtype=np.float32))
    image.CopyInformation(grid)
    return image


@dataclass(frozen=True)
class OverlayColours:
    """An overlay as colour and opacity per voxel, ready to composite: Float32 images, 0 to 1."""

    r: sitk.Image
    g: sitk.Image
    b: sitk.Image
    alpha: sitk.Image

    @classmethod
    def from_arrays(cls, colours: np.ndarray, alpha: np.ndarray, grid: sitk.Image):
        """TEMPORARY (see image_from_array): colours (z, y, x, 3) and alpha (z, y, x) arrays."""
        r, g, b = (image_from_array(colours[..., channel], grid) for channel in range(3))
        return cls(r=r, g=g, b=b, alpha=image_from_array(alpha, grid))

    @classmethod
    def from_8bit(cls, channels: Sequence[sitk.Image], alpha: sitk.Image) -> "OverlayColours":
        """From R, G, B channel images holding 0 to 255 and a Float32 alpha image."""
        r, g, b = (sitk.Divide(sitk.Cast(channel, sitk.sitkFloat32), 255.0) for channel in channels)
        return cls(r=r, g=g, b=b, alpha=alpha)

    @classmethod
    def from_rgb(cls, rgb: sitk.Image, alpha: sitk.Image) -> "OverlayColours":
        """From an unsigned 8-bit RGB vector image and a Float32 alpha image."""
        return cls.from_8bit([sitk.VectorIndexSelectionCast(rgb, i) for i in range(3)], alpha)

    @property
    def channels(self) -> tuple[sitk.Image, sitk.Image, sitk.Image]:
        return self.r, self.g, self.b

    def clipped(self, region: sitk.Image, mode: ClipMode) -> "OverlayColours":
        """Clip to a clip mask's region (Float32, 1 inside, 0 outside): Duff-Porter In keeps the
        overlay only inside the region, Out only outside, by multiplying its alpha by 1 or 0."""
        keep = region if mode == "inside" else 1.0 - region
        return replace(self, alpha=self.alpha * keep)


@dataclass(frozen=True)
class ColourVolume:
    """The colour volume so far: opaque, as Float32 channel images, 0 to 1."""

    r: sitk.Image
    g: sitk.Image
    b: sitk.Image

    @classmethod
    def from_base(cls, base: sitk.Image, window: tuple[float, float] | None) -> "ColourVolume":
        """The base image as opaque greyscale through window.

        The window defaults to the base image's minimum to maximum, ignoring NaN. A window
        with no width, and NaN voxels, are drawn black.
        """
        grey = _grey(base, window)
        return cls(r=grey, g=grey, b=grey)

    @property
    def channels(self) -> tuple[sitk.Image, sitk.Image, sitk.Image]:
        return self.r, self.g, self.b

    def over(self, overlay: OverlayColours) -> "ColourVolume":
        """Composite overlay on top with Duff-Porter Over; the result stays opaque."""
        alpha = overlay.alpha
        below = 1.0 - alpha
        r, g, b = (
            colour * alpha + result * below
            for colour, result in zip(overlay.channels, self.channels, strict=True)
        )
        return ColourVolume(r=r, g=g, b=b)

    def to_image(self) -> sitk.Image:
        """An unsigned 8-bit RGB vector image on the base image's grid."""
        return sitk.Compose(
            [
                sitk.Clamp(sitk.Round(channel * 255.0), sitk.sitkUInt8, 0, 255)
                for channel in self.channels
            ]
        )


def _grey(base: sitk.Image, window: tuple[float, float] | None) -> sitk.Image:
    intensities = sitk.Cast(base, sitk.sitkFloat32)
    nan = intensities != intensities
    if window is None:
        window = _range_ignoring_nan(intensities, nan)
    low, high = window
    if not high > low:
        black = sitk.Image(base.GetSize(), sitk.sitkFloat32)
        black.CopyInformation(base)
        return black
    grey = sitk.IntensityWindowing(intensities, low, high, 0.0, 1.0)
    return sitk.Mask(grey, nan, outsideValue=0.0, maskingValue=1)


def _range_ignoring_nan(intensities: sitk.Image, nan: sitk.Image) -> tuple[float, float]:
    """The minimum and maximum of the voxels that aren't NaN, or (0, 0) if all are."""
    statistics = sitk.LabelStatisticsImageFilter()
    statistics.Execute(intensities, nan == 0)
    if not statistics.HasLabel(1):
        return 0.0, 0.0
    return statistics.GetMinimum(1), statistics.GetMaximum(1)
