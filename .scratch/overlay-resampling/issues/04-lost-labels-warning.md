# 04: Warn about labels lost in resampling

**What to build:** When nearest-neighbour resampling drops every voxel of a label, ochre3d warns, naming the labels: `ochre3d: warning: label overlay <path> loses labels in resampling onto the base image's grid: 7, 12`. For a clip mask, the warning covers its chosen `--clip-labels` values present in the original, or, without `--clip-labels`, its whole non-zero region disappearing. See the spec.

**Blocked by:** 01, 03

**Status:** ready-for-agent

- [x] Warning lists lost non-zero labels of a label overlay, in ascending order
- [x] Clip mask: warning for lost chosen values, and for a non-zero region that disappears
- [x] No warning when nothing is lost or when no resampling happened

## Comments

- Implemented test-first through the `ochre3d` command (`tests/test_resampling.py`). The "no warning" item is covered by the existing note tests, which assert the whole of stderr, and by the within-tolerance test, which asserts it is empty.
- The spec didn't word the warning for a clip mask without `--clip-labels`; it is `clip mask <path> loses its non-zero region in resampling onto the base image's grid`.
- A chosen clip label counts as lost only if it was in the clip mask as read, and is judged within the clip mask's extent, so a chosen 0 that survives only in the zero fill beyond the extent is reported as lost. Duplicate `--clip-labels` values are named once.
- A lost label that is also missing from the colour map gets both warnings: the lost-labels one first, then the missing-from-colour-map one.
