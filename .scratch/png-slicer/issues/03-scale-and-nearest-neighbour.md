# 03: `-s` scale and `-n` nearest neighbour

**What to build:** `-s <scale>` (any positive number) scales every output after spacing correction, rounding sizes to whole pixels (at least 1); `-n` switches spacing correction and scaling from linear to nearest neighbour.

**Status:** ready-for-agent

Blocked by: 01

- [ ] `-s 2` doubles each output's size; `-s 0.5` halves it, rounding to whole pixels
- [ ] `-s` with zero, a negative or a non-number is an error
- [ ] A main option after an output option, and a repeated main option, are errors naming it (moved from 01)
- [ ] `--help` lists `-s` and `-n`
- [ ] Without `-n` edges blend (linear); with `-n` every pixel is a colour from the input

## Comments
