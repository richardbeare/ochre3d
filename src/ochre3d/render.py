"""Render a base image and an overlay stack into a colour volume."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

import numpy as np


@dataclass(frozen=True)
class OverlayColours:
    """An overlay as colour and opacity per voxel, ready to composite.

    colours: floats 0 to 1, shape (z, y, x, 3). alpha: floats 0 to 1, shape (z, y, x).
    """

    colours: np.ndarray
    alpha: np.ndarray


ClipMode = Literal["inside", "outside"]
"""Duff-Porter In ("inside") or Out ("outside"): which side of a clip mask's region to keep."""


def apply_clipping(overlay: OverlayColours, region: np.ndarray, mode: ClipMode) -> OverlayColours:
    """Clip an overlay to a clip mask's region (a boolean array): Duff-Porter In keeps it only
    inside the region, Out only outside, by multiplying its alpha by 1 or 0."""
    keep = region if mode == "inside" else ~region
    return OverlayColours(colours=overlay.colours, alpha=overlay.alpha * keep)


def render(
    base: np.ndarray,
    window: tuple[float, float] | None,
    overlay_stack: Sequence[OverlayColours] = (),
) -> np.ndarray:
    """Draw the base image as opaque greyscale, then composite each overlay on top with Over.

    The window defaults to the base image's minimum to maximum, ignoring NaN. A window with
    no width, and NaN voxels, are drawn black. Returns an unsigned 8-bit array with a
    trailing RGB axis.
    """
    result = np.repeat(_grey(base, window)[..., np.newaxis], 3, axis=-1)
    for overlay in overlay_stack:
        alpha = overlay.alpha[..., np.newaxis]
        result = overlay.colours * alpha + result * (1 - alpha)
    return np.rint(result * 255).astype(np.uint8)


def _grey(base: np.ndarray, window: tuple[float, float] | None) -> np.ndarray:
    intensities = base.astype(np.float64)
    if window is None:
        finite = intensities[~np.isnan(intensities)]
        window = (finite.min(), finite.max()) if finite.size else (0.0, 0.0)
    low, high = window
    if not high > low:
        return np.zeros(base.shape)
    grey = np.clip((intensities - low) / (high - low), 0.0, 1.0)
    return np.nan_to_num(grey, nan=0.0)
