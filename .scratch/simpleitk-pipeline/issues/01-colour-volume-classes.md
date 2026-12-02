# 01: ColourVolume and OverlayColours in SimpleITK, compositing each overlay as it loads

**What to build:** The base image is windowed, overlays are composited with Over, and the colour volume is written, all as SimpleITK Float32 images, through the `ColourVolume` and `OverlayColours` classes in `render.py`. `cli.py` composites each overlay as soon as it is loaded instead of collecting the whole stack first. Until 02 and 03 land, colour maps and the clip region still produce numpy arrays; convert them to images in one place only (an `OverlayColours` constructor), so that converter is easy to delete later. See the spec and ADR 0002.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

- [x] `OverlayColours` holds Float32 `r`, `g`, `b`, `alpha` images; `clipped(region, mode)` implements In and Out
- [x] `ColourVolume.from_base(base, window)` uses `IntensityWindowing`; the default window ignores NaN; NaN voxels and a zero-width window are black
- [x] `ColourVolume.over(overlay)` and `to_image()` (round, clamp, UInt8, `Compose`, base image's grid)
- [x] `write_colour_volume` takes the image from `to_image()`; no `GetImageFromArray` there
- [x] `cli.py` composites overlay by overlay; a failing run still writes nothing
- [x] Grid check uses `math.isclose`; `images.py` no longer needs numpy for it
- [x] Tests pass, with ±1 per channel allowed only where colour-mapped or blended values moved; changed expectations listed in the commit

## Comments

- Implemented. All 124 existing tests pass unchanged, so no expectation needed the ±1 tolerance. The temporary numpy bridge is `image_from_array` (plus `OverlayColours.from_arrays`, which calls it) in `render.py`, used for colour-map output and the clip region; colour maps return a temporary `ArrayColours` in `colour_maps.py`. The default window uses `LabelStatisticsImageFilter` over the non-NaN voxels. Rounding is now `sitk.Round` (half away from zero) where numpy used `rint` (half to even).
- For 02: overlays read from disk only match the base image's grid within 1e-5, but SimpleITK arithmetic needs the two grids to match within its own (tighter) tolerance, so copy the base image's information onto each overlay and clip mask before combining them.
