"""Overlay errors: bad overlay images, grid mismatches and misplaced or repeated options."""

import numpy as np
import pytest
import SimpleITK as sitk

from conftest import voxels
from ochre3d.cli import main


@pytest.fixture
def base(image_file):
    return image_file("base.nii.gz", voxels([0, 100, 200, 0, 0, 0, 0, 0]))


@pytest.fixture
def seg(image_file):
    return image_file("seg.nii.gz", voxels([1, 0, 0, 0, 0, 0, 0, 0], dtype=np.uint8))


@pytest.fixture
def out(tmp_path):
    return tmp_path / "out.nii.gz"


def assert_fails(capsys, argv, out, *expected_fragments):
    status = main(argv)
    stderr = capsys.readouterr().err
    assert status != 0
    assert len(stderr.strip().splitlines()) == 1, stderr
    assert stderr.startswith("ochre3d: error: ")
    for fragment in expected_fragments:
        assert fragment in stderr
    assert not out.exists()


def test_label_image_with_fractional_values_is_rejected_naming_it(image_file, base, out, capsys):
    seg = image_file("seg.nii.gz", voxels([1, 0.5, 0, 0, 0, 0, 0, 0]))
    assert_fails(capsys, [base, "--label", seg, "-o", str(out)], out, seg, "whole-number")


def test_label_image_with_nan_is_rejected_naming_it(image_file, base, out, capsys):
    seg = image_file("seg.mha", voxels([1, np.nan, 0, 0, 0, 0, 0, 0]))
    assert_fails(capsys, [base, "--label", seg, "-o", str(out)], out, seg, "whole-number")


@pytest.mark.parametrize(
    "grid, property_name",
    [
        ({"shape": (2, 2, 3)}, "size"),
        ({"spacing": (1.0, 1.0, 1.1)}, "spacing"),
        ({"origin": (0.0, 0.5, 0.0)}, "origin"),
        ({"direction": (-1.0, 0.0, 0.0, 0.0, -1.0, 0.0, 0.0, 0.0, 1.0)}, "direction"),
    ],
)
def test_overlay_off_the_base_image_grid_is_rejected_naming_file_and_property(
    image_file, base, out, capsys, grid, property_name
):
    shape = grid.pop("shape", (2, 2, 2))
    seg = image_file("seg.nii.gz", np.zeros(shape, np.uint8), **grid)
    assert_fails(capsys, [base, "--label", seg, "-o", str(out)], out, seg, property_name)


def test_overlay_grid_within_tolerance_is_accepted(image_file, base, out):
    seg = image_file(
        "seg.nii.gz",
        voxels([1, 0, 0, 0, 0, 0, 0, 0], dtype=np.uint8),
        spacing=(1.0, 1.0, 1.0000001),
        origin=(0.0, 0.0000001, 0.0),
    )
    assert main([base, "--label", seg, "-o", str(out)]) == 0


def test_missing_overlay_is_rejected_naming_it(tmp_path, base, out, capsys):
    missing = str(tmp_path / "missing.nii.gz")
    assert_fails(capsys, [base, "--label", missing, "-o", str(out)], out, missing)


def test_unreadable_overlay_is_rejected_naming_it(tmp_path, base, out, capsys):
    garbage = tmp_path / "garbage.nii.gz"
    garbage.write_bytes(b"not an image")
    assert_fails(capsys, [base, "--label", str(garbage), "-o", str(out)], out, str(garbage))


@pytest.mark.parametrize(
    "image",
    [
        pytest.param(sitk.Image(2, 2, sitk.sitkUInt8), id="2D"),
        pytest.param(sitk.Image([2, 2, 2], sitk.sitkVectorUInt8, 3), id="RGB"),
    ],
)
def test_overlay_must_be_single_component_3d(tmp_path, base, out, capsys, image):
    seg = str(tmp_path / "bad.nii.gz")
    sitk.WriteImage(image, seg)
    assert_fails(capsys, [base, "--label", seg, "-o", str(out)], out, seg)


def test_overlay_option_before_any_overlay_is_an_error(base, seg, out, capsys):
    argv = [base, "--opacity", "0.5", "--label", seg, "-o", str(out)]
    assert_fails(capsys, argv, out, "--opacity")


def test_window_after_an_overlay_is_an_error(base, seg, out, capsys):
    argv = [base, "--label", seg, "--window", "0", "100", "-o", str(out)]
    assert_fails(capsys, argv, out, "--window")


def test_same_option_twice_for_one_overlay_is_an_error(base, seg, out, capsys):
    argv = [base, "--label", seg, "--opacity", "0.5", "--opacity", "0.6", "-o", str(out)]
    assert_fails(capsys, argv, out, "--opacity", "more than once")


def test_same_option_on_different_overlays_is_fine(base, seg, out):
    argv = [base, "--label", seg, "--opacity", "0.5", "--label", seg, "--opacity", "0.6"]
    assert main([*argv, "-o", str(out)]) == 0


@pytest.mark.parametrize("opacity", ["-0.1", "1.5", "x"])
def test_opacity_must_be_a_number_from_0_to_1(base, seg, out, capsys, opacity):
    argv = [base, "--label", seg, "--opacity", opacity, "-o", str(out)]
    assert_fails(capsys, argv, out, "--opacity")


def test_label_without_a_path_is_an_error(base, out, capsys):
    assert_fails(capsys, [base, "-o", str(out), "--label"], out, "--label")


def test_help_describes_label_opacity_and_the_ordering_rule(capsys):
    assert main(["--help"]) == 0
    text = capsys.readouterr().out
    assert "--label PATH" in text
    assert "--opacity A" in text
    assert "apply to the overlay just before them" in text
    assert "before the first overlay" in text


@pytest.mark.parametrize(
    "values, dtype",
    [
        pytest.param([1, -1, 0, 0, 0, 0, 0, 0], np.int16, id="negative-int"),
        pytest.param([1, -2.0, 0, 0, 0, 0, 0, 0], np.float32, id="negative-float"),
        pytest.param([1, 1e20, 0, 0, 0, 0, 0, 0], np.float32, id="beyond-int64"),
        pytest.param([1, 2**63, 0, 0, 0, 0, 0, 0], np.uint64, id="uint64-beyond-int64"),
    ],
)
def test_label_values_must_be_non_negative_and_in_range(
    image_file, base, out, capsys, values, dtype
):
    seg = image_file("seg.nrrd", voxels(values, dtype=dtype))
    assert_fails(capsys, [base, "--label", seg, "-o", str(out)], out, seg)


@pytest.mark.parametrize("option", ["--label", "-o"])
def test_option_missing_its_value_does_not_swallow_the_next_option(base, out, capsys, option):
    argv = [base, "--label", "x.nii.gz", "-o", str(out)]
    argv[argv.index(option) + 1] = "--opacity"
    assert_fails(capsys, [*argv, "0.5"], out, f"{option} needs")


LABEL_COLOUR_MAP_NAMES = ["itksnap", "tab10", "tab20", "Set1", "Paired", "Dark2"]


def test_missing_label_colour_map_is_an_unknown_name_listing_the_names(
    tmp_path, base, seg, out, capsys
):
    missing = str(tmp_path / "missing.txt")
    argv = [base, "--label", seg, "--cmap", missing, "-o", str(out)]
    assert_fails(capsys, argv, out, missing, *LABEL_COLOUR_MAP_NAMES)


@pytest.mark.parametrize("name", ["tab11", "viridis", "hot"])
def test_unknown_or_non_qualitative_label_colour_map_name_is_rejected_listing_the_names(
    base, seg, out, capsys, name
):
    argv = [base, "--label", seg, "--cmap", name, "-o", str(out)]
    assert_fails(capsys, argv, out, repr(name), *LABEL_COLOUR_MAP_NAMES)


@pytest.mark.parametrize(
    "line",
    [
        pytest.param("    1   255    0\n", id="too-few-columns"),
        pytest.param('    1   red    0    0        1  1  1    "x"\n', id="not-a-number"),
        pytest.param('    1   256    0    0        1  1  1    "x"\n', id="colour-above-255"),
        pytest.param("    1   255    0    0        1  1  1    no-quotes\n", id="unquoted-name"),
    ],
)
def test_unparseable_label_colour_map_line_is_rejected_naming_the_file(
    tmp_path, base, seg, out, capsys, line
):
    cmap = tmp_path / "labels.txt"
    cmap.write_text("# comment\n" + line)
    argv = [base, "--label", seg, "--cmap", str(cmap), "-o", str(out)]
    assert_fails(capsys, argv, out, str(cmap), "line 2")


ITKSNAP_LINE = '    1   255    0    0        1  1  1    "Red"\n'
FREESURFER_LINE = "1   Red   255 0 0 0\n"


@pytest.mark.parametrize(
    "lines",
    [
        pytest.param([ITKSNAP_LINE, "2   Green   0 255 0 0\n"], id="itk-snap-then-freesurfer"),
        pytest.param([FREESURFER_LINE, ITKSNAP_LINE], id="freesurfer-then-itk-snap"),
    ],
)
def test_label_file_mixing_formats_is_rejected_naming_the_line_and_both_layouts(
    tmp_path, base, seg, out, capsys, lines
):
    cmap = tmp_path / "labels.txt"
    cmap.write_text("# comment\n" + "".join(lines))
    argv = [base, "--label", seg, "--cmap", str(cmap), "-o", str(out)]
    assert_fails(capsys, argv, out, str(cmap), "line 3", "ITK-SNAP", "FreeSurfer")


@pytest.mark.parametrize(
    "line",
    [
        pytest.param("1   Red   256 0 0 0\n", id="colour-above-255"),
        pytest.param("1   Red   255 0 0\n", id="too-few-columns"),
        pytest.param("1   Red   255 0 0 0 7\n", id="too-many-columns"),
        pytest.param("1   Red   255 x 0 0\n", id="not-a-number"),
    ],
)
def test_unparseable_freesurfer_line_is_rejected_naming_the_file(
    tmp_path, base, seg, out, capsys, line
):
    cmap = tmp_path / "lut.txt"
    cmap.write_text("# comment\n" + line)
    argv = [base, "--label", seg, "--cmap", str(cmap), "-o", str(out)]
    assert_fails(capsys, argv, out, str(cmap), "line 2")


@pytest.mark.parametrize(
    "lines",
    [
        pytest.param(
            [ITKSNAP_LINE, '    1     0  255    0        1  1  1    "Green"\n'], id="itk-snap"
        ),
        pytest.param([FREESURFER_LINE, "1   Green   0 255 0 0\n"], id="freesurfer"),
    ],
)
def test_label_file_repeating_an_index_is_rejected_naming_both_lines(
    tmp_path, base, seg, out, capsys, lines
):
    cmap = tmp_path / "labels.txt"
    cmap.write_text("# comment\n" + "".join(lines))
    argv = [base, "--label", seg, "--cmap", str(cmap), "-o", str(out)]
    assert_fails(capsys, argv, out, str(cmap), "index 1", "lines 2 and 3")


def test_cmap_before_any_overlay_is_an_error(base, seg, out, capsys):
    argv = [base, "--cmap", "labels.txt", "--label", seg, "-o", str(out)]
    assert_fails(capsys, argv, out, "--cmap")


def test_cmap_twice_for_one_overlay_is_an_error(base, seg, out, capsys):
    argv = [base, "--label", seg, "--cmap", "a.txt", "--cmap", "b.txt", "-o", str(out)]
    assert_fails(capsys, argv, out, "--cmap", "more than once")


def test_help_describes_cmap_for_label_overlays(capsys):
    assert main(["--help"]) == 0
    text = capsys.readouterr().out
    assert "--cmap CMAP" in text
    assert "ITK-SNAP label description file" in text
    assert "FreeSurfer colour table" in text
    for name in LABEL_COLOUR_MAP_NAMES:
        assert name in text


@pytest.fixture
def zstat(image_file):
    return image_file("zstat.nii.gz", voxels([1.5, 0, 0, 0, 0, 0, 0, 0]))


def test_unknown_intensity_colour_map_lists_the_suggested_names(base, zstat, out, capsys):
    argv = [base, "--intensity", zstat, "--cmap", "hott", "-o", str(out)]
    assert_fails(capsys, argv, out, "hott", "hot", "autumn", "winter", "cool", "viridis")


def test_intensity_overlay_off_the_base_image_grid_is_rejected(image_file, base, out, capsys):
    zstat = image_file("zstat.nii.gz", np.zeros((2, 2, 2), np.float32), origin=(1.0, 0.0, 0.0))
    argv = [base, "--intensity", zstat, "-o", str(out)]
    assert_fails(capsys, argv, out, zstat, "intensity overlay", "origin")


def test_missing_intensity_overlay_is_rejected_naming_it(tmp_path, base, out, capsys):
    missing = str(tmp_path / "missing.nii.gz")
    assert_fails(capsys, [base, "--intensity", missing, "-o", str(out)], out, missing)


def test_intensity_overlay_must_be_single_component_3d(tmp_path, base, out, capsys):
    zstat = str(tmp_path / "rgb.nii.gz")
    sitk.WriteImage(sitk.Image([2, 2, 2], sitk.sitkVectorFloat32, 3), zstat)
    assert_fails(capsys, [base, "--intensity", zstat, "-o", str(out)], out, zstat)


def test_intensity_overlay_options_follow_the_same_rules(base, zstat, out, capsys):
    argv = [base, "--intensity", zstat, "--opacity", "0.5", "--opacity", "0.5", "-o", str(out)]
    assert_fails(capsys, argv, out, "--opacity", "more than once")


def test_help_describes_intensity_overlays_and_suggested_colour_maps(capsys):
    assert main(["--help"]) == 0
    text = capsys.readouterr().out
    assert "--intensity PATH" in text
    assert "matplotlib colour map name" in text
    for name in ("hot", "autumn", "winter", "cool", "viridis"):
        assert name in text


@pytest.mark.parametrize(
    "text, problem",
    [
        pytest.param("0 0 0 0\n0.5 1 1 1\n0.5 1 0 0\n1 1 1 1\n", "not above", id="repeated"),
        pytest.param("0 0 0 0\n0.7 1 1 1\n0.3 1 0 0\n1 1 1 1\n", "not above", id="decreasing"),
        pytest.param("0.1 0 0 0\n1 1 1 1\n", "0 and 1", id="no-stop-at-0"),
        pytest.param("0 0 0 0\n0.9 1 1 1\n", "0 and 1", id="no-stop-at-1"),
        pytest.param("0 0 0 0\n", "0 and 1", id="single-stop"),
        pytest.param("# only comments\n", "0 and 1", id="no-stops"),
        pytest.param("0 0 0 0\n1 1 1.5 1\n", "outside 0 to 1", id="colour-above-1"),
        pytest.param("0 0 -0.1 0\n1 1 1 1\n", "outside 0 to 1", id="negative-colour"),
        pytest.param("0 0 0 0\n1.2 1 1 1\n", "outside 0 to 1", id="position-above-1"),
        pytest.param("0 0 0 0\n1 255 255 255\n", "outside 0 to 1", id="0-255-colours"),
        pytest.param("0 0 0\n1 1 1 1\n", "line 1", id="too-few-values"),
        pytest.param("0 0 0 0 0\n1 1 1 1\n", "line 1", id="too-many-values"),
        pytest.param("0 black\n1 1 1 1\n", "line 1", id="not-numbers"),
        pytest.param("0 0 0 nan\n1 1 1 1\n", "line 1", id="nan"),
    ],
)
def test_bad_colour_stop_file_is_rejected_naming_it(
    tmp_path, base, zstat, out, capsys, text, problem
):
    stops = tmp_path / "stops.txt"
    stops.write_text(text)
    argv = [base, "--intensity", zstat, "--cmap", str(stops), "-o", str(out)]
    assert_fails(capsys, argv, out, str(stops), problem)


def test_cmap_naming_neither_a_file_nor_a_matplotlib_map_is_rejected(base, zstat, out, capsys):
    argv = [base, "--intensity", zstat, "--cmap", "no/such/stops.txt", "-o", str(out)]
    assert_fails(capsys, argv, out, "no/such/stops.txt", "colour-stop file", "hot")


def test_help_describes_colour_stop_files(capsys):
    assert main(["--help"]) == 0
    text = capsys.readouterr().out
    assert "colour-stop file" in text
    assert "position R G B" in text


@pytest.fixture
def clip_mask(image_file):
    return image_file("clip_mask.nii.gz", voxels([1, 0, 0, 0, 0, 0, 0, 0], dtype=np.uint8))


def test_clip_mask_with_fractional_values_is_rejected_naming_it(image_file, base, seg, out, capsys):
    clip_mask = image_file("clip_mask.nii.gz", voxels([1, 0.5, 0, 0, 0, 0, 0, 0]))
    argv = [base, "--label", seg, "--clip", clip_mask, "-o", str(out)]
    assert_fails(capsys, argv, out, clip_mask, "clip mask", "whole-number")


def test_clip_mask_off_the_base_image_grid_is_rejected_naming_it(
    image_file, base, seg, out, capsys
):
    clip_mask = image_file(
        "clip_mask.nii.gz", np.zeros((2, 2, 2), np.uint8), spacing=(2.0, 1.0, 1.0)
    )
    argv = [base, "--label", seg, "--clip", clip_mask, "-o", str(out)]
    assert_fails(capsys, argv, out, clip_mask, "clip mask", "spacing")


def test_missing_clip_mask_is_rejected_naming_it(tmp_path, base, seg, out, capsys):
    missing = str(tmp_path / "missing.nii.gz")
    assert_fails(capsys, [base, "--label", seg, "--clip", missing, "-o", str(out)], out, missing)


def test_clip_mask_must_be_single_component_3d(tmp_path, base, seg, out, capsys):
    clip_mask = str(tmp_path / "clip_mask_2d.nii.gz")
    sitk.WriteImage(sitk.Image(2, 2, sitk.sitkUInt8), clip_mask)
    assert_fails(
        capsys, [base, "--label", seg, "--clip", clip_mask, "-o", str(out)], out, clip_mask
    )


@pytest.mark.parametrize(
    "clip_options, fragment",
    [
        pytest.param(["--clip-mode", "outside"], "--clip-mode", id="mode"),
        pytest.param(["--clip-labels", "3"], "--clip-labels", id="labels"),
    ],
)
def test_clip_options_without_clip_are_an_error(base, seg, out, capsys, clip_options, fragment):
    argv = [base, "--label", seg, *clip_options, "-o", str(out)]
    assert_fails(capsys, argv, out, fragment, "--clip")


def test_clip_options_need_clip_on_their_own_overlay(base, seg, clip_mask, out, capsys):
    argv = [base, "--label", seg, "--clip", clip_mask, "--label", seg, "--clip-mode", "outside"]
    assert_fails(capsys, [*argv, "-o", str(out)], out, "--clip-mode", "needs --clip")


def test_clip_twice_for_one_overlay_is_an_error(base, seg, clip_mask, out, capsys):
    argv = [base, "--label", seg, "--clip", clip_mask, "--clip", clip_mask, "-o", str(out)]
    assert_fails(capsys, argv, out, "--clip", "more than once")


def test_clip_before_any_overlay_is_an_error(base, seg, clip_mask, out, capsys):
    argv = [base, "--clip", clip_mask, "--label", seg, "-o", str(out)]
    assert_fails(capsys, argv, out, "--clip")


def test_clip_mode_must_be_inside_or_outside(base, seg, clip_mask, out, capsys):
    argv = [base, "--label", seg, "--clip", clip_mask, "--clip-mode", "over", "-o", str(out)]
    assert_fails(capsys, argv, out, "--clip-mode", "inside or outside")


@pytest.mark.parametrize(
    "labels, fragment",
    [
        pytest.param(["1.5"], "whole numbers", id="fraction"),
        pytest.param([], "at least one", id="none"),
    ],
)
def test_clip_labels_must_be_one_or_more_whole_numbers(
    base, seg, clip_mask, out, capsys, labels, fragment
):
    argv = [base, "--label", seg, "--clip", clip_mask, "--clip-labels", *labels, "-o", str(out)]
    assert_fails(capsys, argv, out, "--clip-labels", fragment)


def test_help_describes_clipping_options(capsys):
    assert main(["--help"]) == 0
    text = capsys.readouterr().out
    assert "--clip PATH" in text
    assert "--clip-mode {inside,outside}" in text
    assert "--clip-labels V [V ...]" in text
    assert "never drawn" in text


def test_help_gives_each_label_colour_map_name_its_number_of_colours(capsys):
    assert main(["--help"]) == 0
    text = " ".join(capsys.readouterr().out.split())
    assert "ITK-SNAP's 130 default colours" in text
    for entry in ["tab10 (10)", "Set1 (9)", "Dark2 (8)", "npg (10)", "igv_default (51)"]:
        assert entry in text
    assert "igv_alternating (2)" in text
    assert "Number of colours in brackets" in text
    assert "labels n apart share a colour" in text
