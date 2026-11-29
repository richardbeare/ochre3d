# 02: Label overlays with default colours and the overlay stack

**What to build:** A researcher adds one or more label overlays with `--label PATH`, each optionally followed by `--opacity`, and they are composited onto the base image with Duff-Porter Over in the order given, later overlays on top. Each label overlay uses ITK-SNAP's default label colour table (label 0 transparent, cycling past the end of the table). This ticket brings in the order-sensitive argument parsing (options apply to the overlay just before them; `--window` belongs to the base image and comes before the first overlay) and the validation that every overlay shares the base image's grid. See ADR 0001 and the spec's compositing arithmetic.

**Blocked by:** 01 (Base image to a windowed greyscale colour volume).

**Status:** ready-for-agent

- [x] `--label PATH` adds a label overlay; label 0 is transparent, every other label is coloured from ITK-SNAP's default label colour table indexed by label value, cycling when labels exceed the table
- [x] The ITK-SNAP default label colour table is taken from ITK-SNAP's source or documentation (not from memory), with its source recorded in a comment beside it
- [x] `--opacity` sets the overlay's constant opacity (default 1.0); a coloured voxel becomes `C × a + R × (1 - a)` over the result `R` so far
- [x] Any number of overlays; later overlays sit on top of earlier ones where they overlap
- [x] Transparent overlay voxels leave the result beneath unchanged
- [x] A binary mask given with `--label` shows in a single colour
- [x] Label images of integer pixel type are accepted; floating-point label images are accepted when every voxel is a whole number, rejected otherwise with an error naming the file
- [x] Error naming the file and the mismatching property when an overlay's size, spacing, origin or direction doesn't match the base image (spacing, origin, direction compared within a small tolerance)
- [x] Error naming the file when an overlay isn't a single-component 3D image or can't be read
- [x] Error when an overlay option (e.g. `--opacity`) comes before any overlay, or `--window` comes after an overlay
- [x] Error when the same option is given twice for one overlay
- [x] Error when opacity is outside 0 to 1
- [x] `--help` describes `--label` and `--opacity` and the ordering rule

## Comments

- Implemented. ITK-SNAP colours taken from `Logic/Common/ColorLabelTable.cxx` at commit 85dd745 (label i > 0 uses entry (i - 1) % 130). Beyond the checklist: negative labels and labels of 2**63 or more are rejected naming the file (ITK-SNAP has no negative labels); an option given where a value is expected (e.g. `--label --opacity 0.5`) is reported as the missing value.
