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

