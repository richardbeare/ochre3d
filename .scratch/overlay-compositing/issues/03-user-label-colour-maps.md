# 03: User label colour maps from ITK-SNAP label description files

**What to build:** A researcher gives a label overlay its own colour map with `--cmap FILE`, where FILE is an ITK-SNAP label description file, so labels match the colours they set up in ITK-SNAP. Labels the file doesn't list are left transparent, and a warning names them, so leaving labels out of the file is a way to show only some structures.

**Blocked by:** 02 (Label overlays with default colours and the overlay stack).

**Status:** ready-for-agent

- [ ] `--cmap FILE` after `--label` reads an ITK-SNAP label description file: `#` lines are comments; each data line gives index, R, G, B (0–255), alpha, visibility, mesh visibility and a quoted name
- [ ] Only index and R, G, B are used; the file's alpha and visibility columns are ignored and the overlay's `--opacity` applies
- [ ] Label 0 stays transparent even if the file lists a colour for it
- [ ] Label values present in the overlay but missing from the file are transparent, and one warning on standard error lists those values
- [ ] Error naming the file when the colour map file doesn't exist or a data line can't be parsed
- [ ] `--help` describes `--cmap` for label overlays
