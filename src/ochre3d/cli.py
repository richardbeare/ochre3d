"""The ochre3d command."""

import sys
from collections.abc import Callable
from dataclasses import dataclass

import SimpleITK as sitk

from ochre3d.arguments import Clip, Help, IntensityOverlay, Overlay, parse
from ochre3d.colour_maps import intensity_colours, label_colours, present_labels
from ochre3d.errors import OchreError
from ochre3d.images import (
    any_voxel,
    coverage,
    label_values,
    on_same_grid,
    overlaps,
    read_scalar_volume,
    resample_linear,
    resample_nearest,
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


@dataclass(frozen=True)
class _OnBaseGrid:
    """An image read for an overlay or clip mask: checked as read, and carried onto the base
    image's grid."""

    as_read: sitk.Image  # checked, on its own grid
    image: sitk.Image  # on the base image's grid
    resampled: bool


def _read_onto_base_grid(
    path: str,
    role: str,
    base: sitk.Image,
    resample: Callable[[sitk.Image, sitk.Image], sitk.Image],
    check: Callable[[sitk.Image, str, str], sitk.Image] | None = None,
) -> _OnBaseGrid:
    """Read an image, check it as read, and carry it onto the base image's grid.

    Within the grid tolerance it takes the base image's grid exactly. Otherwise it is
    resampled, with a note, unless it doesn't overlap the base image at all, which fails
    naming the file. check, given (image, path, role), fails on bad values and returns the
    image to use; the overlap check runs first, and the note only once check passes."""
    image = read_scalar_volume(path, role)
    same_grid = on_same_grid(image, base)
    if not same_grid and not overlaps(image, base):
        raise OchreError(f"{role} {path} does not overlap the base image")
    if check is not None:
        image = check(image, path, role)
    if same_grid:
        image.CopyInformation(base)
        return _OnBaseGrid(image, image, resampled=False)
    _note(f"resampling {role} {path} onto the base image's grid")
    return _OnBaseGrid(image, resample(image, base), resampled=True)


def _clip_region(clip: Clip, base: sitk.Image) -> sitk.Image:
    """The clip mask's region as Float32, 1 inside and 0 outside: its voxels with the chosen
    label values, or else its non-zero voxels."""
    role = "clip mask"
    clip_mask = _read_onto_base_grid(clip.path, role, base, resample_nearest, whole_number_values)
    original, values, resample = clip_mask.as_read, clip_mask.image, clip_mask.resampled
    if resample:
        # Resampling fills voxels beyond the clip mask's extent with 0, which may be a chosen
        # label: those voxels are outside its region all the same. (They are never non-zero,
        # so the default region needs no such restriction.)
        extent = coverage(original, base)
    if clip.labels is None:
        region = values != 0
        if resample and any_voxel(original != 0) and not any_voxel(region):
            _warn(
                f"{role} {clip.path} loses its non-zero region in resampling onto the base "
                "image's grid"
            )
    else:
        region = values != values  # all 0
        lost = []
        for label in clip.labels:
            chosen = values == label
            if resample:
                chosen = chosen & extent
                if any_voxel(original == label) and not any_voxel(chosen):
                    lost.append(label)
            region = region | chosen
        _warn_lost(clip.path, role, sorted(set(lost)))
    return sitk.Cast(region, sitk.sitkFloat32)


def _coloured_overlay(overlay: Overlay, base: sitk.Image) -> OverlayColours:
    role = overlay.kind_name
    if isinstance(overlay, IntensityOverlay):
        values = _read_onto_base_grid(overlay.path, role, base, resample_linear)
        return intensity_colours(values.image, overlay.opacity, overlay.colour_map, overlay.reverse)
    labels = _read_onto_base_grid(overlay.path, role, base, resample_nearest, label_values)
    # The labels as read, when resampling may have dropped some: missing labels are reported
    # from these, and lost ones are those resampling dropped.
    present = None
    if labels.resampled:
        present = present_labels(labels.as_read)
        lost = sorted(set(present) - set(present_labels(labels.image)))
        _warn_lost(overlay.path, role, lost)
    colours, missing = label_colours(
        labels.image, overlay.opacity, overlay.colour_map, overlay.cycle, present
    )
    if missing:
        listed = ", ".join(str(v) for v in missing)
        _warn(
            f"{role} {overlay.path} has labels missing from colour map {overlay.colour_map}, "
            f"drawn transparent: {listed}"
        )
    return colours


def _warn_lost(path: str, role: str, lost: list[int]) -> None:
    if lost:
        listed = ", ".join(str(v) for v in lost)
        _warn(f"{role} {path} loses labels in resampling onto the base image's grid: {listed}")


def _note(message: str) -> None:
    print(f"ochre3d: note: {message}", file=sys.stderr)


def _warn(message: str) -> None:
    print(f"ochre3d: warning: {message}", file=sys.stderr)


def _fail(message: str) -> int:
    print(f"ochre3d: error: {message}", file=sys.stderr)
    return 1
