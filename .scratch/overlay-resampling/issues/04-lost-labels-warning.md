# 04: Warn about labels lost in resampling

**What to build:** When nearest-neighbour resampling drops every voxel of a label, ochre3d warns, naming the labels: `ochre3d: warning: label overlay <path> loses labels in resampling onto the base image's grid: 7, 12`. For a clip mask, the warning covers its chosen `--clip-labels` values present in the original, or, without `--clip-labels`, its whole non-zero region disappearing. See the spec.

**Blocked by:** 01, 03

**Status:** ready-for-agent

- [ ] Warning lists lost non-zero labels of a label overlay, in ascending order
- [ ] Clip mask: warning for lost chosen values, and for a non-zero region that disappears
- [ ] No warning when nothing is lost or when no resampling happened
