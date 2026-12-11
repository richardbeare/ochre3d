# Example usage

ochre3d is a simple tool for creating 3D colour images (using 3 channel images) for subsequent import into dicom. It is intended for use in clincical translation of medical imaging research.

## Viewing 3 channel colour

One option is itksnap. Load the image as usual, then choose `Tools -> Layer Inspector -> Display Mode -> RGB Display`


`ochre3d` can overlay arbitary numbers of images over a base image. It is unlikely to be useful to overlay more than two when the
contents overlap.

Two forms of colourisation are available

1. Label overlays where each integer entry in the image is mapped to a distinct colour. Use for visualisation
   of manual or automated segmentation results.
1. Intensity overlays where the nonzero range of the input is mapped to the requested colormaps and similar input
   values get mapped to similar colours. Use for visualisation of PET images, activation maps etc.

## Simple intensity overlay

```
ochre3d highres.nii.gz --intensity zstat1_aligned_thr.nii.gz --cmap hot --opacity 0.8 -o hot_activation.nii.gz
```
![hot_activation](hot_activation_ax.png)
```
ochre3d highres.nii.gz --intensity zstat1_aligned_thr.nii.gz --cmap viridis --opacity 0.8 -o virdis_activation.nii.gz
```
![verdis_activation](virdis_activation_ax.png)

## Negative activations
Use the `--reverse` option for intensity overlays representing negative activations. If you have positive and negative
activations then either separate or experiment with custom colormaps. Separation is possible using masks and the `--clip` option below

```
ochre3d highres.nii.gz --intensity zstat1_aligned_thr_neg.nii.gz --cmap cool --reverse --opacity 0.8 -o cool_negative_activation.nii.gz
```
![cool_negative_activation_ax](cool_negative_activation_ax.png)


## Simple label overlay

```
ochre3d highres.nii.gz --label squares.nii.gz --cmap itksnap -o itksnap_squares.nii.gz
```

![itksnap_squares_ax](itksnap_squares_ax.png)

This one uses a very small colormap and illustrates colour cycling
```
ochre3d highres.nii.gz --label squares.nii.gz --cmap igv_alternating -o igvalternating_squares.nii.gz 
```

![igvalternating_squares_ax](igvalternating_squares_ax.png)

A freesurfer segmentation overlay
```
ochre3d highres.nii.gz --label aseg.nii.gz --cmap ${FREESURFER_HOME}/FreeSurferColorLUT.txt --opacity 0.5 -o fslut_aseg.nii.gz
```

![fslut_aseg_ax](fslut_aseg_ax.png)

## Combinations

Activation over freesurfer segmentation
```
ochre3d highres.nii.gz --label aseg.nii.gz --cmap ${FREESURFER_HOME}$/FreeSurferColorLUT.txt --opacity 0.25 --intensity zstat1_aligned_thr.nii.gz  -o fslut_aseg_activation.nii.gz

```

![fslut_aseg_activation_ax](fslut_aseg_activation_ax.png)

## Masking
There are options to perform masking within the tool.

```
ochre3d highres.nii.gz --intensity zstat1_aligned.nii.gz --clip zstat1_mask.nii.gz --clip-mode outside --cmap hot --opacity 0.4 -o hot_nonactivation.nii.gz
```

![hot_nonactivation_ax](hot_nonactivation_ax.png)


## Test data

Images used in the examples are derived from the FSL course (https://fsl.fmrib.ox.ac.uk/fslcourse/downloads/fmri1.tar.gz),
and consist of a structural scan, thresholded and unthresholded activation maps (aligned with the structural, but different voxel size), an aseg
segmentation produced by FreeSurfer, and label images (squares.nii.gz) containing labels starting at 1.

## Usage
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
