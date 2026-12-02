# Image data stays in SimpleITK; intensity colours via a 256-entry table and LabelToRGB

ochre3d already uses SimpleITK to read and write images, so all voxel work (windowing, colour lookup, clipping, Over compositing, value checks) is done with SimpleITK filters and image arithmetic in Float32, and image data is never converted to or from numpy arrays. numpy stays for small colour tables only. SimpleITK has no float lookup-table filter, so every intensity colour map (a matplotlib name or a colour-stop file) is sampled into a 256-entry 8-bit table; the overlay's colour-map position is turned into an index 0–255 and coloured with `LabelToRGB`. That filter is meant for labels, but it is the one SimpleITK filter that takes a custom colour table. Output may differ from the earlier numpy version by about one 8-bit step.

## Considered Options

- **`ScalarToRGBColormap`**: rejected; SimpleITK exposes only its 14 built-in maps (the custom colour map is ITK C++ only), and it always scales to the image's own min–max, which doesn't fit the overlay's position rule (lowest non-zero value to highest, zero voxels transparent). SimpleITK colour map names are therefore not offered; matplotlib covers all but OverUnder.
- **Piecewise-linear arithmetic per channel** (`c₀ + Σ Δcᵢ · Clamp((t − pᵢ)/(pᵢ₊₁ − pᵢ), 0, 1)`): exact interpolation, but each segment costs about 0.06 s per channel on a 256³ volume, so a 256-colour map like viridis takes about 47 s unless its stops are first thinned. The table lookup takes about 0.09 s for any map.
- **`Resample` through a displacement field into a 1D colour image**: interpolates between table entries, but needs a 3-vector field per voxel and is hard to follow.
- **Float64 arithmetic** to match the numpy version exactly: rejected for half the memory; exact output was not a requirement.

## Consequences

- `LabelToRGB` colours label `p` with table entry `p % n`, while ITK-SNAP's default table starts at label 1, so the table is rotated by one entry (last entry first). Prepending a dummy entry for label 0 would be wrong: it would make the colours cycle every n + 1 labels.
- Tests compare colour-mapped voxels within ±1 per channel.
