"""Turn the command line into an ordered description of the run.

The command line is order-sensitive (overlay options apply to the overlay just before them),
which a standard parser can't express, so arguments are read by hand.
"""

import math
from dataclasses import dataclass

from ochre3d.errors import OchreError

HELP = """\
usage: ochre3d BASE [--window LOW HIGH] -o OUTPUT

Composite 3D images into an 8-bit RGB colour volume viewable in ITK-SNAP.

positional arguments:
  BASE              base image: the intensity image (e.g. MRI, CT) drawn as opaque
                    greyscale; the colour volume shares its grid. Any format SimpleITK
                    reads.

options:
  --window LOW HIGH intensity window for the base image: values at or below LOW are
                    black, at or above HIGH are white, linear in between. LOW must be
                    below HIGH. Default: the base image's minimum to maximum.
  -o OUTPUT         colour volume to write; the format follows the file extension
                    (e.g. .nii.gz). Required.
  -h, --help        show this help and exit
"""


class UsageError(OchreError):
    """The command line is malformed."""


@dataclass(frozen=True)
class Run:
    base: str
    window: tuple[float, float] | None
    output: str


@dataclass(frozen=True)
class Help:
    text: str = HELP


def parse(argv: list[str]) -> Run | Help:
    if "-h" in argv or "--help" in argv:
        return Help()

    base: str | None = None
    window: tuple[float, float] | None = None
    output: str | None = None

    tokens = iter(argv)
    for token in tokens:
        if token == "-o":
            if output is not None:
                raise UsageError("-o given more than once")
            output = _values(tokens, token, 1)[0]
        elif token == "--window":
            if window is not None:
                raise UsageError("--window given more than once")
            low, high = (_number(value, token) for value in _values(tokens, token, 2))
            if not low < high:
                raise UsageError(f"--window LOW must be below HIGH, got {low:g} and {high:g}")
            window = (low, high)
        elif token.startswith("-") and len(token) > 1 and not _is_number(token):
            raise UsageError(f"unknown option {token}")
        elif base is None:
            base = token
        else:
            raise UsageError(f"unexpected argument {token}: only one base image is allowed")

    if base is None:
        raise UsageError("missing base image")
    if output is None:
        raise UsageError("missing output file: use -o OUTPUT")
    return Run(base=base, window=window, output=output)


def _values(tokens, option: str, count: int) -> list[str]:
    values = [value for _, value in zip(range(count), tokens, strict=False)]
    if len(values) < count:
        raise UsageError(f"{option} needs {count} value{'s' if count > 1 else ''}")
    return values


def _number(text: str, option: str) -> float:
    try:
        value = float(text)
    except ValueError:
        value = math.nan
    if not math.isfinite(value):
        raise UsageError(f"{option} expects a number, got {text!r}")
    return value


def _is_number(text: str) -> bool:
    try:
        float(text)
    except ValueError:
        return False
    return True
