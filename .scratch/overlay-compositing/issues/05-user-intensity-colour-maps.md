# 05: User intensity colour maps from colour-stop files

**What to build:** A researcher gives an intensity overlay their own colour map with `--cmap FILE`, where FILE is a colour-stop text file, so figures can match a lab or journal style. When the `--cmap` value names an existing file it's read as colour stops; otherwise it's treated as a matplotlib name as in 04.

**Blocked by:** 04 (Intensity overlays with matplotlib colour maps).

**Status:** ready-for-agent

- [ ] A colour-stop file has one stop per line, `position R G B`, position from 0 to 1 and R, G, B from 0 to 1; `#` lines and blank lines are ignored
- [ ] Colours are interpolated linearly between stops at the overlay's `t` values
- [ ] Error naming the file when positions aren't increasing, don't cover 0 and 1, values are out of range, or a line can't be parsed
- [ ] `--help` describes colour-stop files
