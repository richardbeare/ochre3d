# ochre3d

The ochre3d tool is designed to create colour 3D medical images - for example
overlaying activation maps, PET uptake and/or segmentation results over
a base image. This is the sort of thing frequently done with standard research
visualization tools (e.g. freeview, fsleyes, mrview, itksnap, etc). This
tool allows you to create and "freeze" a view in a nifti image (viewable in
itksnap) for later conversion to dicom.

## ochre3d-slicer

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

