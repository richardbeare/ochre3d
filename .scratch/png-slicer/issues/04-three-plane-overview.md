# 04: `-a` three-plane overview

**What to build:** `-a <png>` writes the slices at fraction 0.5 for sagittal, coronal and axial side by side in that order, each centred vertically on a black background as tall as the tallest, after spacing correction and `-s`.

**Status:** done

Blocked by: 02, 03

- [x] Width is the sum of the three slice widths; height is the tallest
- [x] Shorter slices are centred vertically with black above and below
- [x] Order is sagittal, coronal, axial

## Comments

- Implemented test-first through `ochre3d.slicer_cli.main`: an `Overview` output in `slicer_arguments.py`, `slices.side_by_side`, and `_picture`/`_slice` in `slicer_cli.py` so `-a` reuses the single-slice path (spacing correction, `-s`, `-n`).
- Checked against FSL 6's `slicer -a`: same order, same centring, and with an odd height difference the extra row goes below (top padding = floor(difference / 2)); added to the spec. On a 4 by 7 by 12 test volume our `-a` output matched FSL's layout pixel for pixel.
- The spacing-and-scale test passed as soon as it was written, since `-a` reuses `_slice`.
