# Spec: Resampling overlays and clip masks onto the base image's grid

Status: ready-for-agent

## Problem Statement

ochre3d stops with an error when an overlay or clip mask isn't on the base image's **grid** (`images.check_same_grid`). Researchers routinely have images that are already registered but stored on different grids: a 3 mm fMRI map on a 1 mm T1, a segmentation cropped to the brain, a mask saved at a different orientation. Today they must resample every such image themselves before ochre3d will accept it.

## Solution

Every overlay and clip mask whose grid differs from the base image's is **resampled** onto the base image's grid by physical position, assuming it is already registered, and ochre3d prints a note naming the file. The colour volume stays on the base image's grid. See ADR 0003.

## User Stories

1. As a researcher, I want an overlay with a different spacing, origin, direction or size from the base image to be resampled onto the base image's grid, so that I can composite registered images without resampling them myself.
2. As a researcher, I want a clip mask on a different grid to be resampled too, so that I can clip with a mask saved at any resolution.
3. As a researcher, I want a note naming each resampled file, so that I know which inputs were changed to fit.
4. As a researcher, I want label overlays and clip masks resampled by nearest neighbour, so that label values never blend into values that mean nothing.
5. As a researcher, I want intensity overlays resampled linearly, so that a low-resolution map looks smooth on a high-resolution scan.
6. As a researcher, I want base-image voxels outside an overlay's extent to show the base image unchanged, and voxels outside a clip mask's extent to count as outside its region, so that a cropped image doesn't paint or clip anything beyond its own field of view.
7. As a researcher, I want an error naming the file when an overlay or clip mask doesn't overlap the base image at all, so that I notice a wrong file or coordinate frame.
8. As a researcher, I want a warning naming any label that disappears when an overlay or clip mask is resampled, so that a small structure doesn't vanish from my figure unnoticed.

## Implementation Decisions

- **When to resample.** An image is resampled when its size differs from the base image's, or its spacing, origin or direction differs beyond the current tolerance (`GRID_TOLERANCE`, 1e-5). Within the tolerance it takes the base image's grid information exactly (`CopyInformation`), silently, as now. This replaces the grid check in `cli._read_on_base_grid`; its errors go away.
- **How.** `sitk.Resample` onto the base image with the identity transform. Nearest-neighbour for label overlays and clip masks; linear for intensity overlays. Default value 0 outside the image's extent. The output pixel type is the input's (labels must not be cast to float before checks; intensity overlays are Float32 as now).
- **Note.** Printed once per use of a resampled file (a file given twice, such as one clip mask for two overlays, is noted twice) to standard error as `ochre3d: note: resampling <role> <path> onto the base image's grid`, where role is `label overlay`, `intensity overlay` or `clip mask`. `note:` is a new prefix alongside `warning:` and `error:`.
- **No overlap.** The error fires when no base-image voxel centre falls inside the image's extent: the region covered by its voxels (each voxel centre plus or minus half a voxel along each axis). One way: resample a constant image of ones by nearest neighbour with default 0 and check whether any voxel is 1. Message names role and path, e.g. `clip mask mask.nii.gz does not overlap the base image`.
- **Clip masks outside their extent are outside the region**, even when `--clip-labels` includes 0. The coverage image from the no-overlap check gives the extent; the region is the chosen voxels and the coverage.
- **Value checks on the original image.** The whole-number, int64-range and non-negative checks, and the warning about labels missing from the colour map, run on the image as read, before resampling.
- **Lost labels.** After nearest-neighbour resampling, any non-zero label present in the original label overlay but absent from the resampled one is named in a warning: `ochre3d: warning: label overlay <path> loses labels in resampling onto the base image's grid: 7, 12`. For a clip mask, the same warning covers only its chosen `--clip-labels` values (or, without `--clip-labels`, the case where its non-zero voxels disappear entirely).
- **Intensity overlays are resampled, then coloured exactly as today.** The colour-map range and the shown voxels (non-zero, not NaN) come from the resampled image. The fringe of small values at edges, the lowered range, and NaN spreading to its interpolated neighbours are accepted (ADR 0003).
- **Help text.** `--help` no longer says overlays and clip masks must be on the base image's grid; it says an image on a different grid is resampled onto it (nearest neighbour for labels and clip masks, linear for intensity overlays), assuming it is registered. Lines stay within 88 characters.
- **Amends** `.scratch/overlay-compositing/spec.md`: user story 46, the "Grid check" decision, and the resampling item in Out of Scope.

## Testing Decisions

- Same seam as before: the `ochre3d` command run in-process, tiny synthetic inputs built per test with hand-chosen values and grids, assertions on voxel RGB values, the output's grid, exit status and stderr text.
- Pick grids whose resampling is easy to work out by hand: e.g. a 2×2×2 overlay at spacing 2 on a 4×4×4 base at spacing 1 (each overlay voxel covers a 2×2×2 block under nearest neighbour), an origin shift of whole base voxels, a direction flip, and an overlay smaller than the base to test "outside the extent".
- Linear-interpolation expectations come from hand-worked values at points where only two source voxels contribute; compare within ±1 per channel as elsewhere.
- Replace the existing grid-mismatch rejection tests in `tests/test_overlay_errors.py` with resampling tests; keep the within-tolerance test.

## Out of Scope

- Registration or transform files: inputs are assumed registered.
- Resampling the base image, or choosing an output grid other than the base image's.
- A command-line option to choose the interpolation.
- Colour-map range from the original intensity overlay, or colouring before resampling (rejected in ADR 0003).
- Special handling of NaN when resampling.
