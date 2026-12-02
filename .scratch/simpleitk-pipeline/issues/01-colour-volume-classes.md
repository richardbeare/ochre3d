# 01: ColourVolume and OverlayColours in SimpleITK, compositing each overlay as it loads

**What to build:** The base image is windowed, overlays are composited with Over, and the colour volume is written, all as SimpleITK Float32 images, through the `ColourVolume` and `OverlayColours` classes in `render.py`. `cli.py` composites each overlay as soon as it is loaded instead of collecting the whole stack first. Until 02 and 03 land, colour maps and the clip region still produce numpy arrays; convert them to images in one place only (an `OverlayColours` constructor), so that converter is easy to delete later. See the spec and ADR 0002.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

- [ ] `OverlayColours` holds Float32 `r`, `g`, `b`, `alpha` images; `clipped(region, mode)` implements In and Out
- [ ] `ColourVolume.from_base(base, window)` uses `IntensityWindowing`; the default window ignores NaN; NaN voxels and a zero-width window are black
- [ ] `ColourVolume.over(overlay)` and `to_image()` (round, clamp, UInt8, `Compose`, base image's grid)
- [ ] `write_colour_volume` takes the image from `to_image()`; no `GetImageFromArray` there
- [ ] `cli.py` composites overlay by overlay; a failing run still writes nothing
- [ ] Grid check uses `math.isclose`; `images.py` no longer needs numpy for it
- [ ] Tests pass, with ±1 per channel allowed only where colour-mapped or blended values moved; changed expectations listed in the commit
