"""Intensity overlays coloured from a user's colour-stop file."""

from conftest import assert_near, rgb, voxels
from ochre3d.cli import main

BASE = [0, 100, 200, 200, 200, 200, 200, 200]


def stop_file(tmp_path, text, name="stops.txt"):
    path = tmp_path / name
    path.write_text(text)
    return str(path)


def test_colours_interpolate_linearly_between_two_stops(image_file, tmp_path):
    base = image_file("base.nii.gz", voxels(BASE))
    zstat = image_file("zstat.nii.gz", voxels([2, 3, 4, 0, 0, 0, 0, 0]))
    stops = stop_file(tmp_path, "0 0 0 1\n1 1 0 0\n")
    out = tmp_path / "out.nii.gz"

    assert main([base, "--intensity", zstat, "--cmap", stops, "-o", str(out)]) == 0

    colours = rgb(out).reshape(-1, 3).tolist()
    assert colours[0] == [0, 0, 255]  # t = 0: blue
    assert_near(colours[1], [128, 0, 128])  # t = 0.5: (0.5, 0, 0.5)
    assert colours[2] == [255, 0, 0]  # t = 1: red


def test_colours_interpolate_within_the_surrounding_pair_of_stops(image_file, tmp_path):
    base = image_file("base.nii.gz", voxels(BASE))
    # Values 1, 2, 6, 9 give t = 0, 0.125, 0.625, 1.
    zstat = image_file("zstat.nii.gz", voxels([1, 2, 6, 9, 0, 0, 0, 0]))
    stops = stop_file(
        tmp_path,
        "# position R G B\n\n0     0 0 0\n0.25  1 0 0\n\n# end at white\n1     1 1 1\n",
    )
    out = tmp_path / "out.nii.gz"

    assert main([base, "--intensity", zstat, "--cmap", stops, "-o", str(out)]) == 0

    colours = rgb(out).reshape(-1, 3).tolist()
    assert colours[0] == [0, 0, 0]
    assert colours[1] == [128, 0, 0]  # halfway from black to red: (0.5, 0, 0)
    assert_near(colours[2], [255, 128, 128])  # halfway from red to white: (1, 0.5, 0.5)
    assert colours[3] == [255, 255, 255]


def test_colour_stop_file_takes_opacity_and_leaves_zero_transparent(image_file, tmp_path):
    base = image_file("base.nii.gz", voxels(BASE))
    zstat = image_file("zstat.nii.gz", voxels([0, 5, 0, 0, 0, 0, 0, 0]))
    stops = stop_file(tmp_path, "0 0 0 0\r\n1 1 0 0\r\n")
    out = tmp_path / "out.nii.gz"

    argv = [base, "--intensity", zstat, "--cmap", stops, "--opacity", "0.5", "-o", str(out)]
    assert main(argv) == 0

    colours = rgb(out).reshape(-1, 3).tolist()
    assert colours[0] == [0, 0, 0]  # zero: black base shows through
    assert colours[1] == [191, 64, 64]  # single value at t = 1, red half over grey 0.5
