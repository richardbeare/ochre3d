# 03: User label colour maps from ITK-SNAP label description files

**What to build:** A researcher gives a label overlay its own colour map with `--cmap FILE`, where FILE is an ITK-SNAP label description file, so labels match the colours they set up in ITK-SNAP. Labels the file doesn't list are left transparent, and a warning names them, so leaving labels out of the file is a way to show only some structures.

**Blocked by:** 02 (Label overlays with default colours and the overlay stack).

**Status:** ready-for-agent

- [x] `--cmap FILE` after `--label` reads an ITK-SNAP label description file: `#` lines are comments; each data line gives index, R, G, B (0–255), alpha, visibility, mesh visibility and a quoted name
- [x] Only index and R, G, B are used; the file's alpha and visibility columns are ignored and the overlay's `--opacity` applies
- [x] Label 0 stays transparent even if the file lists a colour for it
- [x] Label values present in the overlay but missing from the file are transparent, and one warning on standard error lists those values
- [x] Error naming the file when the colour map file doesn't exist or a data line can't be parsed
- [x] `--help` describes `--cmap` for label overlays

## Comments

- Implemented. The reader follows ITK-SNAP's `ColorLabelTable::LoadFromFile`/`SaveToFile` (commit 85dd745): Windows line endings and a missing closing quote on the name are accepted, the file is read as Latin-1 so names in any encoding work, and a repeated index takes the last line. Beyond the checklist: R, G, B above 255 are a parse error (ITK-SNAP silently wraps them); `--cmap` before any overlay or twice for one overlay are errors, like `--opacity`.
