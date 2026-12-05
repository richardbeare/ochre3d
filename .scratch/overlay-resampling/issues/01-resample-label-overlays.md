# 01: Resample label overlays onto the base image's grid

**What to build:** A label overlay on a different grid from the base image is resampled onto the base image's grid by nearest neighbour instead of being rejected, with an `ochre3d: note:` naming it. Voxels outside its extent are transparent; an overlay that doesn't overlap the base image at all is an error naming the file. Value checks and the missing-from-colour-map warning run on the original image. This is the tracer bullet: it replaces the grid check in `cli._read_on_base_grid` with "snap within tolerance, otherwise resample", adds the note prefix, the no-overlap check and the help-text change. See the spec and ADR 0003.

**Status:** ready-for-agent

- [x] Label overlay with different spacing, origin, direction or size is resampled by nearest neighbour; colour volume stays on the base image's grid
- [x] Note `ochre3d: note: resampling label overlay <path> onto the base image's grid` printed once; no note within the 1e-5 tolerance
- [x] Base voxels outside the overlay's extent show the base image unchanged
- [x] No-overlap error names role and path
- [x] Whole-number, non-negative and missing-from-colour-map checks run on the original image
- [x] `--help` describes resampling instead of requiring the base image's grid; lines within 88 characters
- [x] Grid-mismatch rejection tests for label overlays replaced

## Comments

- Implemented test-first through the `ochre3d` command (`tests/test_resampling.py`). Intensity overlays and clip masks keep the grid-mismatch error until 02 and 03, and `--help` says only label overlays are resampled; 02 and 03 widen it.
- The no-overlap check runs before the value checks, and the note is printed only after both pass, so a failing run prints only the error.
- For the missing-from-colour-map warning, the labels of the image as read are passed to `label_colours` as `present` only when the overlay is resampled, so overlays already on the base image's grid don't pay for an extra label-statistics pass. 04 can compare that list with the resampled labels.
- The flipped-direction test passed as soon as it was written (`Resample` maps by physical position); it guards against index-based mapping.
