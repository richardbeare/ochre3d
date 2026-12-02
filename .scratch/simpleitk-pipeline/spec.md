# Spec: SimpleITK image pipeline

Status: ready-for-agent

## Problem Statement

ochre3d reads and writes images with SimpleITK but converts every image to a numpy array and does all voxel work in numpy (`src/ochre3d/images.py`, `render.py`, `colour_maps.py`, `cli.py`). That means two image models in one tool, a conversion at each end, and every overlay of the stack held in memory as float64 arrays before compositing starts.

## Solution

Do all voxel work with SimpleITK filters and image arithmetic, so image data never becomes a numpy array in `src/`. numpy stays in `src/` only for small colour tables, and in the tests. Arithmetic is Float32. Each overlay is composited as soon as it is loaded. See ADR 0002.

The command line, help text, colour-map sources and error and warning messages do not change. Colour volumes may differ from the numpy version by about one 8-bit step.

## Implementation Decisions

- **Classes in `render.py`:**
  - `OverlayColours`: Float32 images `r`, `g`, `b`, `alpha` (0 to 1) on the base image's grid. `clipped(region, mode)` multiplies alpha by the region (inside, Duff-Porter In) or its inverse (outside, Duff-Porter Out). A constructor builds one from an 8-bit RGB vector image plus an alpha image (split with `VectorIndexSelectionCast`, cast to Float32, divided by 255).
  - `ColourVolume`: Float32 images `r`, `g`, `b`. `from_base(base, window)` draws the base image as opaque greyscale; `over(overlay)` returns a new `ColourVolume` with `c·α + result·(1−α)` per channel; `to_image()` scales by 255, rounds, clamps to 0–255, casts to UInt8 and joins the channels with `Compose`, on the base image's grid.
  - `cli.py` folds the overlay stack: `volume = volume.over(load(overlay))` for each overlay in order. Every overlay is still read and checked before the colour volume is written, so a failing run writes nothing.
- **Base image:** `IntensityWindowing` to 0–1. The default window is the minimum and maximum of the non-NaN voxels. NaN voxels (found with `image != image`) and a window with no width are drawn black, as now.
- **Label overlays:** labels are Int64 images.
  - Default colours: `LabelToRGB` with ITK-SNAP's default table rotated by one entry (last entry first), because `LabelToRGB` uses entry `label % n` and ITK-SNAP's table starts at label 1. Background value 0. Alpha is `opacity` where the label is non-zero.
  - User label description files: `ChangeLabel` builds each channel and a "drawn" mask from the file's map; labels the file doesn't list are transparent. The label values present (for the missing-label warning) come from `LabelShapeStatisticsImageFilter.GetLabels()` or an equivalent SimpleITK filter.
- **Intensity overlays:**
  - Position `t = (v − min_nonzero) / (max − min_nonzero)`, clamped to 0–1, `t = 1` when `max == min_nonzero`; zero and NaN voxels are transparent. All in SimpleITK arithmetic.
  - Index `Cast(Clamp(t·256, 0, 255), UInt16)` (matplotlib's own lookup: entry floor(t·256), t = 1 taking the last entry), coloured with `LabelToRGB` using a 256-entry table and background value −1 (so index 0 is coloured too).
  - Tables: a matplotlib name gives `cmap(np.linspace(0, 1, 256))[:, :3]`; a colour-stop file is resampled to 256 entries with `np.interp` per channel. `hot` (matplotlib) stays the default. Name and file resolution is unchanged; `ScalarToRGBColormap` and SimpleITK colour map names are not used.
- **Value checks** (label overlays and clip masks): whole numbers only (`Round` compared with the image, and no NaN or infinite values) for floating-point images; within the int64 range (`MinimumMaximum`); labels 0 or more. Messages unchanged.
- **Clip region:** non-zero voxels, or the voxels whose value is one of `--clip-labels` (for example a union of `BinaryThreshold` per value, or `ChangeLabel`), as a Float32 0/1 image.
- **Grid check:** per property, with `math.isclose` at the current tolerance in place of `np.allclose`; messages unchanged.
- **Write:** `ColourVolume.to_image()` replaces `GetImageFromArray`; the directory check and partial-file clean-up stay.

## Testing Decisions

- Same seam as before: the `ochre3d` command, run in-process. Tests keep using numpy to build inputs and read outputs.
- Tests whose expected values are 0 or 255 by construction (window ends, fully opaque or transparent voxels, label 0) stay exact. Tests of colour-mapped or blended values allow ±1 per channel.
- Change an expected value only when a run shows it moved, and list every changed expectation in the commit message.

## Out of Scope

- SimpleITK colour map names and `ScalarToRGBColormap`.
- Changes to the command line, help text, colour-map file formats or messages.
- Removing numpy as a dependency.

## Further Notes

- Supersedes the numpy and float64 wording in `.scratch/overlay-compositing/spec.md` (Implementation Decisions); the compositing formulas there still hold.
