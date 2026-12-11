# 05: `-A` and `-S` axial montages

**What to build:** `-A <width> <png>` (every axial slice) and `-S <sample> <width> <png>` (every `<sample>`-th, starting most inferior) lay axial slices from inferior to superior, by physical direction, in rows from the top-left on black. Columns = max(1, floor(width / slice width)); the montage is only as wide as the columns used.

**Status:** ready-for-agent

Blocked by: 01, 03

- [ ] Slice order is inferior to superior for both an RAS-like and an LPS-like volume, including one whose I–S voxel axis is flipped
- [ ] Column count and montage size follow the rule; a width narrower than one slice gives one column
- [ ] `-S` takes every n-th slice from the most inferior; `<sample>` must be a whole number ≥ 1 and `<width>` positive

## Comments
