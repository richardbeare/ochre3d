# 01: Base image to a windowed greyscale colour volume

**What to build:** A researcher runs `ochre3d base.nii.gz -o out.nii.gz` and gets an 8-bit RGB colour volume of the base image drawn as opaque greyscale through an intensity window, on the base image's grid, viewable in ITK-SNAP. This is the tracer bullet: it installs the `ochre3d` command, adds the SimpleITK and numpy dependencies, and establishes the CLI-level test pattern (tests call the entry point in-process with an argument list, build tiny synthetic images in a temporary directory, and check voxel RGB values in the written file). See the spec's Implementation Decisions for the windowing and output arithmetic.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

- [x] `ochre3d` is installed as a console script from the package and runs via `uv run ochre3d`
- [x] With no `--window`, the window is the base image's min to max; a base image with min equal to max is drawn black
- [x] `--window LOW HIGH` sets the window; values below LOW are black, above HIGH are white, linear in between
- [x] Output is a three-component unsigned 8-bit vector image with channels `round(g × 255)`, and the base image's size, spacing, origin and direction
- [x] Output format follows the `-o` file extension (NIfTI tested; any SimpleITK-writable format allowed)
- [x] Inputs in any SimpleITK-readable format are accepted
- [x] Error when `-o` is missing
- [x] Error naming the file when the base image doesn't exist or can't be read
- [x] Error naming the file when the base image isn't a single-component 3D image
- [x] Error when the window's LOW isn't below HIGH
- [x] Errors are one line on standard error, non-zero exit status, no traceback; no output file is written on error
- [x] `ochre3d --help` describes the base image, `--window` and `-o`
- [x] Tests run with `uv run pytest`; `uv run ruff check .` and `uv run ruff format --check .` pass

## Comments

- Implemented. Beyond the checklist: NaN base voxels are drawn black and ignored by the default window; unknown options, a second positional argument and a repeated `-o`/`--window` are errors. Note the NIfTI writer stores NaN as 0, so the NaN test uses MetaImage.
