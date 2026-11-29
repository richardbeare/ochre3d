"""The ochre3d command."""

import sys

import numpy as np
import SimpleITK as sitk

from ochre3d.arguments import Clip, Help, IntensityOverlay, Overlay, parse
from ochre3d.colour_maps import intensity_colours, label_colours
from ochre3d.errors import OchreError
from ochre3d.images import (
    check_same_grid,
    label_values,
    read_scalar_volume,
    whole_number_values,
    write_colour_volume,
)
from ochre3d.render import OverlayColours, apply_clipping, render


def main(argv: list[str] | None = None) -> int:
    try:
        run = parse(sys.argv[1:] if argv is None else argv)
        if isinstance(run, Help):
            print(run.text, end="")
            return 0

        base = read_scalar_volume(run.base, "base image")
        overlay_stack = [_load_overlay(overlay, base) for overlay in run.overlays]
        colours = render(sitk.GetArrayViewFromImage(base), run.window, overlay_stack)
        write_colour_volume(colours, base, run.output)
    except OchreError as error:
        return _fail(str(error))
    except (RuntimeError, OSError) as error:
        # Unexpected SimpleITK or file-system failures still get a one-line error.
        return _fail(" ".join(str(error).split()))
    return 0


def _load_overlay(overlay: Overlay, base: sitk.Image) -> OverlayColours:
    """Read and check an overlay against the base image, apply its colour map, then clip it."""
    colours = _coloured_overlay(overlay, base)
    if overlay.clip is None:
        return colours
    return apply_clipping(colours, _clip_region(overlay.clip, base), overlay.clip.mode)


def _clip_region(clip: Clip, base: sitk.Image) -> np.ndarray:
    """The clip mask's region: its voxels with the chosen label values, or else non-zero."""
    role = "clip mask"
    image = read_scalar_volume(clip.path, role)
    check_same_grid(image, base, clip.path, role)
    values = whole_number_values(image, clip.path, role)
    if clip.labels is None:
        return values != 0
    return np.isin(values, clip.labels)


def _coloured_overlay(overlay: Overlay, base: sitk.Image) -> OverlayColours:
    role = overlay.kind_name
    image = read_scalar_volume(overlay.path, role)
    check_same_grid(image, base, overlay.path, role)
    if isinstance(overlay, IntensityOverlay):
        values = sitk.GetArrayViewFromImage(image)
        return intensity_colours(values, overlay.opacity, overlay.colour_map)
    labels = label_values(image, overlay.path, role)
    colours, missing = label_colours(labels, overlay.opacity, overlay.colour_map)
    if missing:
        listed = ", ".join(str(v) for v in missing)
        _warn(
            f"{role} {overlay.path} has labels missing from colour map {overlay.colour_map}, "
            f"drawn transparent: {listed}"
        )
    return colours


def _warn(message: str) -> None:
    print(f"ochre3d: warning: {message}", file=sys.stderr)


def _fail(message: str) -> int:
    print(f"ochre3d: error: {message}", file=sys.stderr)
    return 1
