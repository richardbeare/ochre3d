"""The ochre3d command."""

import sys

import SimpleITK as sitk

from ochre3d.arguments import Help, LabelOverlay, parse
from ochre3d.colour_maps import default_label_colours
from ochre3d.errors import OchreError
from ochre3d.images import (
    check_same_grid,
    label_values,
    read_scalar_volume,
    write_colour_volume,
)
from ochre3d.render import OverlayColours, render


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


def _load_overlay(overlay: LabelOverlay, base: sitk.Image) -> OverlayColours:
    """Read and check an overlay against the base image, then apply its colour map."""
    role = "label overlay"
    image = read_scalar_volume(overlay.path, role)
    check_same_grid(image, base, overlay.path, role)
    labels = label_values(image, overlay.path, role)
    return default_label_colours(labels, overlay.opacity)


def _fail(message: str) -> int:
    print(f"ochre3d: error: {message}", file=sys.stderr)
    return 1
