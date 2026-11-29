# 05: User intensity colour maps from colour-stop files

**What to build:** A researcher gives an intensity overlay their own colour map with `--cmap FILE`, where FILE is a colour-stop text file, so figures can match a lab or journal style. When the `--cmap` value names an existing file it's read as colour stops; otherwise it's treated as a matplotlib name as in 04.

**Blocked by:** 04 (Intensity overlays with matplotlib colour maps).

**Status:** ready-for-agent

- [x] A colour-stop file has one stop per line, `position R G B`, position from 0 to 1 and R, G, B from 0 to 1; `#` lines and blank lines are ignored
- [x] Colours are interpolated linearly between stops at the overlay's `t` values
- [x] Error naming the file when positions aren't increasing, don't cover 0 and 1, values are out of range, or a line can't be parsed
- [x] `--help` describes colour-stop files

## Comments

- Implemented. "Increasing" is taken as strictly increasing, so two stops at the same position (a hard colour edge) are rejected; say if hard edges should be allowed. Colours are interpolated exactly between stops (not quantised to 256 levels like matplotlib maps). Inline comments after a stop (`0 0 0 1  # blue`) aren't supported, only whole `#` lines. A `--cmap` value naming an existing file always wins over a matplotlib name of the same spelling.
