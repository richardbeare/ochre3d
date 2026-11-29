"""The ochre3d command."""

import sys

import SimpleITK as sitk

from ochre3d.arguments import Help, parse
from ochre3d.errors import OchreError
from ochre3d.images import read_scalar_volume, write_colour_volume
from ochre3d.render import render


def main(argv: list[str] | None = None) -> int:
    try:
        run = parse(sys.argv[1:] if argv is None else argv)
        if isinstance(run, Help):
            print(run.text, end="")
            return 0

        base = read_scalar_volume(run.base, "base image")
        colours = render(sitk.GetArrayViewFromImage(base), run.window)
        write_colour_volume(colours, base, run.output)
    except OchreError as error:
        return _fail(str(error))
    except (RuntimeError, OSError) as error:
        # Unexpected SimpleITK or file-system failures still get a one-line error.
        return _fail(" ".join(str(error).split()))
    return 0


def _fail(message: str) -> int:
    print(f"ochre3d: error: {message}", file=sys.stderr)
    return 1
