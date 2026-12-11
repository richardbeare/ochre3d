"""Colour maps: turn an overlay's voxel values into colour and opacity."""

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import SimpleITK as sitk

from ochre3d.errors import OchreError
from ochre3d.ggsci_palettes import GGSCI_PALETTES
from ochre3d.render import OverlayColours

RGB = tuple[int, int, int]

# The data line layouts of the two label colour map file formats. A file's first data line
# decides its format, and every data line must then be in that format.
_LABEL_FILE_FORMATS = {
    # index, R, G, B (0-255), alpha, visibility, mesh visibility, "quoted name". Like ITK-SNAP's
    # own reader (ColorLabelTable::LoadFromFile), the name's closing quote is optional.
    "ITK-SNAP label description": re.compile(
        r"^\s*(?P<index>\d+)\s+(?P<r>\d+)\s+(?P<g>\d+)\s+(?P<b>\d+)"
        r"\s+[-+.\deE]+\s+\d+\s+\d+\s+\".*$"
    ),
    # index, unquoted name without spaces, R, G, B (0-255), A: FreeSurferColorLUT.txt.
    "FreeSurfer colour table": re.compile(
        r"^\s*(?P<index>\d+)\s+\S+\s+(?P<r>\d+)\s+(?P<g>\d+)\s+(?P<b>\d+)\s+[-+.\deE]+\s*$"
    ),
}
_LABEL_FILE_LAYOUTS = (
    'ITK-SNAP label description lines (index R G B alpha visibility mesh "name") or '
    "FreeSurfer colour table lines (index Name R G B A)"
)

# ITK-SNAP's default label colours, in order. Label value i (i > 0) takes entry (i - 1) % 130;
# label 0 is the clear label and is never drawn.
# Source: ITK-SNAP Logic/Common/ColorLabelTable.cxx, m_ColorList and GetDefaultColorLabel, at
# https://github.com/pyushkevich/itksnap/blob/85dd745631bc67bd536681f3f425aaacbb8fbed0/Logic/Common/ColorLabelTable.cxx
ITKSNAP_LABEL_COLOURS = (
    (255, 0, 0),  # #FF0000
    (0, 255, 0),  # #00FF00
    (0, 0, 255),  # #0000FF
    (255, 255, 0),  # #FFFF00
    (0, 255, 255),  # #00FFFF
    (255, 0, 255),  # #FF00FF
    (255, 239, 213),  # #FFEFD5
    (0, 0, 205),  # #0000CD
    (205, 133, 63),  # #CD853F
    (210, 180, 140),  # #D2B48C
    (102, 205, 170),  # #66CDAA
    (0, 0, 128),  # #000080
    (0, 139, 139),  # #008B8B
    (46, 139, 87),  # #2E8B57
    (255, 228, 225),  # #FFE4E1
    (106, 90, 205),  # #6A5ACD
    (221, 160, 221),  # #DDA0DD
    (233, 150, 122),  # #E9967A
    (165, 42, 42),  # #A52A2A
    (255, 250, 250),  # #FFFAFA
    (147, 112, 219),  # #9370DB
    (218, 112, 214),  # #DA70D6
    (75, 0, 130),  # #4B0082
    (255, 182, 193),  # #FFB6C1
    (60, 179, 113),  # #3CB371
    (255, 235, 205),  # #FFEBCD
    (255, 228, 196),  # #FFE4C4
    (218, 165, 32),  # #DAA520
    (0, 128, 128),  # #008080
    (188, 143, 143),  # #BC8F8F
    (255, 105, 180),  # #FF69B4
    (255, 218, 185),  # #FFDAB9
    (222, 184, 135),  # #DEB887
    (127, 255, 0),  # #7FFF00
    (139, 69, 19),  # #8B4513
    (124, 252, 0),  # #7CFC00
    (255, 255, 224),  # #FFFFE0
    (70, 130, 180),  # #4682B4
    (0, 100, 0),  # #006400
    (238, 130, 238),  # #EE82EE
    (238, 232, 170),  # #EEE8AA
    (240, 255, 240),  # #F0FFF0
    (245, 222, 179),  # #F5DEB3
    (184, 134, 11),  # #B8860B
    (32, 178, 170),  # #20B2AA
    (255, 20, 147),  # #FF1493
    (25, 25, 112),  # #191970
    (112, 128, 144),  # #708090
    (34, 139, 34),  # #228B22
    (248, 248, 255),  # #F8F8FF
    (245, 255, 250),  # #F5FFFA
    (255, 160, 122),  # #FFA07A
    (144, 238, 144),  # #90EE90
    (173, 255, 47),  # #ADFF2F
    (65, 105, 225),  # #4169E1
    (255, 99, 71),  # #FF6347
    (250, 240, 230),  # #FAF0E6
    (128, 0, 0),  # #800000
    (50, 205, 50),  # #32CD32
    (244, 164, 96),  # #F4A460
    (255, 255, 240),  # #FFFFF0
    (123, 104, 238),  # #7B68EE
    (255, 165, 0),  # #FFA500
    (173, 216, 230),  # #ADD8E6
    (255, 192, 203),  # #FFC0CB
    (127, 255, 212),  # #7FFFD4
    (255, 140, 0),  # #FF8C00
    (143, 188, 143),  # #8FBC8F
    (220, 20, 60),  # #DC143C
    (253, 245, 230),  # #FDF5E6
    (255, 250, 240),  # #FFFAF0
    (0, 206, 209),  # #00CED1
    (0, 255, 127),  # #00FF7F
    (128, 0, 128),  # #800080
    (255, 250, 205),  # #FFFACD
    (250, 128, 114),  # #FA8072
    (148, 0, 211),  # #9400D3
    (178, 34, 34),  # #B22222
    (255, 127, 80),  # #FF7F50
    (135, 206, 235),  # #87CEEB
    (100, 149, 237),  # #6495ED
    (240, 230, 140),  # #F0E68C
    (250, 235, 215),  # #FAEBD7
    (255, 245, 238),  # #FFF5EE
    (107, 142, 35),  # #6B8E23
    (135, 206, 250),  # #87CEFA
    (0, 0, 139),  # #00008B
    (139, 0, 139),  # #8B008B
    (245, 245, 220),  # #F5F5DC
    (186, 85, 211),  # #BA55D3
    (255, 228, 181),  # #FFE4B5
    (255, 222, 173),  # #FFDEAD
    (0, 191, 255),  # #00BFFF
    (210, 105, 30),  # #D2691E
    (255, 248, 220),  # #FFF8DC
    (47, 79, 79),  # #2F4F4F
    (72, 61, 139),  # #483D8B
    (175, 238, 238),  # #AFEEEE
    (128, 128, 0),  # #808000
    (176, 224, 230),  # #B0E0E6
    (255, 240, 245),  # #FFF0F5
    (139, 0, 0),  # #8B0000
    (240, 255, 255),  # #F0FFFF
    (255, 215, 0),  # #FFD700
    (216, 191, 216),  # #D8BFD8
    (119, 136, 153),  # #778899
    (219, 112, 147),  # #DB7093
    (72, 209, 204),  # #48D1CC
    (255, 0, 255),  # #FF00FF
    (199, 21, 133),  # #C71585
    (154, 205, 50),  # #9ACD32
    (189, 183, 107),  # #BDB76B
    (240, 248, 255),  # #F0F8FF
    (230, 230, 250),  # #E6E6FA
    (0, 250, 154),  # #00FA9A
    (85, 107, 47),  # #556B2F
    (64, 224, 208),  # #40E0D0
    (153, 50, 204),  # #9932CC
    (205, 92, 92),  # #CD5C5C
    (250, 250, 210),  # #FAFAD2
    (95, 158, 160),  # #5F9EA0
    (0, 128, 0),  # #008000
    (255, 69, 0),  # #FF4500
    (224, 255, 255),  # #E0FFFF
    (176, 196, 222),  # #B0C4DE
    (138, 43, 226),  # #8A2BE2
    (30, 144, 255),  # #1E90FF
    (240, 128, 128),  # #F08080
    (152, 251, 152),  # #98FB98
    (160, 82, 45),  # #A0522D
)


# matplotlib's qualitative colour maps: lists of distinct colours, so they can be cyclic label
# colour maps. Its other maps vary smoothly, giving neighbouring labels near-identical colours.
# Each name maps to its number of colours, recorded here so --help needn't import matplotlib;
# a test checks the counts against matplotlib.
MATPLOTLIB_LABEL_COLOUR_MAPS: dict[str, int] = {
    "tab10": 10,
    "tab20": 20,
    "tab20b": 20,
    "tab20c": 20,
    "Set1": 9,
    "Set2": 8,
    "Set3": 12,
    "Pastel1": 9,
    "Pastel2": 8,
    "Paired": 12,
    "Accent": 8,
    "Dark2": 8,
}

# ggsci's palettes by name: family_variant always, and the bare family name when the family
# has only one variant.
GGSCI_LABEL_COLOUR_MAPS: dict[str, tuple[str, ...]] = {
    **{
        f"{family}_{variant}": colours
        for family, variants in GGSCI_PALETTES.items()
        for variant, colours in variants.items()
    },
    **{
        family: colours
        for family, variants in GGSCI_PALETTES.items()
        if len(variants) == 1
        for colours in variants.values()
    },
}

# Each ggsci palette once, by its shortest name, as --help and errors list them.
GGSCI_LISTED_NAMES = tuple(
    name
    for family, variants in GGSCI_PALETTES.items()
    for name in ([family] if len(variants) == 1 else [f"{family}_{v}" for v in variants])
)

# Every label colour map name, each palette once, in the order --help and errors list them.
# Each names a cyclic label colour map.
LABEL_COLOUR_MAP_NAMES = ("itksnap", *MATPLOTLIB_LABEL_COLOUR_MAPS, *GGSCI_LISTED_NAMES)


def cyclic_label_colours(
    labels: sitk.Image, opacity: float, colours: Sequence[RGB]
) -> OverlayColours:
    """Colour an Int64 label image with a cyclic label colour map: label v takes
    colours[(v - 1) % n]; label 0 is transparent."""
    # LabelToRGB colours label p with table entry p % n, but the list starts at label 1, so
    # move its last entry to the front: entry p % n is then colours[(p - 1) % n]. (A dummy
    # entry for label 0 would make the colours cycle every n + 1 labels instead.)
    table = [*colours[-1:], *colours[:-1]]
    to_rgb = sitk.LabelToRGBImageFilter()
    to_rgb.SetColormap([level for colour in table for level in colour])
    to_rgb.SetBackgroundValue(0)
    return OverlayColours.from_rgb(to_rgb.Execute(labels), _alpha(labels != 0, opacity))


def named_label_colour_map(name: str) -> tuple[RGB, ...]:
    """The colours of the cyclic label colour map called name, one of LABEL_COLOUR_MAP_NAMES."""
    if name == "itksnap":
        return ITKSNAP_LABEL_COLOURS
    if name in MATPLOTLIB_LABEL_COLOUR_MAPS:
        # Imported here so runs that don't use a matplotlib map don't pay for matplotlib.
        import matplotlib

        return tuple(
            (round(r * 255), round(g * 255), round(b * 255))
            for r, g, b, *_ in matplotlib.colormaps[name].colors
        )
    if name in GGSCI_LABEL_COLOUR_MAPS:
        return tuple(
            (int(code[1:3], 16), int(code[3:5], 16), int(code[5:7], 16))
            for code in GGSCI_LABEL_COLOUR_MAPS[name]
        )
    raise OchreError(
        f"colour map {name!r} for a label overlay is neither an existing ITK-SNAP or "
        "FreeSurfer label file nor a label colour map name; use one of: "
        f"{', '.join(LABEL_COLOUR_MAP_NAMES)} (ggsci palettes also go by family_variant, "
        "such as npg_nrc)"
    )


@dataclass(frozen=True)
class LabelFileLine:
    """One data line of a label colour map file: its line number, index and colour."""

    number: int
    index: int
    colour: RGB


def read_label_file(path: str) -> list[LabelFileLine]:
    """Read an ITK-SNAP label description file or a FreeSurfer colour table, whichever its
    first data line is, into its data lines in file order."""

    def fail(number: int, problem: str) -> OchreError:
        return OchreError(
            f"label colour map {path} line {number} {problem}; expected, all in one format, "
            f"{_LABEL_FILE_LAYOUTS}, with R, G, B from 0 to 255"
        )

    entries = []
    pattern = None
    for number, line in _data_lines(path, "label colour map"):
        if pattern is None:
            pattern = next((p for p in _LABEL_FILE_FORMATS.values() if p.match(line)), None)
            if pattern is None:
                raise fail(number, "is in neither label file format")
            first_number = number
        match = pattern.match(line)
        if match is None:
            name = next(n for n, p in _LABEL_FILE_FORMATS.items() if p is pattern)
            raise fail(number, f"is not in the {name} format of line {first_number}")
        colour = (int(match["r"]), int(match["g"]), int(match["b"]))
        if max(colour) > 255:
            raise fail(number, "has a colour above 255")
        entries.append(LabelFileLine(number, int(match["index"]), colour))
    return entries


def cyclic_label_colour_map(path: str, lines: list[LabelFileLine]) -> list[RGB]:
    """A label file's lines as a cyclic label colour map: the colours in line order, skipping
    index 0 (always transparent) and ignoring the other indices."""
    colours = [line.colour for line in lines if line.index != 0]
    if not colours:
        raise OchreError(
            f"label colour map {path} has no line with a non-zero index to use with --cycle"
        )
    return colours


def keyed_label_colour_map(path: str, lines: list[LabelFileLine]) -> dict[int, RGB]:
    """A label file's lines as a keyed label colour map: index to colour, each index once."""
    colours: dict[int, RGB] = {}
    line_of: dict[int, int] = {}
    for line in lines:
        if line.index in colours:
            raise OchreError(
                f"label colour map {path} gives index {line.index} twice, on lines "
                f"{line_of[line.index]} and {line.number}"
            )
        colours[line.index] = line.colour
        line_of[line.index] = line.number
    return colours


def present_labels(labels: sitk.Image) -> list[int]:
    """The non-zero label values present in an Int64 label image, in ascending order."""
    # LabelStatistics, not LabelShapeStatistics, which also measures each label's shape and
    # is about ten times slower.
    statistics = sitk.LabelStatisticsImageFilter()
    statistics.Execute(labels, labels)
    return sorted(int(v) for v in statistics.GetLabels() if v != 0)


def user_label_colours(
    labels: sitk.Image,
    opacity: float,
    colour_map: dict[int, RGB],
    present: list[int] | None = None,
) -> tuple[OverlayColours, list[int]]:
    """Colour an Int64 label image from a user colour map.

    Label 0 and labels the map doesn't list are transparent. Also returns the non-zero label
    values present but missing from the map. present, when given, names the labels to
    report (those of the image before resampling); it must include every label in labels.
    """
    if present is None:
        present = present_labels(labels)
    missing = [v for v in present if v not in colour_map]

    # ChangeLabel leaves values it isn't given unchanged, so every present label is mapped,
    # unlisted ones to black (they are transparent anyway). Label 0 is already 0.
    def channel(level_of: Callable[[int], int]) -> sitk.Image:
        return sitk.ChangeLabel(labels, {v: level_of(v) for v in present})

    channels = [
        channel(lambda v, i=i: colour_map[v][i] if v in colour_map else 0) for i in range(3)
    ]
    drawn = channel(lambda v: 1 if v in colour_map else 0)
    return OverlayColours.from_8bit(channels, _alpha(drawn, opacity)), missing


def label_colours(
    labels: sitk.Image,
    opacity: float,
    colour_map: str | None,
    cycle: bool = False,
    present: list[int] | None = None,
) -> tuple[OverlayColours, list[int]]:
    """Colour a label overlay: with ITK-SNAP's default label colours when colour_map is None;
    as a keyed label colour map when colour_map names an existing label file; otherwise
    with the named cyclic label colour map. With cycle, colour_map must be a label file, read
    as a cyclic label colour map in line order.

    Also returns the non-zero label values present but missing from a label file
    (drawn transparent); always empty for a named colour map. present, when given, names
    the labels to report instead of those in labels (see user_label_colours).
    """
    is_file = colour_map is not None and Path(colour_map).is_file()
    if cycle:
        if not is_file:
            raise OchreError(
                f"--cycle needs --cmap to name an existing label file, got {colour_map!r}"
            )
        colours = cyclic_label_colour_map(colour_map, read_label_file(colour_map))
        return cyclic_label_colours(labels, opacity, colours), []
    if is_file:
        colours = keyed_label_colour_map(colour_map, read_label_file(colour_map))
        return user_label_colours(labels, opacity, colours, present)
    colours = named_label_colour_map("itksnap" if colour_map is None else colour_map)
    return cyclic_label_colours(labels, opacity, colours), []


def _alpha(shown: sitk.Image, opacity: float) -> sitk.Image:
    """Float32 alpha: opacity where shown is non-zero, 0 elsewhere."""
    return sitk.Cast(shown != 0, sitk.sitkFloat32) * opacity


# Suggested in --help and in the error for an unknown name; any matplotlib name works.
SUGGESTED_INTENSITY_COLOUR_MAPS = ("hot", "autumn", "winter", "cool", "viridis")


# Every intensity colour map is sampled into a table this long (ADR 0002). It matches
# matplotlib's own table size, so matplotlib maps lose nothing.
TABLE_SIZE = 256


def intensity_colours(
    values: sitk.Image, opacity: float, colour_map: str, reverse: bool = False
) -> OverlayColours:
    """Colour an intensity overlay with colour_map: a colour-stop file when it names an
    existing file, otherwise a matplotlib colour map name.

    Voxels with value 0 (or NaN) are transparent. Non-zero values map linearly from the lowest
    non-zero value (colour map position 0) to the highest (position 1); a single non-zero
    value takes position 1. With reverse, the colour map runs from position 1 to 0 instead.
    """
    table = _intensity_colour_table(colour_map)
    if reverse:
        table = table[::-1]
    values = sitk.Cast(values, sitk.sitkFloat32)
    shown = (values != 0) & (values == values)  # NaN != NaN
    position = _position(values, shown)
    # Table entry floor(position * TABLE_SIZE), position 1 taking the last entry: the same
    # lookup matplotlib makes, so matplotlib maps give matplotlib's own colours.
    index = sitk.Cast(
        sitk.Clamp(position * float(TABLE_SIZE), upperBound=TABLE_SIZE - 1), sitk.sitkUInt16
    )
    # LabelToRGB is meant for labels, but it is the one SimpleITK filter that colours voxels
    # from a custom table: index i gets entry i % TABLE_SIZE. Background -1 matches no index.
    to_rgb = sitk.LabelToRGBImageFilter()
    to_rgb.SetColormap([int(level) for level in np.rint(table * 255).ravel()])
    to_rgb.SetBackgroundValue(-1)
    return OverlayColours.from_rgb(to_rgb.Execute(index), _alpha(shown, opacity))


def _position(values: sitk.Image, shown: sitk.Image) -> sitk.Image:
    """Colour map positions from 0 (lowest shown value) to 1 (highest), 0 where not shown."""
    statistics = sitk.LabelStatisticsImageFilter()
    statistics.Execute(values, shown)
    if statistics.HasLabel(1) and statistics.GetMaximum(1) > statistics.GetMinimum(1):
        low, high = statistics.GetMinimum(1), statistics.GetMaximum(1)
        position = sitk.Clamp(sitk.Divide(values - low, high - low), lowerBound=0, upperBound=1)
    else:
        position = sitk.Cast(shown, sitk.sitkFloat32)  # one shown value: position 1
    return sitk.Mask(position, shown)


def _intensity_colour_table(colour_map: str) -> np.ndarray:
    """The colour map sampled at TABLE_SIZE evenly spaced positions from 0 to 1, shape
    (TABLE_SIZE, 3). For a matplotlib map this is exactly its own table; colour stops are
    sampled the way matplotlib samples a LinearSegmentedColormap."""
    positions = np.linspace(0.0, 1.0, TABLE_SIZE)
    if Path(colour_map).is_file():
        stop_positions, stop_colours = read_colour_stop_file(colour_map)
        channels = [np.interp(positions, stop_positions, channel) for channel in stop_colours.T]
        return np.stack(channels, axis=-1)

    # Imported here so runs with a colour-stop file don't pay for matplotlib. Only colour
    # data is used: no pyplot, so no display or backend is needed.
    import matplotlib

    if colour_map not in matplotlib.colormaps:
        raise OchreError(
            f"colour map {colour_map!r} for an intensity overlay is neither an existing "
            "colour-stop file nor a matplotlib colour map name; use a name such as "
            f"{', '.join(SUGGESTED_INTENSITY_COLOUR_MAPS)}"
        )
    return matplotlib.colormaps[colour_map](positions)[:, :3]


def read_colour_stop_file(path: str) -> tuple[np.ndarray, np.ndarray]:
    """Read a colour-stop file into stop positions, shape (n,), and colours, shape (n, 3).

    One stop per line, all four values from 0 to 1; positions strictly increasing from 0 to 1.
    "#" lines and blank lines are ignored.
    """

    def fail(problem: str) -> OchreError:
        return OchreError(f"colour-stop file {path} {problem}")

    stops = []
    for number, line in _data_lines(path, "colour-stop file"):
        try:
            stop = [float(field) for field in line.split()]
        except ValueError:
            stop = []
        if len(stop) != 4:
            raise fail(f"line {number} is not a colour stop: expected position R G B")
        if not all(0 <= value <= 1 for value in stop):
            raise fail(f"line {number} has a value outside 0 to 1")
        if stops and stop[0] <= stops[-1][0]:
            raise fail(f"line {number} has a position not above the one before")
        stops.append(stop)
    if not stops or stops[0][0] != 0 or stops[-1][0] != 1:
        raise fail("must have stops at positions 0 and 1")
    table = np.array(stops)
    return table[:, 0], table[:, 1:]


def _data_lines(path: str, kind: str) -> list[tuple[int, str]]:
    """The (line number, text) of each line of a colour map file that isn't blank or a "#"
    comment, failing naming the file and its kind when it can't be read."""
    try:
        # Latin-1 decodes any bytes: ITK-SNAP writes label names in whatever encoding the
        # system used, and elsewhere a stray byte is reported as a bad line, not a crash.
        lines = Path(path).read_text(encoding="latin-1").splitlines()
    except FileNotFoundError:
        raise OchreError(f"{kind} {path} does not exist") from None
    except OSError as error:
        raise OchreError(f"{kind} {path} cannot be read: {error.strerror}") from None
    return [
        (number, line)
        for number, line in enumerate(lines, start=1)
        if line.strip() and not line.lstrip().startswith("#")
    ]
