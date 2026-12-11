"""The ochre3d-slicer command: PNG slices of a colour volume."""

import sys

import SimpleITK as sitk

from ochre3d.annotations import with_right_marker
from ochre3d.errors import OchreError
from ochre3d.images import check_png_path, read_colour_volume, write_png
from ochre3d.slicer_arguments import Help, Montage, Output, Overview, Position, Run, Slice, parse
from ochre3d.slices import (
    AXIAL,
    CORONAL,
    SAGITTAL,
    OrientedVolume,
    Plane,
    resize,
    side_by_side,
    tiled,
)


def main(argv: list[str] | None = None) -> int:
    try:
        run = parse(sys.argv[1:] if argv is None else argv)
        if isinstance(run, Help):
            print(run.text, end="")
            return 0

        for output in run.outputs:
            check_png_path(output.path)
        volume = OrientedVolume(read_colour_volume(run.input))
        # Every picture is made before any is written, so a failing run writes nothing.
        pictures = [_picture(output, volume, run) for output in run.outputs]
        for output, picture in zip(run.outputs, pictures, strict=True):
            write_png(picture, output.path)
    except OchreError as error:
        return _fail(str(error))
    return 0


def _picture(output: Output, volume: OrientedVolume, run: Run) -> sitk.Image:
    match output:
        case Slice(plane, position):
            return _slice(volume, plane, position, run)
        case Overview():
            middle = Position("-a", fraction=0.5)
            return side_by_side(
                [_slice(volume, plane, middle, run) for plane in (SAGITTAL, CORONAL, AXIAL)]
            )
        case Montage(sample, width):
            indices = volume.indices_in_physical_order(AXIAL)[::sample]
            pictures = [_annotated(volume, AXIAL, i, run) for i in indices]
            return tiled(pictures, max(1, width // pictures[0].GetWidth()))


def _slice(volume: OrientedVolume, plane: Plane, position: Position, run: Run) -> sitk.Image:
    return _annotated(volume, plane, position.index(volume.slice_count(plane)), run)


def _annotated(volume: OrientedVolume, plane: Plane, index: int, run: Run) -> sitk.Image:
    """The slice at index, resized, with its annotations drawn on at the final size."""
    picture = resize(volume.cut(plane, index), run.scale, run.nearest)
    if run.right_marker and plane in (AXIAL, CORONAL):
        picture = with_right_marker(picture)
    return picture


def _fail(message: str) -> int:
    print(f"ochre3d-slicer: error: {message}", file=sys.stderr)
    return 1
