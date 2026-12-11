"""Turn the ochre3d-slicer command line into a description of the run.

The command line follows FSL slicer's: the input, main options, then output options, each
naming its own PNG. Like ochre3d's, it is read by hand.
"""

import math
from dataclasses import dataclass

from ochre3d.errors import OchreError
from ochre3d.slices import AXIAL, CORONAL, SAGITTAL, Plane

HELP = """\
usage: ochre3d-slicer INPUT [-L] [-s SCALE] [-n] [-u] [-c]
                      OUTPUT_OPTION [OUTPUT_OPTION]...

Write slices of a colour volume made by ochre3d as PNG pictures, in the style of FSL
slicer. Slices are shown as FSL slicer shows them, in the radiological convention: the
patient's right on the picture's left in axial and coronal slices, anterior on the right
in sagittal slices; anterior at the top of axial slices, superior at the top of the
others. Each is cut across whichever voxel axis is closest to its anatomical axis, and
its pixels are made square at the smaller in-plane spacing.

  INPUT             a colour volume: a 3D image of 8-bit RGB voxels, as ochre3d writes.

main options (each at most once, before any output option; they apply to every output):
  -L                label each slice at its top-left with its plane and slice number, as
                    FSL slicer does: X, Y or Z (for -x, -y, -z) and the slice number
                    counted from 0 as in ITK-SNAP, e.g. Z=7.
  -s SCALE          scale every picture by SCALE, any positive number, after its pixels
                    are made square. Default 1.
  -n                use nearest-neighbour interpolation, so every pixel is a colour from
                    the volume. Default: linear.
  -u                leave out the R that marks the patient's right at the bottom-left of
                    axial and coronal slices.
  -c                add a red dot at the top-right of each picture.

output options (any number, at least one; each writes one PNG):
  -x SLICE PNG      write a sagittal slice.
  -y SLICE PNG      write a coronal slice.
  -z SLICE PNG      write an axial slice.
                    SLICE counts along the volume's voxel axis closest to the slice's
                    anatomical axis (left-right, posterior-anterior, inferior-superior):
                    above 0 (at most 1) it is a fraction of the way along it; below 0,
                    -SLICE is a slice number, counted from 0 as in ITK-SNAP.
  -a PNG            write the middle sagittal, coronal and axial slices side by side, in
                    that order, each centred vertically on black.
  -A WIDTH PNG      write every axial slice, from inferior to superior, in rows from the
                    top-left on black, with as many slices per row as fit in WIDTH
                    pixels (at least one).
  -S SAMPLE WIDTH PNG
                    as -A, but only every SAMPLE-th axial slice, from the most inferior.
"""


@dataclass(frozen=True)
class Help:
    text: str = HELP


@dataclass(frozen=True)
class Position:
    """Where to slice: a fraction of the way along the axis, or a slice number."""

    option: str
    fraction: float | None = None
    number: int | None = None

    @classmethod
    def parse(cls, option: str, text: str) -> "Position":
        try:
            value = float(text)
        except ValueError:
            value = math.nan
        if 0 < value <= 1:
            return cls(option, fraction=value)
        if value < 0 and value.is_integer():
            return cls(option, number=int(-value))
        raise OchreError(
            f"{option} position must be a fraction above 0 and at most 1, or a negative "
            f"slice number; got {text}"
        )

    def index(self, count: int) -> int:
        if self.fraction is not None:
            return min(math.floor(self.fraction * count), count - 1)
        if self.number >= count:
            raise OchreError(
                f"{self.option} asks for slice {self.number}, but the last slice is {count - 1}"
            )
        return self.number


@dataclass(frozen=True)
class Slice:
    """One output: a single slice in plane written to path."""

    plane: Plane
    position: Position
    path: str


@dataclass(frozen=True)
class Overview:
    """One output: the middle sagittal, coronal and axial slices side by side."""

    path: str


@dataclass(frozen=True)
class Montage:
    """One output: every sample-th axial slice, from the most inferior, in rows at most
    width pixels wide."""

    sample: int
    width: int
    path: str


Output = Slice | Overview | Montage

_MAIN_OPTIONS = ("-L", "-c", "-n", "-s", "-u")
_SLICE_OPTIONS = {"-x": SAGITTAL, "-y": CORONAL, "-z": AXIAL}


@dataclass(frozen=True)
class Run:
    input: str
    outputs: tuple[Output, ...]
    scale: float = 1.0
    nearest: bool = False
    right_marker: bool = True
    slice_labels: bool = False
    red_dot: bool = False


def parse(argv: list[str]) -> Run | Help:
    if not argv or argv[0] in ("-h", "--help"):
        return Help()
    tokens = iter(argv[1:])
    outputs: list[Output] = []
    scale = 1.0
    nearest = False
    right_marker = True
    slice_labels = False
    red_dot = False
    seen: set[str] = set()
    for token in tokens:
        if token in _MAIN_OPTIONS:
            if outputs:
                raise OchreError(f"{token} is a main option and must come before output options")
            if token in seen:
                raise OchreError(f"{token} given more than once")
            seen.add(token)
        if token == "-n":
            nearest = True
        elif token == "-u":
            right_marker = False
        elif token == "-L":
            slice_labels = True
        elif token == "-c":
            red_dot = True
        elif token == "-s":
            (text,) = _values(tokens, token, ("SCALE",))
            scale = _positive_number(token, text)
        elif token in _SLICE_OPTIONS:
            position, path = _values(tokens, token, ("SLICE", "PNG"))
            outputs.append(Slice(_SLICE_OPTIONS[token], Position.parse(token, position), path))
        elif token == "-S":
            sample, width, path = _values(tokens, token, ("SAMPLE", "WIDTH", "PNG"))
            outputs.append(
                Montage(_count(token, "SAMPLE", sample), _count(token, "WIDTH", width), path)
            )
        elif token == "-A":
            width, path = _values(tokens, token, ("WIDTH", "PNG"))
            outputs.append(Montage(1, _count(token, "WIDTH", width), path))
        elif token == "-a":
            (path,) = _values(tokens, token, ("PNG",))
            outputs.append(Overview(path))
        elif token.startswith("-"):
            raise OchreError(f"unknown option {token}")
        else:
            raise OchreError(
                f"ochre3d-slicer takes one input, {argv[0]}, but was also given {token}"
            )
    if not outputs:
        raise OchreError("no output options given: add one such as -z 0.5 axial.png")
    return Run(argv[0], tuple(outputs), scale, nearest, right_marker, slice_labels, red_dot)


def _values(tokens, option: str, names: tuple[str, ...]) -> list[str]:
    values = [next(tokens, None) for _ in names]
    if None in values:
        raise OchreError(f"{option} needs {' '.join(names)}")
    return values


def _positive_number(option: str, text: str) -> float:
    try:
        value = float(text)
    except ValueError:
        value = math.nan
    if not (0 < value < math.inf):
        raise OchreError(f"{option} must be a positive number; got {text}")
    return value


def _count(option: str, name: str, text: str) -> int:
    try:
        value = int(text)
    except ValueError:
        value = 0
    if value < 1:
        raise OchreError(f"{option} {name} must be a whole number of at least 1; got {text}")
    return value
