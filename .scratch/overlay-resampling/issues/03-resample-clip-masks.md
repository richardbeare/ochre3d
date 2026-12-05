# 03: Resample clip masks onto the base image's grid

**What to build:** A clip mask on a different grid is resampled by nearest neighbour onto the base image's grid, with the note. Base voxels outside its extent are outside its region, even when `--clip-labels` includes 0, so `inside` hides the overlay there and `outside` shows it. No overlap is an error naming the clip mask. Value checks run on the original image. See the spec.

**Blocked by:** 01

**Status:** ready-for-agent

- [x] Nearest-neighbour resampling of clip masks, with the note
- [x] Outside the extent counts as outside the region, for non-zero and for `--clip-labels` including 0, in both clip modes
- [x] No-overlap error names the clip mask
- [x] Grid-mismatch rejection test for clip masks replaced

## Comments

- Implemented test-first through the `ochre3d` command (`tests/test_resampling.py`). Every overlay kind and clip mask is now resampled, so the grid-mismatch error is gone: `images.check_same_grid`, its message helper and `cli._read_on_base_grid` are deleted.
- The no-overlap and value-check tests passed as soon as they were written, because slice 1 reused `cli._needs_resampling` and checks values on the image as read.
- `images.coverage` (the resampled image of ones) now backs both `overlaps` and the clip region's extent. A resampled clip mask computes it twice, once for the overlap check and once for its region; it is a nearest-neighbour UInt8 resample, cheap next to the rest of the run.
- `--help` explains resampling for overlays and clip masks together under the overlays heading; `--clip` no longer requires the base image's grid.
