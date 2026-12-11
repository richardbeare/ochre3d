"""The ochre3d-slicer command: PNG slices of a colour volume."""

import sys

from ochre3d.errors import OchreError
from ochre3d.images import check_png_path, read_colour_volume, write_png
from ochre3d.slicer_arguments import Help, parse
from ochre3d.slices import OrientedVolume, resize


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
        pictures = [
            resize(
                volume.cut(output.plane, output.position.index(volume.slice_count(output.plane))),
                run.scale,
                run.nearest,
            )
            for output in run.outputs
        ]
        for output, picture in zip(run.outputs, pictures, strict=True):
            write_png(picture, output.path)
    except OchreError as error:
        return _fail(str(error))
    return 0


def _fail(message: str) -> int:
    print(f"ochre3d-slicer: error: {message}", file=sys.stderr)
    return 1
