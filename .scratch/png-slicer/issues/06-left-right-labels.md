# 06: The R letter and `-u`

**What to build:** Text drawing with matplotlib's Agg renderer (bundled DejaVu font, white with a dark outline, about 1/12 of slice height, at least 8 px), drawn after scaling. A single "R" at the bottom-left of every axial and coronal slice, as FSL slicer draws it (the patient's right, in the radiological convention), including in `-a` and on each montage tile; none on sagittal. `-u` turns it off. Each slice is annotated before it joins `-a` or a montage. Decided after checking FSL 6: FSL's layout, but readable text that grows with the picture instead of FSL's fixed 5-pixel bitmap.

**Status:** done

Blocked by: 04, 05

- [x] Pixels at the bottom-left of axial and coronal outputs change by default (white text, dark outline) and not with `-u`; the rest of the slice is unchanged
- [x] Sagittal outputs are unchanged
- [x] The letter grows with the picture (about 1/12 of its height, at least 8 px)
- [x] The letter appears on each axial and coronal slice of `-a` and on each montage tile
- [x] `--help` lists `-u`
- [x] No new dependency

## Comments

- Checked FSL 6's `slicer` first: one fixed 5 by 4 pixel white "R" at the bottom-left of axial and coronal slices (each montage tile, and in `-a`), none on sagittal, the same size at `-s 3`; `-L` numbers and the `-c` cross are fixed-size bitmaps too. The spec's L and R at both edges didn't match, so the user chose FSL's layout with readable text (option 2); spec and 07 updated.
- Implemented test-first through `ochre3d.slicer_cli.main`. New `annotations.py`: `text_height` (1/12 of the picture's height, at least 8 px, as capital height), `with_right_marker`, and a matplotlib Agg text layer (DejaVu Sans bold, white, black stroke at least 2 px) alpha-composited onto the slice. 07 can reuse `_text_overlay` for slice numbers.
- Each slice is annotated after `resize` and before `side_by_side`/`tiled`, in `slicer_cli._annotated`, so the R sits on the slice, never on padding, and stays sharp under `-s`.
- The R is on by default, so earlier tests that check exact pixel colours now pass `-u`; it was added to every test written before this issue, not only the six that failed, since the others passed only because the letter missed the pixels they check.
- The coronal, sagittal, `-a` and montage tests passed as soon as they were written: the plane rule and per-slice annotation went in with the first green step.
