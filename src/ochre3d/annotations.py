"""Text drawn on slices: FSL slicer's layout, but sized to stay readable.

FSL slicer draws fixed 5-pixel bitmaps; here text is drawn with matplotlib's Agg renderer
and bundled DejaVu font, white with a dark outline, sized to the slice.
"""

import matplotlib.patheffects as path_effects
import numpy as np
import SimpleITK as sitk
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

_DPI = 72  # so one point is one pixel
_CAP_HEIGHT = 0.73  # DejaVu Sans capital height, as a fraction of the font size


def text_height(picture_height: int) -> int:
    """The height of capital letters on a picture this many pixels tall."""
    return max(8, round(picture_height / 12))


def with_right_marker(picture: sitk.Image) -> sitk.Image:
    """The picture with an R at its bottom-left: the patient's right, in the radiological
    convention, where FSL slicer puts it."""
    colours = sitk.GetArrayFromImage(picture)
    height = text_height(colours.shape[0])
    margin = max(1, round(height / 4))
    overlay = _text_overlay(colours.shape[:2], "R", height, (margin, margin))
    return sitk.GetImageFromArray(_composite(colours, overlay), isVector=True)


def with_slice_label(picture: sitk.Image, label: str) -> sitk.Image:
    """The picture with label, such as Z=7, at its top-left, where FSL slicer's -L puts it."""
    colours = sitk.GetArrayFromImage(picture)
    height = text_height(colours.shape[0])
    margin = max(1, round(height / 4))
    baseline = colours.shape[0] - margin - height
    overlay = _text_overlay(colours.shape[:2], label, height, (margin, baseline))
    return sitk.GetImageFromArray(_composite(colours, overlay), isVector=True)


def with_red_dot(picture: sitk.Image, slice_height: int) -> sitk.Image:
    """The picture with a red dot at its top-right, where FSL slicer's -c puts it, sized
    like text on a slice slice_height pixels tall."""
    colours = sitk.GetArrayFromImage(picture)
    diameter = text_height(slice_height)
    margin = max(1, round(diameter / 4))
    radius = diameter / 2
    centre_row, centre_column = margin + radius, colours.shape[1] - margin - radius
    rows, columns = np.indices(colours.shape[:2]) + 0.5  # pixel centres
    distance = np.hypot(rows - centre_row, columns - centre_column)
    # Antialiased edge: fully red inside, fading over one pixel at the rim.
    alpha = np.clip(radius + 0.5 - distance, 0, 1)
    overlay = np.zeros((*colours.shape[:2], 4))
    overlay[..., 0] = 255
    overlay[..., 3] = 255 * alpha
    return sitk.GetImageFromArray(_composite(colours, overlay), isVector=True)


def _text_overlay(
    shape: tuple[int, int], text: str, height: int, left_bottom: tuple[int, int]
) -> np.ndarray:
    """An RGBA layer of the given (rows, columns) with text whose baseline starts
    left_bottom pixels from the bottom-left corner."""
    rows, columns = shape
    figure = Figure(figsize=(columns / _DPI, rows / _DPI), dpi=_DPI)
    figure.patch.set_alpha(0)
    canvas = FigureCanvasAgg(figure)
    figure.text(
        left_bottom[0] / columns,
        left_bottom[1] / rows,
        text,
        fontsize=height / _CAP_HEIGHT,
        color="white",
        family="DejaVu Sans",
        weight="bold",
        ha="left",
        va="baseline",
        path_effects=[path_effects.withStroke(linewidth=max(2.0, height / 5), foreground="black")],
    )
    canvas.draw()
    return np.asarray(canvas.buffer_rgba())


def _composite(colours: np.ndarray, overlay: np.ndarray) -> np.ndarray:
    alpha = overlay[..., 3:4] / 255.0
    blended = colours * (1 - alpha) + overlay[..., :3] * alpha
    return np.clip(np.rint(blended), 0, 255).astype(np.uint8)
