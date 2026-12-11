# 05: `-A` and `-S` axial montages

**What to build:** `-A <width> <png>` (every axial slice) and `-S <sample> <width> <png>` (every `<sample>`-th, starting most inferior) lay axial slices from inferior to superior, by physical direction, in rows from the top-left on black. Columns = max(1, floor(width / slice width)); the montage is only as wide as the columns used.

**Status:** done

Blocked by: 01, 03

- [x] Slice order is inferior to superior for both an RAS-like and an LPS-like volume, including one whose I–S voxel axis is flipped
- [x] Column count and montage size follow the rule; a width narrower than one slice gives one column
- [x] `-S` takes every n-th slice from the most inferior; `<sample>` must be a whole number ≥ 1 and `<width>` positive

## Comments

- Implemented test-first through `ochre3d.slicer_cli.main`: a `Montage(sample, width, path)` output (`-A` is sample 1), `OrientedVolume.indices_in_physical_order`, and `slices.tiled`. Tiles go through the same `resize` as single slices, so the column count uses the width after spacing correction and `-s`.
- Checked against FSL 6's `slicer` on a 7-slice volume: `-A` at widths 3, 4, 8, 10, 12 and 100 lays out the same as ours (inferior first, columns = max(1, floor(width / slice width)), montage only as wide as the columns used, black free slots).
- Differs from FSL on purpose: FSL's `-S` shows floor(slices / sample) slices at a wide width (`-S 3` on 7 slices gives 0 and 3), but fills the last row's free slots at narrower widths (`-S 2 8` on 7 slices gives 0, 2, 4, 6, while `-S 2 1000` gives 0, 2, 4). Ours always takes every sample-th slice including the last (0, 3, 6). Recorded in the spec.
- The flipped-axis order test passed as soon as it was written: `indices_in_physical_order` handled the sign from cycle 1.
