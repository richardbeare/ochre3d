# 07: `-L` slice numbers and `-c` red dot

**What to build:** `-L` draws each slice's number (the input voxel index along its plane's axis) at its top-left, including each montage tile and each slice of `-a`, using the text drawing from 06. `-c` puts one red dot at the top-right of each PNG. Both follow FSL slicer's layout, with 06's readable text size rather than FSL's fixed 5-pixel bitmaps.

**Status:** ready-for-agent

Blocked by: 06

- [ ] With `-L` the top-left region of each slice or tile changes; without it, it doesn't
- [ ] The drawn number is the input voxel index (check via the number rendered for a known slice, e.g. by comparing with text rendered directly)
- [ ] With `-c` a red pixel cluster appears at the top-right of every output, once per PNG

## Comments
