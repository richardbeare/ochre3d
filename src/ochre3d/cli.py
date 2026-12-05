"""The ochre3d command."""

import sys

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


def _read_label_overlay(
    path: str, role: str, base: sitk.Image
) -> tuple[sitk.Image, list[int] | None]:
    """Read and check a label overlay, and carry it onto the base image's grid, resampling
    it by nearest neighbour when its grid differs. When resampled, also returns the non-zero
    labels of the image as read (resampling may drop some); otherwise None."""
    image = read_scalar_volume(path, role)
    resample = _needs_resampling(image, path, role, base)
    labels = label_values(image, path, role)
    if not resample:
        labels.CopyInformation(base)
        return labels, None
    _note_resampling(path, role)
    resampled = resample_nearest(labels, base)
    present = present_labels(labels)
    _warn_lost(path, role, sorted(set(present) - set(present_labels(resampled))))
    return resampled, present


def _read_intensity_overlay(path: str, role: str, base: sitk.Image) -> sitk.Image:
    """Read an intensity overlay and carry it onto the base image's grid, resampling it
    linearly when its grid differs."""
    image = read_scalar_volume(path, role)
    if not _needs_resampling(image, path, role, base):
        image.CopyInformation(base)
        return image
    _note_resampling(path, role)
    return resample_linear(image, base)


def _needs_resampling(image: sitk.Image, path: str, role: str, base: sitk.Image) -> bool:
    """Whether the image's grid differs from the base image's beyond the grid tolerance;
    fails naming the file if it then doesn't overlap the base image at all."""
    if on_same_grid(image, base):
        return False
    if not overlaps(image, base):
        raise OchreError(f"{role} {path} does not overlap the base image")
    return True


def _note_resampling(path: str, role: str) -> None:
    _note(f"resampling {role} {path} onto the base image's grid")


def _clip_region(clip: Clip, base: sitk.Image) -> sitk.Image:
    """The clip mask's region as Float32, 1 inside and 0 outside: its voxels with the chosen
    label values, or else its non-zero voxels."""
    role = "clip mask"
    image = read_scalar_volume(clip.path, role)
    resample = _needs_resampling(image, clip.path, role, base)
    original = whole_number_values(image, clip.path, role)
    if resample:
        _note_resampling(clip.path, role)
        values = resample_nearest(original, base)
        # Resampling fills voxels beyond the clip mask's extent with 0, which may be a chosen
        # label: those voxels are outside its region all the same. (They are never non-zero,
        # so the default region needs no such restriction.)
        extent = coverage(image, base)
    else:
        original.CopyInformation(base)
        values = original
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
        image = _read_intensity_overlay(overlay.path, role, base)
        return intensity_colours(image, overlay.opacity, overlay.colour_map)
    labels, present = _read_label_overlay(overlay.path, role, base)
    colours, missing = label_colours(
        labels, overlay.opacity, overlay.colour_map, overlay.cycle, present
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
