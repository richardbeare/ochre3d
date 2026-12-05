# 02: Resample intensity overlays onto the base image's grid

**What to build:** An intensity overlay on a different grid is resampled linearly onto the base image's grid, with the note, then coloured exactly as today: the colour-map range and shown voxels come from the resampled image. Outside its extent it is transparent; no overlap is an error. The edge fringe, lowered range and NaN spreading are accepted (ADR 0003). See the spec.

**Blocked by:** 01

**Status:** ready-for-agent

- [ ] Linear resampling of intensity overlays; hand-worked voxel colours within ±1 per channel
- [ ] Note and no-overlap error as for label overlays
- [ ] Voxels outside the extent transparent
- [ ] Grid-mismatch rejection test for intensity overlays replaced
