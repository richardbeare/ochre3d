# ochre3d

The ochre3d tool is designed to create colour 3D medical images - for example
overlaying activation maps, PET uptake and/or segmentation results over
a base image. This is the sort of thing frequently done with standard research
visualization tools (e.g. freeview, fsleyes, mrview, itksnap, etc). This
tool allows you to create and "freeze" a view in a nifti image (viewable in
itksnap) for later conversion to dicom.

## Installation

Until I put it onto pypi:

```
pip install git+https://github/richardbeare/ochre3d.git
```

Use your choice of virtual environments.

## Examples

Sample command lines and results are in the [Examples](Examples/README.md)

## Commandline tools

The package contains two commandline tools - `ochre3d` and `ochre3d-slicer`

### ochre3d

`ochre3d` creates 3D colour images from a base image and overlays to which
colormaps are applied:

```
 ochre3d --help
usage: ochre3d BASE [--window LOW HIGH]
               [{--label PATH | --intensity PATH} [--cmap CMAP] [--cycle] [--opacity A]
                [--clip PATH] [--clip-labels V [V ...]]
                [--clip-mode {inside,outside}]]...
               -o OUTPUT

Composite 3D images into an 8-bit RGB colour volume viewable in ITK-SNAP.

The base image is drawn as opaque greyscale. Each overlay is then composited on top
(Duff-Porter Over) in the order given, later overlays on top. Overlay options such as
--opacity apply to the overlay just before them. --window belongs to the base image and
must come before the first overlay. -o may appear anywhere.

base image:
  BASE              the intensity image (e.g. MRI, CT) drawn as opaque greyscale; the
                    colour volume shares its grid. Any format SimpleITK reads.
  --window LOW HIGH intensity window for the base image: values at or below LOW are
                    black, at or above HIGH are white, linear in between. LOW must be
                    below HIGH. Default: the base image's minimum to maximum.

overlays (each a 3D image, assumed already registered with the base image, as are clip
masks). An overlay or clip mask on a different grid is resampled onto the base image's
grid, with a note: label overlays and clip masks by nearest neighbour, intensity
overlays linearly. Outside an overlay's extent it is transparent; outside a clip mask's
extent is outside its region.
  --label PATH      add a label overlay: a segmentation or binary mask with whole-number
                    values. Label 0 is transparent; other labels take ITK-SNAP's default
                    label colours unless --cmap is given.
  --intensity PATH  add an intensity overlay, such as a thresholded fMRI map. Voxels
                    with value 0 (or NaN) are transparent; the colour map runs from the
                    lowest non-zero value to the highest, after any resampling.

overlay options (apply to the overlay just before them, at most once each):
  --cmap CMAP       the overlay's colour map.
                    For a label overlay: a cyclic colour map name, or, if CMAP names an
                    existing file, a label file. Label 0 is always transparent.
                    A cyclic colour map is a list of colours: label 1 takes the first,
                    label 2 the second, and so on, starting again from the first when
                    the list runs out, so with n colours, labels n apart share a colour.
                    Default: itksnap (ITK-SNAP's 130 default colours).
                    Number of colours in brackets. matplotlib's qualitative maps:
                    tab10 (10), tab20 (20), tab20b (20), tab20c (20), Set1 (9),
                    Set2 (8), Set3 (12), Pastel1 (9), Pastel2 (8), Paired (12),
                    Accent (8), Dark2 (8)
                    ggsci's palettes (each also as family_variant, such as npg_nrc):
                    npg (10), aaas (10), nejm (8), lancet (9), jama (7), bmj (9),
                    jco (10), ucscgb (26), d3_category10 (10), d3_category20 (20),
                    d3_category20b (20), d3_category20c (20), observable (10),
                    primer (17), atlassian (8), igv_default (51), igv_alternating (2),
                    locuszoom (7), uchicago_default (9), uchicago_light (9),
                    uchicago_dark (9), cosmic_hallmarks_dark (10),
                    cosmic_hallmarks_light (10), cosmic_signature_substitutions (6),
                    simpsons (16), futurama (12), rickandmorty (12), startrek (7),
                    tron (7), frontiers (10), flatui_default (10),
                    flatui_flattastic (12), flatui_aussie (10)
                    A label file gives each label its colour. It is either
                    an ITK-SNAP label description file (as saved by ITK-SNAP's label
                    editor), or a FreeSurfer colour table (FreeSurferColorLUT.txt
                    layout: "index Name R G B A"); its first line decides which. Only
                    each line's index and R, G, B (0-255) are used; --opacity replaces
                    the alpha, and visibility columns are ignored. Each index may appear
                    once. Labels the file doesn't list are transparent, with a warning
                    naming them. With --cycle, the file is a cyclic colour map instead.
                    For an intensity overlay: any matplotlib colour map name, such as
                    hot, autumn, winter, cool, viridis; or, if CMAP names an existing
                    file, a colour-stop file. Default: hot.
                    A colour-stop file has one stop per line, "position R G B", every
                    value from 0 to 1, positions strictly increasing from 0 to 1;
                    colours are interpolated linearly between stops. Lines starting
                    with # and blank lines are ignored.
  --cycle           for a label overlay whose --cmap is a label file: use the file's
                    colours in line order as a cyclic colour map. Lines with index 0
                    are skipped and the other indices are ignored, so label 1 takes the
                    first remaining line's colour, label 2 the next, and so on.
  --opacity A       the overlay's constant opacity, from 0 to 1. Default: 1.
  --clip PATH       clip the overlay to a clip mask: a whole-number image that limits
                    where the overlay shows and is never drawn. It may be the same file
                    as another overlay.
  --clip-labels V [V ...]
                    the clip mask's region is the voxels with these values. Default: its
                    non-zero voxels. Needs --clip.
  --clip-mode {inside,outside}
                    inside (Duff-Porter In) keeps the overlay only in the region;
                    outside (Duff-Porter Out) keeps it only outside. Default: inside.
                    Needs --clip.

output:
  -o OUTPUT         colour volume to write; the format follows the file extension
                    (e.g. .nii.gz). Required.
  -h, --help        show this help and exit
```

### ochre3d-slicer

`ochre3d-slicer` writes slices of a colour volume made by ochre3d as PNG
pictures, for figures, reports and quality-control pages. It is modelled on
FSL's `slicer`, so its options will be familiar to FSL users:

```
ochre3d-slicer colour.nii.gz -L -s 2 -a overview.png -z 0.5 axial.png -S 4 1200 montage.png
```

The input comes first, then main options, then any number of output options,
each naming its own PNG:

| Option | Writes |
| --- | --- |
| `-x SLICE PNG`, `-y SLICE PNG`, `-z SLICE PNG` | one sagittal, coronal or axial slice |
| `-a PNG` | the middle sagittal, coronal and axial slices side by side |
| `-A WIDTH PNG` | every axial slice, inferior to superior, in rows at most WIDTH pixels wide |
| `-S SAMPLE WIDTH PNG` | as `-A`, but only every SAMPLE-th slice |

`SLICE` is a fraction of the way through the volume (`0.5`) or, if negative,
a slice number counted from 0 as in ITK-SNAP (`-30`).

| Main option | Effect |
| --- | --- |
| `-L` | label each slice with its plane and slice number, e.g. `Z=7` |
| `-s SCALE` | scale every picture |
| `-n` | nearest-neighbour instead of linear interpolation |
| `-u` | leave out the `R` marking the patient's right |
| `-c` | add a red dot at the top-right |

Slices are shown as FSL shows them, in the radiological convention: the
patient's right on the left of axial and coronal slices, anterior on the right
of sagittal ones. They are cut along the voxel axis closest to each anatomical
axis, whatever the image's direction, and corrected for voxel spacing, so
anisotropic voxels don't look squashed.

Differences from FSL `slicer`: the input must be a colour volume (colour and
windowing are ochre3d's job), so the lookup-table, intensity-range and edge
options (`-l`, `-i`, `-e`, `-t`, a second input) are left out. Labels are
drawn at a readable size that grows with the picture rather than as fixed
5-pixel bitmaps, `-S` always includes the last sampled slice, and a main option
after an output option is an error. Run `ochre3d-slicer --help` for the
details.

## Development

This package was entirely developed with claude code using the Matt Pockock
style "grillme" framework.

