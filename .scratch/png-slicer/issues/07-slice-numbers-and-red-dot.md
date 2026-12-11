# 07: `-L` slice numbers and `-c` red dot

**What to build:** `-L` draws each slice's number (the input voxel index along its plane's axis) at its top-left, including each montage tile and each slice of `-a`, using the text drawing from 06. `-c` puts one red dot at the top-right of each PNG. Both follow FSL slicer's layout, with 06's readable text size rather than FSL's fixed 5-pixel bitmaps.

**Status:** done

Blocked by: 06

- [x] With `-L` the top-left region of each slice or tile changes; without it, it doesn't
- [x] The drawn number is the input voxel index: a slice of a volume whose voxel axis runs inferior is labelled exactly like the same voxel index of a plain volume, and differently from the same display position
- [x] With `-c` a red pixel cluster appears at the top-right of every output, once per PNG

## Comments

- Checked FSL 6's `slicer` first: `-L` writes `Z=7`, `X=32` and so on at the top-left of every slice, including all three of `-a` (sagittal too) and each montage tile; `-c` draws one red mark per PNG at the top-right, even in `-a` and montages. Adopted FSL's `Z=7` form (recorded in the spec), with the letter from our `-x`/`-y`/`-z` options.
- Implemented test-first through `ochre3d.slicer_cli.main`: `annotations.with_slice_label` (reusing 06's text layer) and `annotations.with_red_dot` (an antialiased numpy disc, no matplotlib needed). Labels are drawn per slice in `_annotated`; the dot is drawn once on the laid-out picture in `_picture`, sized from the height of one slice, which `_laid_out` returns alongside the picture.
- The number test avoids comparing against text rendered by the code under test: it checks that a slice of a flipped volume is labelled exactly like the same voxel index of a plain volume, and unlike the same display position.
- The first `-a` label test used a 48-pixel-wide sagittal slice; `X=32` at 8 px is about 30 px wide, more than the "top-left quarter" the test allowed, so the test volume was widened. The code was right.
- `--help` lists `-L` and `-c`; the usage line now wraps to stay within 88 characters.
