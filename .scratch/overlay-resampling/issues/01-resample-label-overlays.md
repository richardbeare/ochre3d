# 01: Resample label overlays onto the base image's grid

**What to build:** A label overlay on a different grid from the base image is resampled onto the base image's grid by nearest neighbour instead of being rejected, with an `ochre3d: note:` naming it. Voxels outside its extent are transparent; an overlay that doesn't overlap the base image at all is an error naming the file. Value checks and the missing-from-colour-map warning run on the original image. This is the tracer bullet: it replaces the grid check in `cli._read_on_base_grid` with "snap within tolerance, otherwise resample", adds the note prefix, the no-overlap check and the help-text change. See the spec and ADR 0003.

**Status:** ready-for-agent

- [ ] Label overlay with different spacing, origin, direction or size is resampled by nearest neighbour; colour volume stays on the base image's grid
- [ ] Note `ochre3d: note: resampling label overlay <path> onto the base image's grid` printed once; no note within the 1e-5 tolerance
- [ ] Base voxels outside the overlay's extent show the base image unchanged
- [ ] No-overlap error names role and path
- [ ] Whole-number, non-negative and missing-from-colour-map checks run on the original image
- [ ] `--help` describes resampling instead of requiring the base image's grid; lines within 88 characters
- [ ] Grid-mismatch rejection tests for label overlays replaced
