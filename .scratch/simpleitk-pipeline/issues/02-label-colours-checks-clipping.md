# 02: Label colours, value checks and clipping in SimpleITK

**What to build:** Label overlays, their value checks and clip regions work on SimpleITK images directly. Default ITK-SNAP colours come from `LabelToRGB` with the table rotated by one entry (`LabelToRGB` uses entry `label % n`; ITK-SNAP's table starts at label 1; a dummy entry for label 0 would break the cycling). User label description files use `ChangeLabel` per channel and for the "drawn" mask, and the missing-label warning gets the present labels from a SimpleITK label statistics filter. The whole-number, int64-range and non-negative checks use SimpleITK filters, and the clip region is a Float32 0/1 image. See the spec and ADR 0002.

**Blocked by:** 01 (ColourVolume and OverlayColours in SimpleITK).

**Status:** ready-for-agent

- [ ] Default label colours via `LabelToRGB` with the rotated table; label 0 transparent; colours cycle every n labels
- [ ] User label colour maps via `ChangeLabel`; unlisted labels transparent; warning text and listed values unchanged
- [ ] `whole_number_values` and `label_values` return SimpleITK Int64 images, with the same error messages
- [ ] Clip region built in SimpleITK for both non-zero and `--clip-labels`, including negative values
- [ ] No `GetArrayViewFromImage` / `GetArrayFromImage` left for labels or clip masks
- [ ] Tests pass under the same tolerance rule as 01
