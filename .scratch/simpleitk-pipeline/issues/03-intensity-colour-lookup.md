# 03: Intensity colours through a 256-entry table and LabelToRGB

**What to build:** Intensity overlays are coloured without leaving SimpleITK. The colour-map position (lowest non-zero value to highest, a single value at 1, zero and NaN transparent) is computed with image arithmetic, turned into a UInt16 index 0–255, and coloured with `LabelToRGB` using a 256-entry table and background value −1. matplotlib names give their table from `cmap(np.linspace(0, 1, 256))`; colour-stop files are resampled to 256 entries with `np.interp`. Name and file resolution, `hot` as the default, and the error messages are unchanged. After this ticket, no image data passes through numpy anywhere in `src/`: delete the temporary converter from 01. See the spec and ADR 0002.

**Blocked by:** 02 (Label colours, value checks and clipping in SimpleITK).

**Status:** ready-for-agent

- [ ] Position and index computed in SimpleITK; `LabelToRGB` lookup with background −1 so index 0 is coloured
- [ ] matplotlib names and colour-stop files both produce a 256 × 3 table
- [ ] No `GetArrayFromImage`, `GetArrayViewFromImage` or `GetImageFromArray` anywhere in `src/`
- [ ] Tests pass under the same tolerance rule as 01
