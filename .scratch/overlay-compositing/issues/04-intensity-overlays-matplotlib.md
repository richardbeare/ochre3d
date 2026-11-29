# 04: Intensity overlays with matplotlib colour maps

**What to build:** A researcher adds an already-thresholded functional map with `--intensity PATH`, and its non-zero voxels are coloured with a colour map running from the map's lowest non-zero value to its highest value; zero voxels are transparent. `hot` is the default and `--cmap NAME` accepts any matplotlib colour map name. Intensity overlays join the same overlay stack as label overlays, with `--opacity`. Adds the matplotlib dependency (colour data only, no display backend).

**Blocked by:** 02 (Label overlays with default colours and the overlay stack).

**Status:** ready-for-agent

- [ ] `--intensity PATH` adds an intensity overlay; voxels with value 0 are transparent
- [ ] Non-zero voxel `v` is coloured at `t = (v - min_nonzero) / (max - min_nonzero)`, with `t = 1` when only one non-zero value is present
- [ ] Default colour map is `hot`; `--cmap NAME` accepts any matplotlib colour map name
- [ ] Error for an unknown colour map name, listing the suggested names `hot`, `autumn`, `winter`, `cool`, `viridis`
- [ ] Intensity and label overlays stack together in the order given, with `--opacity` applying as for label overlays
- [ ] Same grid, single-component 3D and readability checks as label overlays
- [ ] Runs with no display available
- [ ] Expected colours in tests come from known reference values (e.g. `hot` endpoints), not from the same lookup the code uses
- [ ] `--help` describes `--intensity`, its `--cmap` and the suggested names
