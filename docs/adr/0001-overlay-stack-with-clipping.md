# Overlay stack with clipping, not general Duff-Porter composition

ochre3d follows ImageMagick's Duff-Porter operators, but exposes only three: every overlay joins an ordered stack with Over, and an overlay may first be clipped to the inside (In) or outside (Out) of a clip mask. The base image is always opaque, so against it nine of ImageMagick's twelve operators either reduce to Over or leave transparent or empty voxels; a stack of Over plus clipping covers the real uses (labels and masks over a structural scan, fMRI maps clipped to a region on top) and matches how viewers like ITK-SNAP and FSLeyes layer images.

## Considered Options

- **All twelve operators, applied to each overlay against the running result**: rejected; most do nothing useful on an opaque base and would need a background colour to flatten the transparent voxels they leave.
- **A general tree of operators (overlays combined with each other before the base)**: rejected for now; it needs a much harder command-line syntax, and clipping covers the case that motivated it.
- **Additive or averaging blends where overlays overlap**: rejected; they produce colours that belong to no colour map, which reads badly in figures.
