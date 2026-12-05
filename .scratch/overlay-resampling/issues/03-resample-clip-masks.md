# 03: Resample clip masks onto the base image's grid

**What to build:** A clip mask on a different grid is resampled by nearest neighbour onto the base image's grid, with the note. Base voxels outside its extent are outside its region, even when `--clip-labels` includes 0, so `inside` hides the overlay there and `outside` shows it. No overlap is an error naming the clip mask. Value checks run on the original image. See the spec.

**Blocked by:** 01

**Status:** ready-for-agent

- [ ] Nearest-neighbour resampling of clip masks, with the note
- [ ] Outside the extent counts as outside the region, for non-zero and for `--clip-labels` including 0, in both clip modes
- [ ] No-overlap error names the clip mask
- [ ] Grid-mismatch rejection test for clip masks replaced
