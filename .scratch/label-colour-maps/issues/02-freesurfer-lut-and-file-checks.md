# 02: FreeSurfer colour tables, format detection and repeated indices

**Status:** ready-for-agent

**What to build:** A researcher gives `--cmap FreeSurferColorLUT.txt` (lines `index Name R G B A`) and gets a keyed label colour map, exactly as for an ITK-SNAP label description file. The first data line decides the format, and every data line must match it. Otherwise the error names the file, the line and both layouts. `A`, alpha and visibility columns are ignored. Label 0 stays transparent. A repeated index in either format is an error that names both line numbers. The missing-label warning is unchanged. Update the help text. See the spec.

**Blocked by:** None (can start immediately).

- [ ] A FreeSurfer-format file colours listed labels; unlisted labels transparent with the existing warning
- [ ] `0 Unknown 0 0 0 0` doesn't draw label 0
- [ ] A file mixing the two formats fails, naming the line and both layouts
- [ ] R, G or B over 255 fails in both formats
- [ ] A repeated index fails in both formats, naming both lines
- [ ] Existing ITK-SNAP file tests pass unchanged
- [ ] Help text updated; tests and ruff pass
