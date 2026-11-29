# 06: Clipping overlays to a clip mask

**What to build:** A researcher restricts an overlay to a region with `--clip PATH`, so for example fMRI activation shows only inside the left hippocampus. The clip mask is never drawn. `--clip-mode inside` (Duff-Porter In, the default) keeps the overlay inside the region; `--clip-mode outside` (Duff-Porter Out) keeps it outside. The region is the clip mask's non-zero voxels, or the label values given with `--clip-labels`. Tests can use label overlays; clipping applies to any overlay kind. See ADR 0001.

**Blocked by:** 02 (Label overlays with default colours and the overlay stack).

**Status:** ready-for-agent

- [ ] `--clip PATH` after an overlay clips that overlay; the clip mask itself adds no colour
- [ ] `inside` (default): overlay alpha is multiplied by 1 in the region, 0 elsewhere; `outside`: by 0 in the region, 1 elsewhere
- [ ] With no `--clip-labels`, the region is every non-zero voxel; `--clip-labels V [V ...]` makes the region the voxels with those values
- [ ] The same file can be both a displayed label overlay and another overlay's clip mask
- [ ] Clip masks must be integer-valued (whole-number floating-point accepted), single-component 3D and on the base image's grid; errors name the file otherwise
- [ ] Error when `--clip-mode` or `--clip-labels` is given without `--clip` for that overlay, or `--clip` is given twice for one overlay
- [ ] `--help` describes `--clip`, `--clip-mode` and `--clip-labels`
