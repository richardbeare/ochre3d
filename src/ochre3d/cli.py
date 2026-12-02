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
from ochre3d.render import ColourVolume, OverlayColours, image_from_array


def main(argv: list[str] | None = None) -> int:
    try:
        run = parse(sys.argv[1:] if argv is None else argv)
        if isinstance(run, Help):
            print(run.text, end="")
            return 0

        base = read_scalar_volume(run.base, "base image")
        volume = ColourVolume.from_base(base, run.window)
        for overlay in run.overlays:
            volume = volume.over(_load_overlay(overlay, base))
        write_colour_volume(volume.to_image(), run.output)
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
    region = image_from_array(_clip_region(overlay.clip, base), base)
    return colours.clipped(region, overlay.clip.mode)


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
        colours = intensity_colours(values, overlay.opacity, overlay.colour_map)
        return OverlayColours.from_arrays(colours.colours, colours.alpha, base)
    labels = label_values(image, overlay.path, role)
    colours, missing = label_colours(labels, overlay.opacity, overlay.colour_map)
    if missing:
        listed = ", ".join(str(v) for v in missing)
        _warn(
            f"{role} {overlay.path} has labels missing from colour map {overlay.colour_map}, "
            f"drawn transparent: {listed}"
        )
    return OverlayColours.from_arrays(colours.colours, colours.alpha, base)


def _warn(message: str) -> None:
    print(f"ochre3d: warning: {message}", file=sys.stderr)


def _fail(message: str) -> int:
    print(f"ochre3d: error: {message}", file=sys.stderr)
    return 1
