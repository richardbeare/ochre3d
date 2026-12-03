"""Label overlays coloured from a named cyclic label colour map: itksnap or a matplotlib
qualitative palette."""

import subprocess
import sys

import numpy as np
import pytest

from conftest import rgb, voxels
from ochre3d.cli import main

# Base voxels in flat order: 0, 100, 200, 0, ... drawn with the default window 0..200 as
# grey 0, 128, 255.
BASE = [0, 100, 200, 0, 0, 0, 0, 0]

QUALITATIVE = [
    "tab10",
    "tab20",
    "tab20b",
    "tab20c",
    "Set1",
    "Set2",
    "Set3",
    "Pastel1",
    "Pastel2",
    "Paired",
    "Accent",
    "Dark2",
]


def run(image_file, tmp_path, labels, *options):
    base = image_file("base.nii.gz", voxels(BASE))
    seg = image_file("seg.nii.gz", voxels(labels, dtype=np.uint16))
    out = tmp_path / "out.nii.gz"
    assert main([base, "--label", seg, *options, "-o", str(out)]) == 0
    return rgb(out).reshape(-1, 3).tolist()


def test_itksnap_names_the_default_label_colours(image_file, tmp_path):
    labels = [1, 2, 0, 130, 131, 7, 0, 0]
    assert run(image_file, tmp_path, labels, "--cmap", "itksnap") == run(
        image_file, tmp_path, labels
    )


def test_tab10_colours_labels_in_order_and_cycles(image_file, tmp_path):
    colours = run(image_file, tmp_path, [1, 0, 2, 10, 11, 21, 0, 0], "--cmap", "tab10")
    assert colours[0] == [31, 119, 180]  # label 1: #1f77b4
    assert colours[1] == [128, 128, 128]  # label 0: base shows through
    assert colours[2] == [255, 127, 14]  # label 2: #ff7f0e
    assert colours[3] == [23, 190, 207]  # label 10, last entry: #17becf
    assert colours[4] == [31, 119, 180]  # label 11 wraps to label 1
    assert colours[5] == [31, 119, 180]  # label 21 wraps twice


@pytest.mark.parametrize("name", QUALITATIVE)
def test_every_matplotlib_qualitative_palette_is_a_cyclic_colour_map(image_file, tmp_path, name):
    import matplotlib

    palette = matplotlib.colormaps[name].colors
    n = len(palette)
    colours = run(image_file, tmp_path, [1, 0, 0, n, n + 1, 0, 0, 0], "--cmap", name)
    first = [round(level * 255) for level in palette[0][:3]]
    last = [round(level * 255) for level in palette[-1][:3]]
    assert colours[0] == first
    assert colours[3] == last
    assert colours[4] == first


def test_named_colour_map_takes_opacity(image_file, tmp_path):
    colours = run(
        image_file, tmp_path, [0, 1, 0, 0, 0, 0, 0, 0], "--cmap", "Set1", "--opacity", "0.5"
    )
    # Set1's first colour #e41a1c at 0.5 over grey 128/255.
    assert colours[1] == [178, 77, 78]


def test_an_existing_file_wins_over_a_name(image_file, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "tab10").write_text('    1    10   20   30        1  1  1    "Mine"\n')
    colours = run(image_file, tmp_path, [1, 0, 0, 0, 0, 0, 0, 0], "--cmap", "tab10")
    assert colours[0] == [10, 20, 30]


@pytest.mark.parametrize(("cmap", "imported"), [(None, False), ("itksnap", False), ("tab10", True)])
def test_matplotlib_is_imported_only_for_a_matplotlib_name(image_file, tmp_path, cmap, imported):
    # A fresh interpreter: this test session has already imported matplotlib.
    base = image_file("base.nii.gz", voxels(BASE))
    seg = image_file("seg.nii.gz", voxels([1, 0, 0, 0, 0, 0, 0, 0], dtype=np.uint8))
    argv = [base, "--label", seg, *([] if cmap is None else ["--cmap", cmap])]
    argv += ["-o", str(tmp_path / "out.nii.gz")]
    script = (
        "import sys; from ochre3d.cli import main; "
        f"assert main({argv!r}) == 0; print('matplotlib' in sys.modules)"
    )
    result = subprocess.run(
        [sys.executable, "-c", script], capture_output=True, text=True, check=True
    )
    assert result.stdout.strip() == str(imported)


def test_recorded_matplotlib_colour_counts_match_matplotlib():
    import matplotlib

    from ochre3d.colour_maps import MATPLOTLIB_LABEL_COLOUR_MAPS

    assert list(MATPLOTLIB_LABEL_COLOUR_MAPS) == QUALITATIVE
    for name, count in MATPLOTLIB_LABEL_COLOUR_MAPS.items():
        assert count == len(matplotlib.colormaps[name].colors), name


def test_help_does_not_import_matplotlib():
    script = (
        "import sys, contextlib, io; from ochre3d.cli import main\n"
        "with contextlib.redirect_stdout(io.StringIO()): assert main(['--help']) == 0\n"
        "print('matplotlib' in sys.modules)"
    )
    result = subprocess.run(
        [sys.executable, "-c", script], capture_output=True, text=True, check=True
    )
    assert result.stdout.strip() == "False"
