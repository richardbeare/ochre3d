# 02: Label colours, value checks and clipping in SimpleITK

**What to build:** Label overlays, their value checks and clip regions work on SimpleITK images directly. Default ITK-SNAP colours come from `LabelToRGB` with the table rotated by one entry (`LabelToRGB` uses entry `label % n`; ITK-SNAP's table starts at label 1; a dummy entry for label 0 would break the cycling). User label description files use `ChangeLabel` per channel and for the "drawn" mask, and the missing-label warning gets the present labels from a SimpleITK label statistics filter. The whole-number, int64-range and non-negative checks use SimpleITK filters, and the clip region is a Float32 0/1 image. See the spec and ADR 0002.

**Blocked by:** 01 (ColourVolume and OverlayColours in SimpleITK).

**Status:** ready-for-agent

- [x] Default label colours via `LabelToRGB` with the rotated table; label 0 transparent; colours cycle every n labels
- [x] User label colour maps via `ChangeLabel`; unlisted labels transparent; warning text and listed values unchanged
- [x] `whole_number_values` and `label_values` return SimpleITK Int64 images, with the same error messages
- [x] Clip region built in SimpleITK for both non-zero and `--clip-labels`, including negative values
- [x] No `GetArrayViewFromImage` / `GetArrayFromImage` left for labels or clip masks
- [x] Tests pass under the same tolerance rule as 01

## Comments

- Implemented. All 124 tests pass unchanged. On a 256³ volume with 200 labels and a 149-label description file, the output is identical voxel for voxel to the numpy version; the run takes 3.1 s and 1.3 GB, against 3.9 s and 1.3 GB before (default colours: 2.5 s and 0.97 GB, against 2.9 s and 1.3 GB).
- Present labels come from `LabelStatisticsImageFilter`; `LabelShapeStatisticsImageFilter` took 3.5 s on that volume because it also measures shapes.
- `sitk.Round` turns NaN and infinity into garbage (about -1.07e9), so the whole-number check doesn't use it. The check is instead: no NaN or infinity, extrema within the int64 range, then cast to Int64 and back and compare.
- `MinimumMaximum` reports extrema as doubles, so uint64 images with values within about 1000 of 2**63 are now refused as too large (numpy compared them exactly).
- In SimpleITK `/` is `DivideReal`, which always returns Float64; use `sitk.Divide` to stay in Float32.
- Overlays and clip masks take the base image's grid information (`CopyInformation`) after the grid check, in `cli._read_on_base_grid`.
