"""Label overlays coloured with ggsci's fixed-list palettes as cyclic label colour maps."""

import numpy as np
import pytest

from conftest import rgb, voxels
from ochre3d.cli import main
from ochre3d.ggsci_palettes import GGSCI_PALETTES
from test_overlay_errors import assert_fails

# Base voxels in flat order: 0, 100, 200, 0, ... drawn with the default window 0..200 as
# grey 0, 128, 255.
BASE = [0, 100, 200, 0, 0, 0, 0, 0]

# Variants and colour counts of ggsci 5.2.0's fixed-list families (py-ggsci 2.2.1).
EXPECTED_COUNTS = {
    "npg": {"nrc": 10},
    "aaas": {"default": 10},
    "nejm": {"default": 8},
    "lancet": {"lanonc": 9},
    "jama": {"default": 7},
    "bmj": {"default": 9},
    "jco": {"default": 10},
    "ucscgb": {"default": 26},
    "d3": {"category10": 10, "category20": 20, "category20b": 20, "category20c": 20},
    "observable": {"observable10": 10},
    "primer": {"mark17": 17},
    "atlassian": {"categorical8": 8},
    "igv": {"default": 51, "alternating": 2},
    "locuszoom": {"default": 7},
    "uchicago": {"default": 9, "light": 9, "dark": 9},
    "cosmic": {"hallmarks_dark": 10, "hallmarks_light": 10, "signature_substitutions": 6},
    "simpsons": {"springfield": 16},
    "futurama": {"planetexpress": 12},
    "rickandmorty": {"schwifty": 12},
    "startrek": {"uniform": 7},
    "tron": {"legacy": 7},
    "frontiers": {"default": 10},
    "flatui": {"default": 10, "flattastic": 12, "aussie": 10},
}


def run(image_file, tmp_path, labels, *options):
    base = image_file("base.nii.gz", voxels(BASE))
    seg = image_file("seg.nii.gz", voxels(labels, dtype=np.uint16))
    out = tmp_path / "out.nii.gz"
    assert main([base, "--label", seg, *options, "-o", str(out)]) == 0
    return rgb(out).reshape(-1, 3).tolist()


def test_the_copied_palettes_have_the_expected_variants_and_colour_counts():
    counts = {
        family: {variant: len(colours) for variant, colours in variants.items()}
        for family, variants in GGSCI_PALETTES.items()
    }
    assert counts == EXPECTED_COUNTS


def test_npg_colours_labels_in_order_and_cycles(image_file, tmp_path):
    colours = run(image_file, tmp_path, [1, 0, 2, 10, 11, 0, 0, 0], "--cmap", "npg")
    assert colours[0] == [230, 75, 53]  # label 1: #E64B35
    assert colours[2] == [77, 187, 213]  # label 2: #4DBBD5
    assert colours[3] == [176, 156, 133]  # label 10, last: #B09C85
    assert colours[4] == [230, 75, 53]  # label 11 wraps to label 1


def test_bare_and_full_names_of_a_single_variant_family_agree(image_file, tmp_path):
    labels = [1, 2, 3, 4, 5, 6, 7, 0]
    assert run(image_file, tmp_path, labels, "--cmap", "npg") == run(
        image_file, tmp_path, labels, "--cmap", "npg_nrc"
    )


@pytest.mark.parametrize(
    ("name", "label", "expected"),
    [
        ("lancet", 2, [237, 0, 0]),  # #ED0000
        ("d3_category20", 20, [158, 218, 229]),  # last entry: #9EDAE5
        ("uchicago_dark", 1, [128, 0, 0]),  # #800000
        ("cosmic_signature_substitutions", 7, None),  # wraps: same as label 1
    ],
)
def test_ggsci_names_colour_labels(image_file, tmp_path, name, label, expected):
    colours = run(image_file, tmp_path, [1, label, 0, 0, 0, 0, 0, 0], "--cmap", name)
    assert colours[1] == (colours[0] if expected is None else expected)


@pytest.fixture
def base(image_file):
    return image_file("base.nii.gz", voxels(BASE))


@pytest.fixture
def seg(image_file):
    return image_file("seg.nii.gz", voxels([1, 0, 0, 0, 0, 0, 0, 0], dtype=np.uint8))


@pytest.fixture
def out(tmp_path):
    return tmp_path / "out.nii.gz"


@pytest.mark.parametrize("name", ["d3", "uchicago", "material", "gsea", "npg_default"])
def test_multi_variant_bare_names_and_left_out_palettes_are_unknown(base, seg, out, capsys, name):
    argv = [base, "--label", seg, "--cmap", name, "-o", str(out)]
    assert_fails(capsys, argv, out, repr(name), "npg", "d3_category10", "family_variant")


def test_help_lists_the_ggsci_names(capsys):
    assert main(["--help"]) == 0
    text = " ".join(capsys.readouterr().out.split())
    assert "ggsci" in text
    for name in ["npg", "lancet", "simpsons", "d3_category20", "uchicago_dark", "flatui_aussie"]:
        assert name in text
    assert "family_variant" in text
