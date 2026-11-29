# 04: Intensity overlays with matplotlib colour maps

**What to build:** A researcher adds an already-thresholded functional map with `--intensity PATH`, and its non-zero voxels are coloured with a colour map running from the map's lowest non-zero value to its highest value; zero voxels are transparent. `hot` is the default and `--cmap NAME` accepts any matplotlib colour map name. Intensity overlays join the same overlay stack as label overlays, with `--opacity`. Adds the matplotlib dependency (colour data only, no display backend).

**Blocked by:** 02 (Label overlays with default colours and the overlay stack).

**Status:** ready-for-agent

- [x] `--intensity PATH` adds an intensity overlay; voxels with value 0 are transparent
- [x] Non-zero voxel `v` is coloured at `t = (v - min_nonzero) / (max - min_nonzero)`, with `t = 1` when only one non-zero value is present
- [x] Default colour map is `hot`; `--cmap NAME` accepts any matplotlib colour map name
- [x] Error for an unknown colour map name, listing the suggested names `hot`, `autumn`, `winter`, `cool`, `viridis`
- [x] Intensity and label overlays stack together in the order given, with `--opacity` applying as for label overlays
- [x] Same grid, single-component 3D and readability checks as label overlays
- [x] Runs with no display available
- [x] Expected colours in tests come from known reference values (e.g. `hot` endpoints), not from the same lookup the code uses
- [x] `--help` describes `--intensity`, its `--cmap` and the suggested names

## Comments

- Implemented. matplotlib is used only through `matplotlib.colormaps` (no pyplot), imported only when an intensity overlay is present. Beyond the checklist: NaN voxels are transparent and ignored by the value range, like zero. Negative values follow the spec's formula as written (they take part in the range); a test pins that, so revisit it if negative-value handling is ever added.
