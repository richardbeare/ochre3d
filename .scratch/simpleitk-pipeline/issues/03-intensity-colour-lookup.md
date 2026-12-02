# 03: Intensity colours through a 256-entry table and LabelToRGB

**What to build:** Intensity overlays are coloured without leaving SimpleITK. The colour-map position (lowest non-zero value to highest, a single value at 1, zero and NaN transparent) is computed with image arithmetic, turned into a UInt16 index 0–255, and coloured with `LabelToRGB` using a 256-entry table and background value −1. matplotlib names give their table from `cmap(np.linspace(0, 1, 256))`; colour-stop files are resampled to 256 entries with `np.interp`. Name and file resolution, `hot` as the default, and the error messages are unchanged. After this ticket, no image data passes through numpy anywhere in `src/`: delete the temporary converter from 01. See the spec and ADR 0002.

**Blocked by:** 02 (Label colours, value checks and clipping in SimpleITK).

**Status:** ready-for-agent

- [x] Position and index computed in SimpleITK; `LabelToRGB` lookup with background −1 so index 0 is coloured
- [x] matplotlib names and colour-stop files both produce a 256 × 3 table
- [x] No `GetArrayFromImage`, `GetArrayViewFromImage` or `GetImageFromArray` anywhere in `src/`
- [x] Tests pass under the same tolerance rule as 01

## Comments

- Implemented. The index is `floor(position × 256)`, with position 1 taking the last entry, rather than the nearest of 256 entries spaced 1/255 apart. That is matplotlib's own lookup, and the table for a matplotlib name is exactly matplotlib's table, so matplotlib maps give matplotlib's colours. With nearest-entry rounding, `hot` differed from the numpy version by up to 4 levels on 11,115 voxels.
- Checked on a 256³ base with a label overlay and a clipped intensity overlay, against the numpy version: `hot` and `viridis` differ on 2 of 16.8 million voxels (values on a table-entry boundary that Float32 tips into the next entry), by up to 3 and 1 levels. A steep colour-stop map (blue to green over position 0 to 0.3, then to red) differs by up to 3 levels on 31,831 voxels: table entries are 1/256 apart, and that map's green channel rises about 3.3 levels per entry. Colour-stop files are sampled the way matplotlib samples a LinearSegmentedColormap.
- Runs took 3.5–3.7 s and 1.1–1.4 GB, against 3.9–4.1 s and 1.5–2.2 GB before.
- Test changes: two assertions in `tests/test_intensity_colour_maps.py` now use `assert_near` (±1, new in `conftest.py`): position 0.5 between blue and red stops is now [128, 0, 127], was [128, 0, 128]; halfway from red to white is now [255, 127, 127], was [255, 128, 128].
- numpy remains in `src/` only in `colour_maps.py`, for the colour tables.
