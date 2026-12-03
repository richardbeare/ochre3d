# 02: FreeSurfer colour tables, format detection and repeated indices

**Status:** ready-for-agent

**What to build:** A researcher gives `--cmap FreeSurferColorLUT.txt` (lines `index Name R G B A`) and gets a keyed label colour map, exactly as for an ITK-SNAP label description file. The first data line decides the format, and every data line must match it. Otherwise the error names the file, the line and both layouts. `A`, alpha and visibility columns are ignored. Label 0 stays transparent. A repeated index in either format is an error that names both line numbers. The missing-label warning is unchanged. Update the help text. See the spec.

**Blocked by:** None (can start immediately).

- [x] A FreeSurfer-format file colours listed labels; unlisted labels transparent with the existing warning
- [x] `0 Unknown 0 0 0 0` doesn't draw label 0
- [x] A file mixing the two formats fails, naming the line and both layouts
- [x] R, G or B over 255 fails in both formats
- [x] A repeated index fails in both formats, naming both lines
- [x] Existing ITK-SNAP file tests pass unchanged
- [x] Help text updated; tests and ruff pass

## Comments

- Implemented. All 159 tests pass. `read_label_file` returns the data lines in file order as `LabelFileLine(number, index, colour)`. The first data line picks the format from `_LABEL_FILE_FORMATS`. `keyed_label_colour_map` turns those lines into index → colour and rejects a repeated index. Ticket 03 can read the same lines in order for `--cycle`.
- Every file error ends with both layouts and the 0–255 range. Its first part says what went wrong: the line is in neither format, is not in the format of the first data line, or has a colour above 255.
- Tested on FreeSurfer's own `distribution/FreeSurferColorLUT.txt` (dev branch, 2,036 lines, downloaded on 2026-12-03). It reads 1,813 entries with no repeated index, and 17 → (220, 216, 20).
- The unknown-name error now says "neither an existing ITK-SNAP or FreeSurfer label file nor a label colour map name".
