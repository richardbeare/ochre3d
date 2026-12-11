"""Turn the command line into an ordered description of the run.

The command line is order-sensitive (overlay options apply to the overlay just before them),
which a standard parser can't express, so arguments are read by hand.
"""

import math
import textwrap
from dataclasses import dataclass
from typing import ClassVar, get_args

from ochre3d.colour_maps import (
    GGSCI_LABEL_COLOUR_MAPS,
    GGSCI_LISTED_NAMES,
    ITKSNAP_LABEL_COLOURS,
    MATPLOTLIB_LABEL_COLOUR_MAPS,
    SUGGESTED_INTENSITY_COLOUR_MAPS,
)
from ochre3d.errors import OchreError
from ochre3d.render import ClipMode

_HELP_TEMPLATE = """\
usage: ochre3d BASE [--window LOW HIGH]
               [{--label PATH | --intensity PATH} [--cmap CMAP] [--cycle] [--reverse]
                [--opacity A] [--clip PATH] [--clip-labels V [V ...]]
                [--clip-mode {inside,outside}]]...
               -o OUTPUT

Composite 3D images into an 8-bit RGB colour volume viewable in ITK-SNAP.

The base image is drawn as opaque greyscale. Each overlay is then composited on top
(Duff-Porter Over) in the order given, later overlays on top. Overlay options such as
--opacity apply to the overlay just before them. --window belongs to the base image and
must come before the first overlay. -o may appear anywhere.

base image:
  BASE              the intensity image (e.g. MRI, CT) drawn as opaque greyscale; the
                    colour volume shares its grid. Any format SimpleITK reads.
  --window LOW HIGH intensity window for the base image: values at or below LOW are
                    black, at or above HIGH are white, linear in between. LOW must be
                    below HIGH. Default: the base image's minimum to maximum.

overlays (each a 3D image, assumed already registered with the base image, as are clip
masks). An overlay or clip mask on a different grid is resampled onto the base image's
grid, with a note: label overlays and clip masks by nearest neighbour, intensity
overlays linearly. Outside an overlay's extent it is transparent; outside a clip mask's
extent is outside its region.
  --label PATH      add a label overlay: a segmentation or binary mask with whole-number
                    values. Label 0 is transparent; other labels take ITK-SNAP's default
                    label colours unless --cmap is given.
  --intensity PATH  add an intensity overlay, such as a thresholded fMRI map. Voxels
                    with value 0 (or NaN) are transparent; the colour map runs from the
                    lowest non-zero value to the highest, after any resampling.

overlay options (apply to the overlay just before them, at most once each):
  --cmap CMAP       the overlay's colour map.
                    For a label overlay: a cyclic colour map name, or, if CMAP names an
                    existing file, a label file. Label 0 is always transparent.
                    A cyclic colour map is a list of colours: label 1 takes the first,
                    label 2 the second, and so on, starting again from the first when
                    the list runs out, so with n colours, labels n apart share a colour.
                    Default: itksnap (ITK-SNAP's {itksnap_count} default colours).
                    Number of colours in brackets. matplotlib's qualitative maps:
                    {matplotlib_names}
                    ggsci's palettes (each also as family_variant, such as npg_nrc):
                    {ggsci_names}
                    A label file gives each label its colour. It is either
                    an ITK-SNAP label description file (as saved by ITK-SNAP's label
                    editor), or a FreeSurfer colour table (FreeSurferColorLUT.txt
                    layout: "index Name R G B A"); its first line decides which. Only
                    each line's index and R, G, B (0-255) are used; --opacity replaces
                    the alpha, and visibility columns are ignored. Each index may appear
                    once. Labels the file doesn't list are transparent, with a warning
                    naming them. With --cycle, the file is a cyclic colour map instead.
                    For an intensity overlay: any matplotlib colour map name, such as
                    {suggested}; or, if CMAP names an existing
                    file, a colour-stop file. Default: hot.
                    A colour-stop file has one stop per line, "position R G B", every
                    value from 0 to 1, positions strictly increasing from 0 to 1;
                    colours are interpolated linearly between stops. Lines starting
                    with # and blank lines are ignored.
  --cycle           for a label overlay whose --cmap is a label file: use the file's
                    colours in line order as a cyclic colour map. Lines with index 0
                    are skipped and the other indices are ignored, so label 1 takes the
                    first remaining line's colour, label 2 the next, and so on.
  --reverse         for an intensity overlay: run the colour map backwards, so the
                    lowest non-zero value takes its top colour and the highest its
                    bottom. Useful for a negative map, whose strongest (most negative)
                    values then take the top colour. Works with a colour-stop file too;
                    for a matplotlib name it is the same as adding _r, as in hot_r.
  --opacity A       the overlay's constant opacity, from 0 to 1. Default: 1.
  --clip PATH       clip the overlay to a clip mask: a whole-number image that limits
                    where the overlay shows and is never drawn. It may be the same file
                    as another overlay.
  --clip-labels V [V ...]
                    the clip mask's region is the voxels with these values. Default: its
                    non-zero voxels. Needs --clip.
  --clip-mode {inside,outside}
                    inside (Duff-Porter In) keeps the overlay only in the region;
                    outside (Duff-Porter Out) keeps it only outside. Default: inside.
                    Needs --clip.

output:
  -o OUTPUT         colour volume to write; the format follows the file extension
                    (e.g. .nii.gz). Required.
  -h, --help        show this help and exit
"""


_HELP_INDENT = " " * 20
_NO_BREAK = "\N{NO-BREAK SPACE}"  # textwrap doesn't break here


def _name_list(names: tuple[str, ...]) -> str:
    """names comma-separated and wrapped to the help text's width, for a placeholder that
    starts its own help line."""
    wrapped = textwrap.fill(
        ", ".join(names), width=88, initial_indent=_HELP_INDENT, subsequent_indent=_HELP_INDENT
    )
    # the template already indents the first line; a name's non-breaking spaces kept it whole
    return wrapped.removeprefix(_HELP_INDENT).replace(_NO_BREAK, " ")


def _counted(counts: dict[str, int]) -> tuple[str, ...]:
    """Each name followed by its number of colours in brackets, such as "tab10 (10)", never
    wrapped between the two."""
    return tuple(f"{name}{_NO_BREAK}({count})" for name, count in counts.items())


HELP = (
    _HELP_TEMPLATE.replace("{suggested}", ", ".join(SUGGESTED_INTENSITY_COLOUR_MAPS))
    .replace("{itksnap_count}", str(len(ITKSNAP_LABEL_COLOURS)))
    .replace("{matplotlib_names}", _name_list(_counted(MATPLOTLIB_LABEL_COLOUR_MAPS)))
    .replace(
        "{ggsci_names}",
        _name_list(_counted({n: len(GGSCI_LABEL_COLOUR_MAPS[n]) for n in GGSCI_LISTED_NAMES})),
    )
)


class UsageError(OchreError):
    """The command line is malformed."""


@dataclass(frozen=True)
class Clip:
    """Restricts an overlay to the inside or outside of a clip mask's region."""

    path: str
    mode: ClipMode = "inside"
    labels: tuple[int, ...] | None = None
    """The region's label values; None means every non-zero voxel."""


@dataclass(frozen=True)
class LabelOverlay:
    kind_name: ClassVar[str] = "label overlay"
    path: str
    opacity: float = 1.0
    colour_map: str | None = None
    cycle: bool = False
    """Read colour_map, a label file, as a cyclic label colour map in line order."""
    clip: Clip | None = None


@dataclass(frozen=True)
class IntensityOverlay:
    kind_name: ClassVar[str] = "intensity overlay"
    path: str
    opacity: float = 1.0
    colour_map: str = "hot"
    reverse: bool = False
    """Run colour_map from position 1 to 0."""
    clip: Clip | None = None


Overlay = LabelOverlay | IntensityOverlay


@dataclass(frozen=True)
class Run:
    base: str
    window: tuple[float, float] | None
    overlays: tuple[Overlay, ...]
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
    overlays: list[_OverlayInProgress] = []

    tokens = _Tokens(argv)
    for token in tokens:
        if token == "-o":
            if output is not None:
                raise UsageError("-o given more than once")
            output = _values(tokens, token, 1)[0]
        elif token == "--window":
            if overlays:
                raise UsageError("--window applies to the base image: give it before any overlay")
            if window is not None:
                raise UsageError("--window given more than once")
            low, high = (_number(value, token) for value in _values(tokens, token, 2))
            if not low < high:
                raise UsageError(f"--window LOW must be below HIGH, got {low:g} and {high:g}")
            window = (low, high)
        elif token in _OVERLAY_KINDS:
            overlays.append(_OverlayInProgress(_OVERLAY_KINDS[token], _values(tokens, token, 1)[0]))
        elif token == "--opacity":
            overlay = _current_overlay(overlays, token)
            opacity = _number(_values(tokens, token, 1)[0], token)
            if not 0 <= opacity <= 1:
                raise UsageError(f"--opacity must be from 0 to 1, got {opacity:g}")
            overlay.set(token, "opacity", opacity)
        elif token == "--cmap":
            _current_overlay(overlays, token).set(token, "colour_map", _values(tokens, token, 1)[0])
        elif token == "--cycle":
            _current_overlay(overlays, token).set(token, "cycle", True)
        elif token == "--reverse":
            _current_overlay(overlays, token).set(token, "reverse", True)
        elif token == "--clip":
            _current_overlay(overlays, token).set_clip(token, "path", _values(tokens, token, 1)[0])
        elif token == "--clip-mode":
            overlay = _current_overlay(overlays, token)
            mode = _values(tokens, token, 1)[0]
            if mode not in get_args(ClipMode):
                raise UsageError(f"--clip-mode must be inside or outside, got {mode!r}")
            overlay.set_clip(token, "mode", mode)
        elif token == "--clip-labels":
            overlay = _current_overlay(overlays, token)
            overlay.set_clip(token, "labels", _clip_labels(tokens))
        elif _looks_like_option(token):
            raise UsageError(f"unknown option {token}")
        elif base is None:
            base = token
        else:
            raise UsageError(f"unexpected argument {token}: only one base image is allowed")

    if base is None:
        raise UsageError("missing base image")
    if output is None:
        raise UsageError("missing output file: use -o OUTPUT")
    return Run(
        base=base,
        window=window,
        overlays=tuple(o.build() for o in overlays),
        output=output,
    )


_OVERLAY_KINDS: dict[str, type[Overlay]] = {
    "--label": LabelOverlay,
    "--intensity": IntensityOverlay,
}


class _OverlayInProgress:
    """An overlay whose options are still being read; each option may be given once."""

    def __init__(self, kind: type[Overlay], path: str):
        self.kind = kind
        self.path = path
        self.options: dict[str, object] = {}
        self.clip_options: dict[str, object] = {}
        self.clip_option_names: list[str] = []

    def set(self, option: str, field: str, value: object) -> None:
        self._set(self.options, option, field, value)

    def set_clip(self, option: str, field: str, value: object) -> None:
        self._set(self.clip_options, option, field, value)
        self.clip_option_names.append(option)

    def _set(self, fields: dict[str, object], option: str, field: str, value: object) -> None:
        if field in fields:
            raise UsageError(f"{option} given more than once for overlay {self.path}")
        fields[field] = value

    def build(self) -> Overlay:
        if self.options.get("cycle"):
            if self.kind is not LabelOverlay:
                raise UsageError(f"--cycle applies only to a label overlay, not {self.path}")
            if "colour_map" not in self.options:
                raise UsageError(f"--cycle for overlay {self.path} needs --cmap with a label file")
        if self.options.get("reverse") and self.kind is not IntensityOverlay:
            raise UsageError(f"--reverse applies only to an intensity overlay, not {self.path}")
        if not self.clip_options:
            return self.kind(self.path, **self.options)
        if "path" not in self.clip_options:
            given = " and ".join(self.clip_option_names)
            raise UsageError(f"{given} for overlay {self.path} needs --clip")
        return self.kind(self.path, **self.options, clip=Clip(**self.clip_options))


class _Tokens:
    """The command-line arguments, read one at a time with a look at the next."""

    def __init__(self, argv: list[str]):
        self._argv = argv
        self._next = 0

    def __iter__(self):
        return self

    def __next__(self) -> str:
        if self._next >= len(self._argv):
            raise StopIteration
        self._next += 1
        return self._argv[self._next - 1]

    def peek(self) -> str | None:
        return self._argv[self._next] if self._next < len(self._argv) else None


def _clip_labels(tokens: _Tokens) -> tuple[int, ...]:
    """The values after --clip-labels: every following number, at least one."""
    labels = []
    while (token := tokens.peek()) is not None and _is_number(token):
        value = float(next(tokens))
        if not value.is_integer():
            raise UsageError(f"--clip-labels expects whole numbers, got {token!r}")
        labels.append(int(value))
    if not labels:
        raise UsageError("--clip-labels needs at least one value")
    return tuple(labels)


def _current_overlay(overlays: list[_OverlayInProgress], option: str) -> _OverlayInProgress:
    """The overlay an overlay option applies to: the most recent one."""
    if not overlays:
        raise UsageError(f"{option} must follow the overlay it applies to")
    return overlays[-1]


def _values(tokens: _Tokens, option: str, count: int) -> list[str]:
    values = [value for _, value in zip(range(count), tokens, strict=False)]
    if len(values) < count or any(_looks_like_option(value) for value in values):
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


def _looks_like_option(text: str) -> bool:
    return text.startswith("-") and len(text) > 1 and not _is_number(text)
