# 03: `-s` scale and `-n` nearest neighbour

**What to build:** `-s <scale>` (any positive number) scales every output after spacing correction, rounding sizes to whole pixels (at least 1); `-n` switches spacing correction and scaling from linear to nearest neighbour.

**Status:** done

Blocked by: 01

- [x] `-s 2` doubles each output's size; `-s 0.5` halves it, rounding to whole pixels
- [x] `-s` with zero, a negative or a non-number is an error
- [x] A main option after an output option, and a repeated main option, are errors naming it (moved from 01)
- [x] `--help` lists `-s` and `-n`
- [x] Without `-n` edges blend (linear); with `-n` every pixel is a colour from the input

## Comments

- Implemented test-first through `ochre3d.slicer_cli.main`. `slices.square_pixels` became `slices.resize(picture, scale, nearest)`: one resample does spacing correction and scaling together.
- Sizes round half up (`floor(x + 0.5)`), not Python's round-half-to-even, so 2.5 pixels becomes 3; at least 1 pixel.
- `-s` rejects zero, negatives, non-numbers, `nan` and `inf`.
- Checked against FSL 6's `slicer`: `-s 2` and `-s 0.5` give the same sizes. FSL silently accepts a main option after an output option; ours is an error, as agreed in the spec.
- `-L`, `-u` and `-c` are still unknown options until 06 and 07, which add them to `_MAIN_OPTIONS`.
