"""The ochre3d command."""

import sys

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
from ochre3d.render import ColourVolume, OverlayColours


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
    return colours.clipped(_clip_region(overlay.clip, base), overlay.clip.mode)


def _read_on_base_grid(path: str, role: str, base: sitk.Image) -> sitk.Image:
    """Read an image and check it lies on the base image's grid.

    The grid check allows a small tolerance but SimpleITK's arithmetic doesn't, so the image
    then takes the base image's spacing, origin and direction exactly.
    """
    image = read_scalar_volume(path, role)
    check_same_grid(image, base, path, role)
    image.CopyInformation(base)
    return image


def _clip_region(clip: Clip, base: sitk.Image) -> sitk.Image:
    """The clip mask's region as Float32, 1 inside and 0 outside: its voxels with the chosen
    label values, or else its non-zero voxels."""
    role = "clip mask"
    values = whole_number_values(_read_on_base_grid(clip.path, role, base), clip.path, role)
    if clip.labels is None:
        region = values != 0
    else:
        region = values != values  # all 0
        for label in clip.labels:
            region = region | (values == label)
    return sitk.Cast(region, sitk.sitkFloat32)


def _coloured_overlay(overlay: Overlay, base: sitk.Image) -> OverlayColours:
    role = overlay.kind_name
    image = _read_on_base_grid(overlay.path, role, base)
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
    return colours


def _warn(message: str) -> None:
    print(f"ochre3d: warning: {message}", file=sys.stderr)


def _fail(message: str) -> int:
    print(f"ochre3d: error: {message}", file=sys.stderr)
    return 1
