# 06: L/R letters and `-u`

**What to build:** Text drawing with matplotlib's Agg renderer (bundled DejaVu font, white with a dark outline, about 1/12 of slice height, at least 8 px), drawn after scaling. L and R letters at the left and right edges, centred vertically, on every axial and coronal slice, including in `-a` and montages; none on sagittal. `-u` turns them off. In the radiological convention the picture's left edge is R.

**Status:** ready-for-agent

Blocked by: 04, 05

- [ ] Pixels near the left and right edges of axial and coronal outputs change by default and not with `-u`
- [ ] Sagittal outputs are unchanged by the letters
- [ ] Letters appear on each axial and coronal tile of `-a` and montages
- [ ] No new dependency

## Comments
