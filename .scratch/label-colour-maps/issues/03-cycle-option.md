# 03: `--cycle`: read a label file as a cyclic colour map

**Status:** ready-for-agent

**What to build:** A researcher adds `--cycle` after a label overlay's `--cmap FILE`, and the file's colours are used in line order as a cyclic label colour map: label `v` takes the `((v−1) % n)`-th non-zero-index line. Index-0 lines are skipped, and the other indices are ignored, so repeated indices are allowed here and there is no missing-label warning. This works for ITK-SNAP and FreeSurfer files. `--cycle` is a flag overlay option, at most once per overlay. It is an error on an intensity overlay, on a label overlay without `--cmap`, with a built-in name, or with a file that has no non-zero-index line. Update the help text. See the spec.

**Blocked by:** 01 (Named cyclic colour maps), 02 (FreeSurfer colour tables).

- [x] An ITK-SNAP file with indices 5, 9, 2 (in that order) gives labels 1, 2, 3 those three colours in file order, and label 4 the first colour again
- [x] Same for a FreeSurfer file; a leading `0 Unknown` line is skipped
- [x] A repeated index doesn't fail under `--cycle`; no missing-label warning
- [x] Each misuse of `--cycle` fails with a clear message
- [x] Help text updated; tests and ruff pass

## Comments

- Implemented. All 173 tests pass. `--cycle` sets `LabelOverlay.cycle`. Misuse the parser can catch fails while arguments are read: `--cycle` on an intensity overlay, without `--cmap`, given twice, or before any overlay. Whether `--cmap` names an existing file is checked when colouring, the same way it is for any label `--cmap`, so `--cycle` with a name or a missing file fails there, quoting the value.
- `cyclic_label_colour_map` takes `read_label_file`'s lines, skips index 0, and passes the colours to `cyclic_label_colours`. A cyclic reading never builds a keyed map, so repeated indices and the missing-label warning don't come into it.
