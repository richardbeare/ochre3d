# 02: Resample intensity overlays onto the base image's grid

**What to build:** An intensity overlay on a different grid is resampled linearly onto the base image's grid, with the note, then coloured exactly as today: the colour-map range and shown voxels come from the resampled image. Outside its extent it is transparent; no overlap is an error. The edge fringe, lowered range and NaN spreading are accepted (ADR 0003). See the spec.

**Blocked by:** 01

**Status:** ready-for-agent

- [x] Linear resampling of intensity overlays; hand-worked voxel colours within ±1 per channel
- [x] Note and no-overlap error as for label overlays
- [x] Voxels outside the extent transparent
- [x] Grid-mismatch rejection test for intensity overlays replaced

## Comments

- Implemented test-first through the `ochre3d` command (`tests/test_resampling.py`). Clip masks keep the grid-mismatch error until 03.
- The overlap check and the note are shared by both overlay kinds (`cli._needs_resampling`, `cli._note_resampling`); 03 can reuse them for clip masks.
- SimpleITK's linear interpolation uses the edge value within half a voxel beyond the outermost voxel centres, which matches the spec's definition of extent.
- `--help` now explains resampling once, under the overlays heading, for both kinds. The intensity colour map's range is described as taken after any resampling.
- The outside-extent and fringe tests passed as soon as they were written; they pin the behaviour chosen in ADR 0003.
- NaN spreading is not tested: the spec leaves it unhandled on purpose.
