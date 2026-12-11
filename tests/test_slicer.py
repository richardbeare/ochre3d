"""ochre3d-slicer: PNG slices of a colour volume."""

import numpy as np
import pytest
import SimpleITK as sitk

from ochre3d.slicer_cli import main

RAS_STORED = (-1.0, 0.0, 0.0, 0.0, -1.0, 0.0, 0.0, 0.0, 1.0)


@pytest.fixture
def colour_volume(tmp_path):
    """Write a colour volume whose voxel (i, j, k) is (50 i, 50 j, 50 k); return its path."""

    def write(size, spacing=(1.0, 1.0, 1.0), direction=None, name="vol.nii.gz"):
        i, j, k = np.meshgrid(*(np.arange(n) for n in size), indexing="ij")
        colours = np.stack([50 * i, 50 * j, 50 * k], axis=-1).astype(np.uint8)
        # numpy order is (k, j, i) for SimpleITK
        image = sitk.GetImageFromArray(colours.transpose(2, 1, 0, 3), isVector=True)
        image.SetSpacing(spacing)
        if direction is not None:
            image.SetDirection(direction)
        path = tmp_path / name
        sitk.WriteImage(image, str(path))
        return str(path)

    return write


def png(path):
    """The PNG at path as a (row, column, 3) array, checking it is 8-bit RGB."""
    image = sitk.ReadImage(str(path))
    assert image.GetPixelID() == sitk.sitkVectorUInt8
    assert image.GetNumberOfComponentsPerPixel() == 3
    return sitk.GetArrayFromImage(image)


def test_middle_axial_slice_has_anterior_at_top_and_patient_right_on_left(colour_volume, tmp_path):
    # Identity direction: voxel i runs towards the patient's left, j towards posterior.
    volume = colour_volume((4, 3, 5))
    out = tmp_path / "axial.png"

    assert main([volume, "-u", "-z", "0.5", str(out)]) == 0

    picture = png(out)
    assert picture.shape == (3, 4, 3)
    # floor(0.5 * 5) = slice 2, so blue is 100 everywhere.
    assert picture[0, 0].tolist() == [0, 0, 100]  # i = 0 (patient right), j = 0 (anterior)
    assert picture[0, 3].tolist() == [150, 0, 100]
    assert picture[2, 0].tolist() == [0, 100, 100]


def test_axial_slice_of_ras_stored_volume_is_flipped_into_radiological_convention(
    colour_volume, tmp_path
):
    # RAS-stored (as FSL writes): voxel i runs towards the patient's right, j anterior.
    volume = colour_volume((4, 3, 5), direction=RAS_STORED)
    out = tmp_path / "axial.png"

    assert main([volume, "-u", "-z", "0.5", str(out)]) == 0

    picture = png(out)
    assert picture.shape == (3, 4, 3)
    assert picture[0, 0].tolist() == [150, 100, 100]  # i = 3 (patient right), j = 2 (anterior)
    assert picture[2, 3].tolist() == [0, 0, 100]


def test_axial_slice_is_cut_across_whichever_voxel_axis_runs_inferior_to_superior(
    colour_volume, tmp_path
):
    # Voxel i runs posterior, j superior, k towards the patient's left.
    permuted = (0.0, 0.0, 1.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0)
    volume = colour_volume((4, 3, 5), direction=permuted)
    out = tmp_path / "axial.png"

    assert main([volume, "-u", "-z", "0.5", str(out)]) == 0

    picture = png(out)
    # j has 3 slices: floor(0.5 * 3) = 1. Rows run along i, columns along k.
    assert picture.shape == (4, 5, 3)
    assert picture[0, 0].tolist() == [0, 50, 0]
    assert picture[0, 4].tolist() == [0, 50, 200]
    assert picture[3, 0].tolist() == [150, 50, 0]


def test_slightly_oblique_volume_is_sliced_like_its_nearest_plain_orientation(
    colour_volume, tmp_path
):
    # RAS-stored, rotated 10 degrees about the inferior-superior axis.
    c, s = np.cos(np.radians(10)), np.sin(np.radians(10))
    oblique = (-c, s, 0.0, -s, -c, 0.0, 0.0, 0.0, 1.0)
    volume = colour_volume((4, 3, 5), direction=oblique)
    out = tmp_path / "axial.png"

    assert main([volume, "-u", "-z", "0.5", str(out)]) == 0

    picture = png(out)
    assert picture.shape == (3, 4, 3)
    assert picture[0, 0].tolist() == [150, 100, 100]
    assert picture[2, 3].tolist() == [0, 0, 100]


# Voxel k runs inferior, so display order (inferior to superior) is the reverse of k.
K_INFERIOR = (1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, -1.0)


@pytest.mark.parametrize(
    ("position", "k"),
    [("-1", 1), ("-4", 4), ("0.2", 1), ("0.99", 4), ("1", 4)],
)
def test_slice_position_counts_along_the_input_voxel_axis(colour_volume, tmp_path, position, k):
    volume = colour_volume((2, 2, 5), direction=K_INFERIOR)
    out = tmp_path / "axial.png"

    assert main([volume, "-u", "-z", position, str(out)]) == 0

    assert png(out)[0, 0].tolist() == [0, 0, 50 * k]


def assert_fails(capsys, *expected):
    """Assert the run printed one ochre3d-slicer error line containing each expected text."""
    err = capsys.readouterr().err
    assert err.startswith("ochre3d-slicer: error: "), err
    assert err.count("\n") == 1, err
    for text in expected:
        assert text in err, err


@pytest.mark.parametrize("position", ["0", "-0", "1.5", "-1.5", "half"])
def test_position_that_is_neither_a_fraction_nor_a_slice_number_is_an_error(
    colour_volume, tmp_path, capsys, position
):
    volume = colour_volume((2, 2, 5))
    out = tmp_path / "axial.png"

    assert main([volume, "-u", "-z", position, str(out)]) == 1

    assert_fails(capsys, "-z", position)
    assert not out.exists()


def test_slice_number_past_the_last_slice_is_an_error(colour_volume, tmp_path, capsys):
    volume = colour_volume((2, 2, 5))
    out = tmp_path / "axial.png"

    assert main([volume, "-u", "-z", "-5", str(out)]) == 1

    assert_fails(capsys, "-z", "slice 5", "4")
    assert not out.exists()


def test_slice_with_anisotropic_spacing_gets_square_pixels_at_the_smaller_spacing(
    colour_volume, tmp_path
):
    # i spacing 1 mm, j spacing 2 mm: each j voxel becomes two rows, linearly interpolated.
    volume = colour_volume((2, 4, 2), spacing=(1.0, 2.0, 3.0))
    out = tmp_path / "axial.png"

    assert main([volume, "-u", "-z", "0.5", str(out)]) == 0

    picture = png(out)
    assert picture.shape == (8, 2, 3)
    assert picture[:, 0, 0].tolist() == [0] * 8
    assert picture[:, 1, 0].tolist() == [50] * 8
    # Row centres sit a quarter and three quarters of the way through each j voxel.
    expected_green = [0, 12.5, 37.5, 62.5, 87.5, 112.5, 137.5, 150]
    assert np.abs(picture[:, 0, 1] - np.array(expected_green)).max() <= 1


def _write(tmp_path, array, is_vector, name="input.nrrd"):
    path = tmp_path / name
    sitk.WriteImage(sitk.GetImageFromArray(array, isVector=is_vector), str(path))
    return str(path)


@pytest.mark.parametrize(
    ("array", "is_vector"),
    [
        (np.zeros((2, 2, 2), np.uint8), False),  # scalar, e.g. an MRI
        (np.zeros((2, 2, 2, 4), np.uint8), True),  # RGBA
        (np.zeros((2, 2, 2, 3), np.float32), True),  # RGB but not 8-bit
        (np.zeros((2, 2, 3), np.uint8), True),  # a 2D RGB picture
        (np.zeros((2, 2, 2, 2), np.uint8), False),  # 4D
    ],
    ids=["scalar", "rgba", "float-rgb", "2d-rgb", "4d"],
)
def test_input_that_is_not_a_colour_volume_is_an_error(tmp_path, capsys, array, is_vector):
    path = _write(tmp_path, array, is_vector)
    out = tmp_path / "axial.png"

    assert main([path, "-u", "-z", "0.5", str(out)]) == 1

    assert_fails(capsys, path, "colour volume", "ochre3d")
    assert not out.exists()


def test_missing_input_is_an_error(tmp_path, capsys):
    missing = str(tmp_path / "missing.nii.gz")

    assert main([missing, "-u", "-z", "0.5", str(tmp_path / "axial.png")]) == 1

    assert_fails(capsys, missing, "does not exist")


def test_input_that_is_not_an_image_is_an_error(tmp_path, capsys):
    text = tmp_path / "notes.nii.gz"
    text.write_text("not an image")

    assert main([str(text), "-u", "-z", "0.5", str(tmp_path / "axial.png")]) == 1

    assert_fails(capsys, "cannot read", str(text))


@pytest.mark.parametrize("argv", [[], ["-h"], ["--help"]], ids=["no-arguments", "-h", "--help"])
def test_help_prints_usage_and_succeeds(capsys, argv):
    assert main(argv) == 0

    out = capsys.readouterr().out
    assert out.startswith("usage: ochre3d-slicer INPUT")
    for option in ["-L", "-s", "-n", "-u", "-c", "-x", "-y", "-z", "-a", "-A", "-S"]:
        assert f"\n  {option} " in out
    assert all(len(line) <= 88 for line in out.splitlines())


def test_each_output_option_writes_its_own_png(colour_volume, tmp_path):
    volume = colour_volume((2, 2, 5))
    first, second = tmp_path / "first.png", tmp_path / "second.png"

    assert main([volume, "-u", "-z", "-1", str(first), "-z", "-3", str(second)]) == 0

    assert png(first)[0, 0].tolist() == [0, 0, 50]
    assert png(second)[0, 0].tolist() == [0, 0, 150]


def test_no_output_option_is_an_error(colour_volume, capsys):
    assert main([colour_volume((2, 2, 2))]) == 1

    assert_fails(capsys, "no output")


@pytest.mark.parametrize("option", ["-l", "-i", "-e", "-t", "-q", "--window"])
def test_unknown_option_is_an_error_naming_it(colour_volume, tmp_path, capsys, option):
    out = tmp_path / "axial.png"

    assert main([colour_volume((2, 2, 2)), "-u", option, "1", "-z", "0.5", str(out)]) == 1

    assert_fails(capsys, f"unknown option {option}")
    assert not out.exists()


def test_second_input_is_an_error(colour_volume, tmp_path, capsys):
    volume = colour_volume((2, 2, 2))
    out = tmp_path / "axial.png"

    assert main([volume, "-u", volume, "-z", "0.5", str(out)]) == 1

    assert_fails(capsys, "one input", volume)
    assert not out.exists()


@pytest.mark.parametrize("given", [["-z"], ["-z", "0.5"]], ids=["no-values", "one-value"])
def test_output_option_missing_values_is_an_error(colour_volume, capsys, given):
    assert main([colour_volume((2, 2, 2)), "-u", *given]) == 1

    assert_fails(capsys, "-z", "needs")


def test_output_without_png_extension_is_an_error_and_nothing_is_written(
    colour_volume, tmp_path, capsys
):
    good, bad = tmp_path / "good.png", tmp_path / "axial.jpg"

    assert (
        main([colour_volume((2, 2, 2)), "-u", "-z", "0.5", str(good), "-z", "0.5", str(bad)]) == 1
    )

    assert_fails(capsys, str(bad), ".png")
    assert not good.exists() and not bad.exists()


def test_output_in_missing_directory_is_an_error_and_nothing_is_written(
    colour_volume, tmp_path, capsys
):
    good, bad = tmp_path / "good.png", tmp_path / "nowhere" / "axial.png"

    assert (
        main([colour_volume((2, 2, 2)), "-u", "-z", "0.5", str(good), "-z", "0.5", str(bad)]) == 1
    )

    assert_fails(capsys, str(bad), "does not exist")
    assert not good.exists()


def test_bad_slice_in_a_later_output_means_nothing_is_written(colour_volume, tmp_path, capsys):
    good = tmp_path / "good.png"
    later = tmp_path / "later.png"

    assert (
        main([colour_volume((2, 2, 2)), "-u", "-z", "0.5", str(good), "-z", "-9", str(later)]) == 1
    )

    assert_fails(capsys, "slice 9")
    assert not good.exists()


def test_upper_case_extension_is_a_png_and_existing_files_are_overwritten(colour_volume, tmp_path):
    out = tmp_path / "AXIAL.PNG"
    out.write_text("old")

    assert main([colour_volume((2, 2, 2)), "-u", "-z", "0.5", str(out)]) == 0

    assert png(out).shape == (2, 2, 3)


def test_middle_coronal_slice_has_superior_at_top_and_patient_right_on_left(
    colour_volume, tmp_path
):
    # Identity direction: i runs towards the patient's left, j posterior, k superior.
    volume = colour_volume((4, 3, 5))
    out = tmp_path / "coronal.png"

    assert main([volume, "-u", "-y", "0.5", str(out)]) == 0

    picture = png(out)
    # floor(0.5 * 3) = slice 1, so green is 50 everywhere. Rows run down k, columns along i.
    assert picture.shape == (5, 4, 3)
    assert picture[0, 0].tolist() == [0, 50, 200]  # i = 0 (patient right), k = 4 (superior)
    assert picture[4, 3].tolist() == [150, 50, 0]


def test_middle_sagittal_slice_has_superior_at_top_and_anterior_on_right_as_fsl_does(
    colour_volume, tmp_path
):
    volume = colour_volume((4, 3, 5))
    out = tmp_path / "sagittal.png"

    assert main([volume, "-u", "-x", "0.5", str(out)]) == 0

    picture = png(out)
    # floor(0.5 * 4) = slice 2, so red is 100 everywhere. Rows run down k, columns back up j.
    assert picture.shape == (5, 3, 3)
    assert picture[0, 0].tolist() == [100, 100, 200]  # j = 2 (posterior), k = 4 (superior)
    assert picture[4, 2].tolist() == [100, 0, 0]  # j = 0 (anterior), k = 0 (inferior)


PERMUTED = (0.0, 0.0, 1.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0)  # i posterior, j superior, k left


@pytest.mark.parametrize(
    ("option", "direction", "shape", "corners"),
    [
        # RAS-stored: i runs to the patient's right, j anterior.
        ("-y", RAS_STORED, (5, 4), {(0, 0): [150, 50, 200], (4, 3): [0, 50, 0]}),
        ("-x", RAS_STORED, (5, 3), {(0, 0): [100, 0, 200], (4, 2): [100, 100, 0]}),
        # Coronal cuts across i (4 slices: i = 2); rows run down j, columns along k.
        ("-y", PERMUTED, (3, 5), {(0, 0): [100, 100, 0], (2, 4): [100, 0, 200]}),
        # Sagittal cuts across k (5 slices: k = 2); rows run down j, columns back along i.
        ("-x", PERMUTED, (3, 4), {(0, 0): [150, 100, 100], (2, 3): [0, 0, 100]}),
    ],
    ids=["coronal-ras", "sagittal-ras", "coronal-permuted", "sagittal-permuted"],
)
def test_coronal_and_sagittal_slices_follow_the_direction_matrix(
    colour_volume, tmp_path, option, direction, shape, corners
):
    volume = colour_volume((4, 3, 5), direction=direction)
    out = tmp_path / "slice.png"

    assert main([volume, "-u", option, "0.5", str(out)]) == 0

    picture = png(out)
    assert picture.shape == (*shape, 3)
    for (row, column), colour in corners.items():
        assert picture[row, column].tolist() == colour


@pytest.mark.parametrize(
    ("option", "position", "channel"),
    [("-x", "-1", 0), ("-x", "0.2", 0), ("-y", "-1", 1), ("-y", "0.2", 1)],
)
def test_sagittal_and_coronal_positions_count_along_the_input_voxel_axis(
    colour_volume, tmp_path, option, position, channel
):
    # RAS-stored, so i and j both run against the display order.
    volume = colour_volume((5, 5, 2), direction=RAS_STORED)
    out = tmp_path / "slice.png"

    assert main([volume, "-u", option, position, str(out)]) == 0

    assert (png(out)[..., channel] == 50).all()  # slice 1 of i (red) or j (green)


@pytest.mark.parametrize(
    ("option", "shape"),
    [("-y", (6, 2)), ("-x", (3, 2))],
    ids=["coronal", "sagittal"],
)
def test_each_plane_is_corrected_for_its_own_two_spacings(colour_volume, tmp_path, option, shape):
    # Spacing 1, 2, 3 mm along i, j, k. Coronal (i by k) gets 1 mm pixels: 3 rows per k
    # voxel. Sagittal (j by k) gets 2 mm pixels: 1.5 rows per k voxel, 1 column per j.
    volume = colour_volume((2, 2, 2), spacing=(1.0, 2.0, 3.0))
    out = tmp_path / "slice.png"

    assert main([volume, "-u", option, "0.5", str(out)]) == 0

    assert png(out).shape == (*shape, 3)


def test_scale_two_doubles_each_output(colour_volume, tmp_path):
    volume = colour_volume((4, 3, 5))
    axial, sagittal = tmp_path / "axial.png", tmp_path / "sagittal.png"

    assert main([volume, "-u", "-s", "2", "-z", "0.5", str(axial), "-x", "0.5", str(sagittal)]) == 0

    assert png(axial).shape == (6, 8, 3)
    assert png(sagittal).shape == (10, 6, 3)


def test_scale_half_halves_each_output_rounding_halves_up(colour_volume, tmp_path):
    volume = colour_volume((4, 3, 5))
    axial, sagittal = tmp_path / "axial.png", tmp_path / "sagittal.png"

    assert (
        main([volume, "-u", "-s", "0.5", "-z", "0.5", str(axial), "-x", "0.5", str(sagittal)]) == 0
    )

    assert png(axial).shape == (2, 2, 3)  # 1.5 rows, 2 columns
    assert png(sagittal).shape == (3, 2, 3)  # 2.5 rows, 1.5 columns


def test_tiny_scale_still_gives_at_least_one_pixel(colour_volume, tmp_path):
    out = tmp_path / "axial.png"

    assert main([colour_volume((4, 3, 5)), "-u", "-s", "0.01", "-z", "0.5", str(out)]) == 0

    assert png(out).shape == (1, 1, 3)


@pytest.mark.parametrize("scale", ["0", "-2", "big", "nan", "inf"])
def test_scale_that_is_not_a_positive_number_is_an_error(colour_volume, tmp_path, capsys, scale):
    out = tmp_path / "axial.png"

    assert main([colour_volume((2, 2, 2)), "-u", "-s", scale, "-z", "0.5", str(out)]) == 1

    assert_fails(capsys, "-s", scale)
    assert not out.exists()


def test_nearest_neighbour_keeps_every_pixel_an_input_colour(colour_volume, tmp_path):
    volume = colour_volume((2, 2, 2))
    linear, nearest = tmp_path / "linear.png", tmp_path / "nearest.png"

    assert main([volume, "-u", "-s", "2", "-z", "0.5", str(linear)]) == 0
    assert main([volume, "-u", "-s", "2", "-n", "-z", "0.5", str(nearest)]) == 0

    # Linear: the pixels either side of the boundary between i = 0 and i = 1 blend.
    assert np.abs(png(linear)[0, :, 0] - np.array([0, 12.5, 37.5, 50])).max() <= 1
    # Nearest: each voxel becomes a 2 by 2 block of its own colour.
    assert png(nearest)[..., 0].tolist() == [[0, 0, 50, 50]] * 4
    assert png(nearest)[..., 1].tolist() == [[0] * 4] * 2 + [[50] * 4] * 2


def test_nearest_neighbour_applies_to_spacing_correction_too(colour_volume, tmp_path):
    out = tmp_path / "axial.png"
    volume = colour_volume((2, 2, 2), spacing=(1.0, 2.0, 1.0))

    assert main([volume, "-u", "-n", "-z", "0.5", str(out)]) == 0

    assert png(out)[:, 0, 1].tolist() == [0, 0, 50, 50]


@pytest.mark.parametrize(
    "main_option",
    [["-n"], ["-s", "2"], ["-u"], ["-L"], ["-c"]],
    ids=["-n", "-s", "-u", "-L", "-c"],
)
def test_main_option_after_an_output_option_is_an_error(
    colour_volume, tmp_path, capsys, main_option
):
    out = tmp_path / "axial.png"

    assert main([colour_volume((2, 2, 2)), "-u", "-z", "0.5", str(out), *main_option]) == 1

    assert_fails(capsys, main_option[0], "before")
    assert not out.exists()


@pytest.mark.parametrize(
    "main_option",
    [["-n"], ["-s", "2"], ["-u"], ["-L"], ["-c"]],
    ids=["-n", "-s", "-u", "-L", "-c"],
)
def test_main_option_given_twice_is_an_error(colour_volume, tmp_path, capsys, main_option):
    out = tmp_path / "axial.png"

    assert (
        main([colour_volume((2, 2, 2)), "-u", *main_option, *main_option, "-z", "0.5", str(out)])
        == 1
    )

    assert_fails(capsys, main_option[0], "more than once")


def test_overview_puts_middle_sagittal_coronal_and_axial_slices_side_by_side(
    colour_volume, tmp_path
):
    volume = colour_volume((4, 3, 5))
    out = tmp_path / "overview.png"
    x, y, z = (tmp_path / f"{plane}.png" for plane in "xyz")

    assert main([volume, "-u", "-a", str(out)]) == 0
    assert main([volume, "-u", "-x", "0.5", str(x), "-y", "0.5", str(y), "-z", "0.5", str(z)]) == 0

    picture = png(out)
    # Sagittal 5 by 3, coronal 5 by 4, axial 3 by 4: 11 wide, as tall as the tallest.
    assert picture.shape == (5, 11, 3)
    assert (picture[:, 0:3] == png(x)).all()
    assert (picture[:, 3:7] == png(y)).all()
    assert (picture[1:4, 7:11] == png(z)).all()
    assert (picture[[0, 4], 7:11] == 0).all()  # black above and below the axial slice
    assert picture[1, 7].tolist() == [0, 0, 100]  # axial slice 2, i = 0, j = 0


def test_overview_puts_the_odd_padding_row_below_as_fsl_does(colour_volume, tmp_path):
    volume = colour_volume((4, 2, 5))  # axial slice 2 rows tall, the others 5
    out = tmp_path / "overview.png"

    assert main([volume, "-u", "-a", str(out)]) == 0

    axial_column = png(out)[:, -1].tolist()
    assert [colour == [0, 0, 0] for colour in axial_column] == [True, False, False, True, True]


def test_overview_slices_are_spacing_corrected_and_scaled(colour_volume, tmp_path):
    # Spacing 1, 2, 3 mm. At -s 2: sagittal 6 by 4, coronal 12 by 4, axial 8 by 4.
    volume = colour_volume((2, 2, 2), spacing=(1.0, 2.0, 3.0))
    out = tmp_path / "overview.png"

    assert main([volume, "-u", "-s", "2", "-a", str(out)]) == 0

    assert png(out).shape == (12, 12, 3)


def test_overview_without_a_png_is_an_error(colour_volume, capsys):
    assert main([colour_volume((2, 2, 2)), "-u", "-a"]) == 1

    assert_fails(capsys, "-a needs PNG")


def tiles(picture, rows, columns):
    """The blue value of each tile's top-left pixel, row by row; tiles are rows by columns."""
    return [
        [int(picture[r, c, 2]) for c in range(0, picture.shape[1], columns)]
        for r in range(0, picture.shape[0], rows)
    ]


def test_montage_lays_out_every_axial_slice_inferior_to_superior_in_rows(colour_volume, tmp_path):
    # Five 2 by 2 axial slices; slice k has blue 50 k. Width 4 fits two slices per row.
    volume = colour_volume((2, 2, 5))
    out = tmp_path / "montage.png"

    assert main([volume, "-u", "-A", "4", str(out)]) == 0

    picture = png(out)
    assert picture.shape == (6, 4, 3)
    assert tiles(picture, 2, 2) == [[0, 50], [100, 150], [200, 0]]
    assert (picture[4:6, 2:4] == 0).all()  # the unused slot is black


def test_montage_runs_inferior_to_superior_when_the_voxel_axis_runs_inferior(
    colour_volume, tmp_path
):
    volume = colour_volume((2, 2, 5), direction=K_INFERIOR)
    out = tmp_path / "montage.png"

    assert main([volume, "-u", "-A", "4", str(out)]) == 0

    assert tiles(png(out), 2, 2) == [[200, 150], [100, 50], [0, 0]]


@pytest.mark.parametrize(
    ("width", "shape", "layout"),
    [
        ("1", (10, 2), [[0], [50], [100], [150], [200]]),  # narrower than a slice
        ("5", (6, 4), [[0, 50], [100, 150], [200, 0]]),  # 2.5 slices: 2 columns
        ("100", (2, 10), [[0, 50, 100, 150, 200]]),  # only as wide as the slices
    ],
)
def test_montage_width_sets_the_column_count(colour_volume, tmp_path, width, shape, layout):
    out = tmp_path / "montage.png"

    assert main([colour_volume((2, 2, 5)), "-u", "-A", width, str(out)]) == 0

    picture = png(out)
    assert picture.shape == (*shape, 3)
    assert tiles(picture, 2, 2) == layout


@pytest.mark.parametrize(
    ("sample", "direction", "layout"),
    [
        ("2", None, [[0, 100, 200]]),
        ("3", None, [[0, 150]]),
        ("2", K_INFERIOR, [[200, 100, 0]]),  # from the most inferior, k = 4
        ("1", None, [[0, 50, 100, 150, 200]]),
    ],
)
def test_sampled_montage_takes_every_nth_slice_from_the_most_inferior(
    colour_volume, tmp_path, sample, direction, layout
):
    out = tmp_path / "montage.png"

    assert (
        main([colour_volume((2, 2, 5), direction=direction), "-u", "-S", sample, "100", str(out)])
        == 0
    )

    assert tiles(png(out), 2, 2) == layout


@pytest.mark.parametrize(
    ("given", "named"),
    [
        (["-A", "0"], "-A WIDTH"),
        (["-A", "2.5"], "-A WIDTH"),
        (["-A", "wide"], "-A WIDTH"),
        (["-S", "0", "100"], "-S SAMPLE"),
        (["-S", "-2", "100"], "-S SAMPLE"),
        (["-S", "1.5", "100"], "-S SAMPLE"),
        (["-S", "2", "-100"], "-S WIDTH"),
    ],
)
def test_montage_sample_and_width_must_be_whole_numbers_of_at_least_one(
    colour_volume, tmp_path, capsys, given, named
):
    out = tmp_path / "montage.png"

    assert main([colour_volume((2, 2, 5)), "-u", *given, str(out)]) == 1

    assert_fails(capsys, named, "whole number", given[-1] if "WIDTH" in named else given[1])
    assert not out.exists()


@pytest.mark.parametrize("given", [["-A", "4"], ["-S", "2", "4"]], ids=["-A", "-S"])
def test_montage_missing_values_is_an_error(colour_volume, capsys, given):
    assert main([colour_volume((2, 2, 5)), "-u", *given]) == 1

    assert_fails(capsys, given[0], "needs")


@pytest.mark.parametrize(
    ("options", "spacing", "shape"),
    [
        (["-s", "2", "-A", "8"], (1.0, 1.0, 1.0), (12, 8)),  # 4 by 4 tiles, 2 per row
        (["-A", "4"], (1.0, 2.0, 1.0), (12, 4)),  # 4 by 2 tiles, 2 per row
    ],
    ids=["scaled", "anisotropic"],
)
def test_montage_tiles_are_spacing_corrected_and_scaled_before_fitting_the_width(
    colour_volume, tmp_path, options, spacing, shape
):
    out = tmp_path / "montage.png"

    assert main([colour_volume((2, 2, 5), spacing=spacing), "-u", *options, str(out)]) == 0

    assert png(out).shape == (*shape, 3)


GREY = 128


@pytest.fixture
def grey_volume(tmp_path):
    """Write a uniformly mid-grey colour volume of the given size (i, j, k); return its path."""

    def write(size, spacing=(1.0, 1.0, 1.0), direction=None, name="grey.nii.gz"):
        colours = np.full((*reversed(size), 3), GREY, np.uint8)
        image = sitk.GetImageFromArray(colours, isVector=True)
        image.SetSpacing(spacing)
        if direction is not None:
            image.SetDirection(direction)
        path = tmp_path / name
        sitk.WriteImage(image, str(path))
        return str(path)

    return write


def changed(picture):
    """A boolean mask of the pixels that are no longer the volume's grey."""
    return (picture != GREY).any(axis=-1)


def assert_r_at_bottom_left(picture):
    """Assert the picture is grey except for white text with a dark outline in its
    bottom-left quarter."""
    rows, columns = picture.shape[:2]
    mask = changed(picture)
    assert mask.any(), "nothing was drawn"
    assert not mask[: rows // 2].any() and not mask[:, columns // 2 :].any()
    drawn = picture[mask]
    assert (drawn >= 250).all(axis=-1).any(), "no white text"
    assert (drawn <= 40).all(axis=-1).any(), "no dark outline"


def test_axial_slice_has_an_r_at_its_bottom_left(grey_volume, tmp_path):
    out = tmp_path / "axial.png"

    assert main([grey_volume((96, 96, 4)), "-z", "0.5", str(out)]) == 0

    assert_r_at_bottom_left(png(out))


def test_no_r_with_u(grey_volume, tmp_path):
    out = tmp_path / "axial.png"

    assert main([grey_volume((96, 96, 4)), "-u", "-z", "0.5", str(out)]) == 0

    assert not changed(png(out)).any()


def test_coronal_slice_has_an_r_and_sagittal_slice_has_none(grey_volume, tmp_path):
    coronal, sagittal = tmp_path / "coronal.png", tmp_path / "sagittal.png"

    assert main([grey_volume((96, 4, 96)), "-y", "0.5", str(coronal)]) == 0
    assert main([grey_volume((4, 96, 96)), "-x", "0.5", str(sagittal)]) == 0

    assert_r_at_bottom_left(png(coronal))
    assert not changed(png(sagittal)).any()


def drawn_height(picture):
    rows = np.nonzero(changed(picture).any(axis=1))[0]
    return rows.max() - rows.min() + 1


def test_r_grows_with_the_picture_but_never_below_eight_pixels(grey_volume, tmp_path):
    small, plain, scaled = (tmp_path / f"{name}.png" for name in ("small", "plain", "scaled"))

    assert main([grey_volume((48, 48, 2)), "-z", "0.5", str(small)]) == 0
    assert main([grey_volume((96, 96, 2)), "-z", "0.5", str(plain)]) == 0
    assert main([grey_volume((96, 96, 2)), "-s", "3", "-z", "0.5", str(scaled)]) == 0

    # 48 / 12 = 4 is below the 8 pixel minimum and 96 / 12 = 8 meets it; 288 / 12 = 24.
    assert drawn_height(png(small)) == drawn_height(png(plain))
    assert 2.5 < drawn_height(png(scaled)) / drawn_height(png(plain)) < 3.5


def test_overview_marks_its_coronal_and_axial_slices_not_the_padding(grey_volume, tmp_path):
    # Sagittal 96 by 48, coronal 96 by 64, axial 48 by 64 with 24 rows of black above and below.
    out = tmp_path / "overview.png"

    assert main([grey_volume((64, 48, 96)), "-a", str(out)]) == 0

    picture = png(out)
    assert not changed(picture[:, 0:48]).any()
    assert_r_at_bottom_left(picture[:, 48:112])
    assert_r_at_bottom_left(picture[24:72, 112:176])
    assert (picture[np.r_[0:24, 72:96], 112:176] == 0).all()


def test_every_montage_tile_has_its_own_r(grey_volume, tmp_path):
    out = tmp_path / "montage.png"

    assert main([grey_volume((64, 48, 3)), "-A", "128", str(out)]) == 0

    picture = png(out)
    assert picture.shape == (96, 128, 3)  # two 48 by 64 tiles per row, two rows
    for top, left in [(0, 0), (0, 64), (48, 0)]:
        assert_r_at_bottom_left(picture[top : top + 48, left : left + 64])
    assert (picture[48:96, 64:128] == 0).all()  # the free slot stays black


def assert_text_at_top_left(picture):
    """Assert the picture is grey except for white text with a dark outline in its top-left
    quarter."""
    rows, columns = picture.shape[:2]
    mask = changed(picture)
    assert mask.any(), "nothing was drawn"
    assert not mask[rows // 2 :].any() and not mask[:, columns // 2 :].any()
    drawn = picture[mask]
    assert (drawn >= 250).all(axis=-1).any(), "no white text"
    assert (drawn <= 40).all(axis=-1).any(), "no dark outline"


def labelled(grey_volume, tmp_path, option, position, direction=None, name="slice.png"):
    """The picture of one slice of a 96-voxel grey cube with -L (and -u)."""
    out = tmp_path / name
    volume = grey_volume((96, 96, 96), direction=direction, name=f"grey-{name}.nii.gz")
    assert main([volume, "-u", "-L", option, position, str(out)]) == 0
    return png(out)


def test_slice_number_is_drawn_at_the_top_left(grey_volume, tmp_path):
    assert_text_at_top_left(labelled(grey_volume, tmp_path, "-z", "-7"))


def test_slice_number_is_the_input_voxel_index_not_the_display_position(grey_volume, tmp_path):
    plain = labelled(grey_volume, tmp_path, "-z", "-2", name="plain.png")
    # k runs inferior, so voxel slice 2 is 93rd from the bottom; it is still labelled 2.
    flipped = labelled(grey_volume, tmp_path, "-z", "-2", K_INFERIOR, name="flipped.png")
    other = labelled(grey_volume, tmp_path, "-z", "-93", name="other.png")

    assert (flipped == plain).all()
    assert (other != plain).any()


def test_slice_label_names_its_plane(grey_volume, tmp_path):
    pictures = [
        labelled(grey_volume, tmp_path, option, "-2", name=f"{option}.png")
        for option in ("-x", "-y", "-z")
    ]

    for first, second in [(0, 1), (1, 2), (0, 2)]:
        assert (pictures[first] != pictures[second]).any()


def test_overview_labels_all_three_slices_on_the_slice_not_the_padding(grey_volume, tmp_path):
    out = tmp_path / "overview.png"

    # Sagittal 96 by 72, coronal 96 by 96, axial 72 by 96 with 12 rows of black above and
    # below; each slice is wide enough for its label to stay in its top-left quarter.
    assert main([grey_volume((96, 72, 96)), "-u", "-L", "-a", str(out)]) == 0

    picture = png(out)
    assert_text_at_top_left(picture[:, 0:72])
    assert_text_at_top_left(picture[:, 72:168])
    assert_text_at_top_left(picture[12:84, 168:264])
    assert (picture[np.r_[0:12, 84:96], 168:264] == 0).all()


def test_every_montage_tile_is_labelled_with_its_own_slice_number(grey_volume, tmp_path):
    out = tmp_path / "montage.png"

    assert main([grey_volume((64, 48, 3)), "-u", "-L", "-A", "128", str(out)]) == 0

    picture = png(out)
    tiles = [picture[top : top + 48, left : left + 64] for top, left in [(0, 0), (0, 64), (48, 0)]]
    for tile in tiles:
        assert_text_at_top_left(tile)
    assert (tiles[0] != tiles[1]).any() and (tiles[1] != tiles[2]).any()


def red(picture):
    return (picture[..., 0] >= 200) & (picture[..., 1] <= 60) & (picture[..., 2] <= 60)


def test_red_dot_is_drawn_at_the_top_right(grey_volume, tmp_path):
    out = tmp_path / "axial.png"

    assert main([grey_volume((96, 96, 4)), "-u", "-c", "-z", "0.5", str(out)]) == 0

    picture = png(out)
    mask = changed(picture)
    assert red(picture).any()
    assert not mask[48:].any() and not mask[:, :48].any()


def test_red_dot_is_drawn_once_per_png_not_once_per_tile(grey_volume, tmp_path):
    out = tmp_path / "montage.png"

    assert main([grey_volume((64, 48, 4)), "-u", "-c", "-A", "128", str(out)]) == 0

    picture = png(out)
    assert picture.shape == (96, 128, 3)  # four 48 by 64 tiles, two per row
    mask = changed(picture)
    assert red(picture).any()
    assert not mask[24:].any() and not mask[:, :96].any()  # only the top-right corner


def test_red_dot_grows_with_the_slice_not_the_whole_montage(grey_volume, tmp_path):
    single, montage = tmp_path / "single.png", tmp_path / "montage.png"
    volume = grey_volume((64, 48, 20))

    assert main([volume, "-u", "-c", "-z", "0.5", str(single)]) == 0
    assert main([volume, "-u", "-c", "-A", "64", str(montage)]) == 0  # 20 tiles in a column

    assert red(png(single)).sum() == red(png(montage)).sum()
