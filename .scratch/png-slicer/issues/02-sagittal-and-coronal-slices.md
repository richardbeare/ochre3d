# 02: Sagittal and coronal slices

**What to build:** `-x` (sagittal) and `-y` (coronal) outputs on the same machinery as 01, in the radiological convention: coronal with superior at the top and the patient's right on the left; sagittal with superior at the top and anterior on the right, as FSL slicer does. Spacing correction uses each plane's own two spacings.

**Status:** done

Blocked by: 01

- [x] `-x` and `-y` place a marker voxel correctly for identity, LPS and permuted direction matrices
- [x] Slice positions count along the input voxel axis picked for that plane
- [x] Spacing correction per plane, e.g. a (1, 1, 3) mm volume gives taller-than-voxel-count coronal and sagittal slices

## Comments

- Implemented test-first through `ochre3d.slicer_cli.main`: `CORONAL` and `SAGITTAL` `Plane` constants and the `-x`/`-y` options; `--help` lists them.
- The spec first said sagittal slices have anterior on the left "as slicer does". Checking against FSL 6's `slicer` (`/usr/local/fsl/bin/slicer`) showed anterior on the *right*; decided to match FSL, and corrected the spec and the glossary's **radiological convention**. FSL's axial and coronal layouts matched ours.
- FSL also pads each slice to a uniform height (a 20-voxel-tall coronal slice of a 30-voxel-deep volume comes out 30 pixels tall). Not copied: `-a` already pads to the tallest slice.
- The direction-matrix, position and per-plane spacing tests passed as soon as they were written, since they reuse 01's machinery; they guard the new plane definitions.
