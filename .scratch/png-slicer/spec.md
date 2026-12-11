# Spec: ochre3d-slicer, PNG slices of a colour volume

Status: done

## Problem Statement

ochre3d writes a **colour volume** that can be viewed in ITK-SNAP, but figures, reports and quality-control pages need flat pictures. Researchers used to FSL's `slicer` expect one command that cuts named slices, or a **montage** of slices, out of a volume and writes them as image files. Running `slicer` on a colour volume doesn't work (it expects scalar images and a lookup table), and taking screenshots by hand is slow and can't be repeated.

## Solution

A second command in the package, `ochre3d-slicer`, modelled on FSL `slicer`: one colour volume in, any number of PNG outputs. It keeps slicer's syntax and output options. It drops everything about intensity display (`-l`, `-i`) and the edge overlay (`input2`, `-e`, `-t`), because colouring and compositing are ochre3d's job. Slices are taken in physical orientation, shown in the **radiological convention**, and corrected for voxel spacing.

## User Stories

1. As a researcher, I want `ochre3d-slicer vol.nii.gz -z 0.5 axial.png` to write the middle axial slice of a colour volume as a PNG, so that I can put an ochre3d result in a figure.
2. As an FSL user, I want the same option names and order as `slicer`, so that I can adapt my existing scripts.
3. As a researcher, I want `-x`, `-y` and `-z` to give sagittal, coronal and axial slices of the patient whatever the image's direction matrix, so that DICOM-derived (LPS) and FSL-style (RAS) volumes give the same pictures.
4. As a researcher, I want slices shown in the radiological convention, so that they match clinical viewers.
5. As a researcher, I want a slice position given as a fraction (`0.4`) or as a slice number (`-30`), so that I can pick slices the way slicer does.
6. As a researcher, I want a slice number to be the same voxel index ITK-SNAP shows, so that I can find the slice again in ITK-SNAP.
7. As a researcher, I want anisotropic voxels corrected, so that a 1×1×3 mm volume doesn't look squashed.
8. As a researcher, I want `-s` to scale every output, and `-n` to use nearest neighbour instead of linear interpolation, so that I can control size and sharpness.
9. As a researcher, I want `-a` to give the middle sagittal, coronal and axial slices in one PNG, so that I get a quick overview.
10. As a researcher, I want `-A` (every axial slice) and `-S` (every n-th axial slice) montages no wider than a given width, so that I can check a whole volume at a glance.
11. As a researcher, I want an R marking the patient's right on axial and coronal slices, as FSL slicer draws it, turned off with `-u`, so that left and right can't be confused.
12. As a researcher, I want `-L` to label each slice with its slice number, and `-c` to put a red dot at the top right, as slicer does.
13. As a researcher, I want a clear error, and no files written, when the input isn't a colour volume or any option or output is wrong, so that a script never leaves half its pictures behind.

## Implementation Decisions

- **Entry point.** `[project.scripts] ochre3d-slicer = ochre3d.slicer_cli:main` (module names are up to the implementer). `ochre3d` itself is unchanged.
- **Command line.** `ochre3d-slicer <input> [main options] [output options]...`, read by hand in order like `arguments.py` (single dash, case-sensitive). Main options: `-L`, `-s <scale>`, `-n`, `-u`, `-c`, each at most once. Output options: `-x/-y/-z <slice> <png>`, `-a <png>`, `-A <width> <png>`, `-S <sample> <width> <png>`, any number, at least one. A main option after the first output option is an error naming it. `-l`, `-i`, `-e`, `-t` and a second input are unknown options. With no arguments, `-h` or `--help`, print usage and exit 0. Errors use `OchreError` and the `ochre3d-slicer: error:` prefix, exit status as ochre3d's.
- **Input.** Must read as a 3D image with 3 components of unsigned 8-bit type. Anything else (scalar, RGBA, 2D, 4D, other pixel types) is an error saying a colour volume made by ochre3d is expected.
- **Orientation.** Each anatomical axis (L–R, P–A, I–S) maps to the input voxel axis closest to it by the direction matrix (the permutation and flips `DICOMOrientImageFilter` picks). Oblique images are not resampled. `-x` cuts across L–R (sagittal), `-y` across P–A (coronal), `-z` across I–S (axial). Display in the radiological convention: axial and coronal have the patient's right on the picture's left; sagittal has anterior on the right, as FSL slicer does (checked against FSL 6's `slicer`; most DICOM viewers and ITK-SNAP put it on the left); superior at the top of coronal and sagittal; anterior at the top of axial. No neurological option.
- **Slice position.** `<slice>` > 0 is a fraction: index = floor(fraction × size), capped at size − 1; fractions must be < 1 or exactly 1. `<slice>` < 0 is a slice number, −`<slice>` counting from 0. Both count along the *input's* voxel axis picked for that plane, not the flipped display order. `0`, a fraction above 1, a non-whole negative number or a slice number past the last slice are errors.
- **Spacing correction and scale.** Each slice is resampled in-plane so that pixels are square at the smallest of its two in-plane spacings, then scaled by `-s` (any positive number, default 1), rounding sizes to whole pixels, at least 1. Linear interpolation per channel by default; nearest neighbour with `-n`.
- **`-a`.** The slices at fraction 0.5 for sagittal, coronal, axial, side by side in that order, each centred vertically on a black background as tall as the tallest; with an odd difference the extra row goes below, as FSL slicer does.
- **Montages.** `-A <width>` uses every axial slice; `-S <sample> <width>` every `<sample>`-th (whole number ≥ 1), starting at the most inferior. Slices go inferior to superior by physical direction, left to right in rows from the top-left. Columns = max(1, floor(width / slice width)), where slice width is after spacing correction and scaling; the montage is only as wide as the columns used. Black background. `-S` includes the last sampled slice whatever the width; FSL 6's `slicer` shows only floor(slices / sample) slices, or fills the last row's free slots, depending on the width, which is not copied.
- **Annotations** follow FSL slicer's layout but are drawn readably: FSL 6 uses fixed 5-pixel bitmaps that don't grow with `-s`; ours are drawn after scaling, with matplotlib's Agg renderer and its bundled DejaVu font (no new dependency), as white text with a dark outline, about 1/12 of the slice's height and at least 8 px. Each slice is annotated before it is placed in `-a` or a montage, so annotations sit on the slice, not on padding.
  - A single "R" at the bottom-left of each axial and coronal slice (the patient's right, in the radiological convention), including in `-a` and montages, as FSL draws it. No "L", and nothing on sagittal. `-u` turns it off.
  - `-L`: a label at the top-left of each slice, including all three of `-a` and each montage tile, in FSL's form: the plane's option letter and the slice number (the input voxel index), e.g. `Z=7`, `X=32`. The letter names the plane (`-x`, `-y`, `-z`), not a voxel axis, so it stays right for permuted volumes.
  - `-c`: one red dot at the top-right of each PNG, once even in `-a` and montages, as FSL draws it; its diameter follows the text-size rule for one slice's height (the tallest, for `-a`), so a tall montage doesn't get a huge dot.
- **Writing.** Every output filename must end in `.png` (case ignored) and its directory must exist; all outputs are checked before any slice is cut, so a bad output means no files are written. PNGs are 8-bit RGB without alpha, written with SimpleITK. Existing files are overwritten.

## Testing Decisions

- Seam: the `ochre3d-slicer` `main` run in-process on tiny synthetic colour volumes built per test, asserting pixel RGB values and sizes of the written PNGs (read back with SimpleITK), exit status and stderr text.
- Orientation tests use volumes with one distinctly coloured voxel near a known physical corner, with identity, LPS-flipped and permuted direction matrices, asserting where it lands in the picture.
- Spacing tests use spacings such as (1, 1, 3) where sizes can be worked out by hand. Interpolated values are compared within ±1 per channel as elsewhere.
- Annotation tests check only that pixels in the expected region change (and don't without the option), not exact glyphs.

## Out of Scope

- Lookup tables (`-l`), intensity ranges (`-i`), and scalar or greyscale input.
- The edge overlay (`input2`, `-e`, `-t`); edges, if wanted, would be a new kind of ochre3d overlay.
- A neurological display option.
- Montages of sagittal or coronal slices.
- Slice positions in millimetres; resampling oblique images onto anatomical planes.
- Output formats other than PNG; transparency.
