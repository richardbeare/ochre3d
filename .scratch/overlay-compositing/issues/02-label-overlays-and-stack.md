# 02: Label overlays with default colours and the overlay stack

**What to build:** A researcher adds one or more label overlays with `--label PATH`, each optionally followed by `--opacity`, and they are composited onto the base image with Duff-Porter Over in the order given, later overlays on top. Each label overlay uses ITK-SNAP's default label colour table (label 0 transparent, cycling past the end of the table). This ticket brings in the order-sensitive argument parsing (options apply to the overlay just before them; `--window` belongs to the base image and comes before the first overlay) and the validation that every overlay shares the base image's grid. See ADR 0001 and the spec's compositing arithmetic.

**Blocked by:** 01 (Base image to a windowed greyscale colour volume).

**Status:** ready-for-agent

- [ ] `--label PATH` adds a label overlay; label 0 is transparent, every other label is coloured from ITK-SNAP's default label colour table indexed by label value, cycling when labels exceed the table
- [ ] The ITK-SNAP default label colour table is taken from ITK-SNAP's source or documentation (not from memory), with its source recorded in a comment beside it
- [ ] `--opacity` sets the overlay's constant opacity (default 1.0); a coloured voxel becomes `C × a + R × (1 - a)` over the result `R` so far
- [ ] Any number of overlays; later overlays sit on top of earlier ones where they overlap
- [ ] Transparent overlay voxels leave the result beneath unchanged
- [ ] A binary mask given with `--label` shows in a single colour
- [ ] Label images of integer pixel type are accepted; floating-point label images are accepted when every voxel is a whole number, rejected otherwise with an error naming the file
- [ ] Error naming the file and the mismatching property when an overlay's size, spacing, origin or direction doesn't match the base image (spacing, origin, direction compared within a small tolerance)
- [ ] Error naming the file when an overlay isn't a single-component 3D image or can't be read
- [ ] Error when an overlay option (e.g. `--opacity`) comes before any overlay, or `--window` comes after an overlay
- [ ] Error when the same option is given twice for one overlay
- [ ] Error when opacity is outside 0 to 1
- [ ] `--help` describes `--label` and `--opacity` and the ordering rule
