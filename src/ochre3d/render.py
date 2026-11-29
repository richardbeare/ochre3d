"""Render a base image into a colour volume."""

import numpy as np


def render(base: np.ndarray, window: tuple[float, float] | None) -> np.ndarray:
    """Draw the base image as opaque greyscale through an intensity window.

    The window defaults to the base image's minimum to maximum, ignoring NaN. A window with
    no width, and NaN voxels, are drawn black. Returns an unsigned 8-bit array with a
    trailing RGB axis.
    """
    intensities = base.astype(np.float64)
    if window is None:
        finite = intensities[~np.isnan(intensities)]
        window = (finite.min(), finite.max()) if finite.size else (0.0, 0.0)
    low, high = window
    if high > low:
        grey = np.clip((intensities - low) / (high - low), 0.0, 1.0)
        grey = np.nan_to_num(grey, nan=0.0)
    else:
        grey = np.zeros(base.shape)
    rgb = np.repeat(grey[..., np.newaxis], 3, axis=-1)
    return np.rint(rgb * 255).astype(np.uint8)
