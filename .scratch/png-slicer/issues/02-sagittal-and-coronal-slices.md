# 02: Sagittal and coronal slices

**What to build:** `-x` (sagittal) and `-y` (coronal) outputs on the same machinery as 01, in the radiological convention: coronal with superior at the top and the patient's right on the left; sagittal with superior at the top and anterior on the left. Spacing correction uses each plane's own two spacings.

**Status:** ready-for-agent

Blocked by: 01

- [ ] `-x` and `-y` place a marker voxel correctly for identity, LPS and permuted direction matrices
- [ ] Slice positions count along the input voxel axis picked for that plane
- [ ] Spacing correction per plane, e.g. a (1, 1, 3) mm volume gives taller-than-voxel-count coronal and sagittal slices

## Comments
