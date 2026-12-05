# Overlays and clip masks are resampled onto the base image's grid automatically

An overlay or clip mask whose grid differs from the base image's is resampled onto the base image's grid by physical position, with a note naming the file, instead of being rejected. The grid-mismatch error never caught the misalignment it was meant to guard against (two unregistered images on the same grid pass it), while it blocked the common case of images that are already registered but have different grids, such as a 3 mm fMRI map on a 1 mm T1. ochre3d assumes inputs are registered: it applies no transforms, and the colour volume always stays on the base image's grid. Label overlays and clip masks use nearest-neighbour interpolation, intensity overlays linear. The only grid error left is an overlay or clip mask that doesn't overlap the base image at all.

## Considered Options

- **Opt-in flag, keeping the grid error as the default**: rejected; the error protects against nothing that resampling by physical position gets wrong, and a flag per overlay is tedious for the common case.
- **Silent resampling**: rejected; a note keeps a resampled input visible, since resampling changes what the overlay looks like.
- **Intensity overlays: colour-map range from the original image, shown voxels by nearest-neighbour**: rejected for simplicity. The intensity overlay is resampled first and then coloured exactly as an unresampled one.
- **Intensity overlays: colour first, then resample colour and opacity together**: rejected; opacity would vary at edges, but an overlay has one constant opacity.

## Consequences

- Linear interpolation blends an intensity overlay's edges with the surrounding zeros, so a resampled overlay gets a fringe of small values drawn in the colour map's lowest colour, and those values can lower the colour map's range. This is accepted, not a bug.
- A NaN voxel spreads to every voxel interpolated from it, leaving a larger transparent hole. NaN is rare and usually a data error, so this is left visible.
- Nearest-neighbour downsampling can drop a small label entirely; ochre3d warns, naming the labels lost.
