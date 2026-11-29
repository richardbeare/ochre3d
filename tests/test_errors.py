"""Errors are one line on standard error, a non-zero exit status, and no output file."""

import numpy as np
import pytest
import SimpleITK as sitk

from ochre3d.cli import main


def write(path, image):
    sitk.WriteImage(image, str(path))
    return str(path)


def base_image(tmp_path):
    return write(tmp_path / "base.nii.gz", sitk.GetImageFromArray(np.zeros((2, 2, 2), np.float32)))


def assert_fails(capsys, argv, out, *expected_fragments):
    status = main(argv)
    stderr = capsys.readouterr().err
    assert status != 0
    assert len(stderr.strip().splitlines()) == 1, stderr
    assert stderr.startswith("ochre3d: error: ")
    for fragment in expected_fragments:
        assert fragment in stderr
    if out is not None:
        assert not out.exists()


def test_missing_output_is_an_error(tmp_path, capsys):
    assert_fails(capsys, [base_image(tmp_path)], None, "-o")


def test_missing_base_image_file_is_an_error_naming_it(tmp_path, capsys):
    out = tmp_path / "out.nii.gz"
    missing = str(tmp_path / "nope.nii.gz")
    assert_fails(capsys, [missing, "-o", str(out)], out, missing)


def test_unreadable_base_image_is_an_error_naming_it(tmp_path, capsys):
    garbage = tmp_path / "garbage.nii.gz"
    garbage.write_bytes(b"not an image")
    out = tmp_path / "out.nii.gz"
    assert_fails(capsys, [str(garbage), "-o", str(out)], out, str(garbage))


@pytest.mark.parametrize(
    "image",
    [
        pytest.param(sitk.Image(4, 4, sitk.sitkFloat32), id="2D"),
        pytest.param(sitk.Image([2, 2, 2, 2], sitk.sitkFloat32), id="4D"),
        pytest.param(sitk.Image([2, 2, 2], sitk.sitkVectorUInt8, 3), id="RGB"),
    ],
)
def test_base_image_must_be_single_component_3d(tmp_path, capsys, image):
    base = write(tmp_path / "bad.nii.gz", image)
    out = tmp_path / "out.nii.gz"
    assert_fails(capsys, [base, "-o", str(out)], out, base)


@pytest.mark.parametrize("low, high", [("10", "10"), ("20", "10")])
def test_window_low_must_be_below_high(tmp_path, capsys, low, high):
    out = tmp_path / "out.nii.gz"
    assert_fails(
        capsys, [base_image(tmp_path), "--window", low, high, "-o", str(out)], out, "--window"
    )


def test_window_values_must_be_numbers(tmp_path, capsys):
    out = tmp_path / "out.nii.gz"
    assert_fails(
        capsys, [base_image(tmp_path), "--window", "0", "x", "-o", str(out)], out, "--window"
    )


def test_unwritable_output_is_an_error_naming_it(tmp_path, capsys):
    out = tmp_path / "no-such-dir" / "out.nii.gz"
    assert_fails(capsys, [base_image(tmp_path), "-o", str(out)], out, str(out))


def test_help_describes_base_image_window_and_output(capsys):
    assert main(["--help"]) == 0
    text = capsys.readouterr().out
    assert "base image" in text
    assert "--window LOW HIGH" in text
    assert "-o OUTPUT" in text
