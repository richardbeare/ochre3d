# ochre3d

Command-line tools that combine 3D medical images by **Duff-Porter compositing** into a **colour volume**, and cut slices of a **colour volume** into PNG images.

## Language

**Duff-Porter compositing**:
Combining images that each carry colour and opacity using the alpha-composition operators, named and behaving as ImageMagick's Duff-Porter compose methods.
_Avoid_: Porter-Duff, blending, overlaying

**Base image**:
The intensity image (e.g. MRI, CT) that every **overlay** is composited onto, and whose grid the **colour volume** shares.
_Avoid_: background, reference, underlay

**Grid**:
An image's size, spacing, origin and direction, which together place each voxel in physical space.
_Avoid_: geometry, space, header

**Overlay**:
An image composited onto the **base image** to add colour, with one constant opacity; either a **label overlay** or an **intensity overlay**.
_Avoid_: layer, foreground

**Label overlay**:
An **overlay** made from a label image (segmentation), where each label value gets its own colour.
_Avoid_: segmentation overlay, mask

**Intensity overlay**:
An **overlay** made from an intensity image with a colour map applied, such as an fMRI activity map.
_Avoid_: heat map, statistical overlay

**Overlay stack**:
The ordered **overlays** of one run, each composited with the Duff-Porter Over operator onto the result so far, starting from the **base image**; later overlays sit on top.
_Avoid_: layers, layer order

**Clip mask**:
An image that limits where one **overlay** shows, and is never drawn itself; its region is either its non-zero voxels or chosen label values.
_Avoid_: mask (ambiguous), ROI

**Clipping**:
Restricting an **overlay** to the inside (Duff-Porter In) or outside (Duff-Porter Out) of its **clip mask**, before it joins the **overlay stack**.
_Avoid_: masking

**Resampling**:
Carrying an **overlay** or **clip mask** onto the **base image**'s **grid** by physical position, assuming the two are already registered.
_Avoid_: reslicing, regridding, registration

**Colour map**:
The mapping from an **overlay**'s voxel values to colours: discrete per label value for a **label overlay**, continuous over a value range for an **intensity overlay**. Either a built-in default or user-defined.
_Avoid_: lookup table, LUT, palette, colour table

**Cyclic label colour map**:
A **colour map** for a **label overlay** that is an ordered list of colours, taken in turn by successive label values and repeating once the list runs out, so every non-zero label gets a colour; label 0 is transparent.
_Avoid_: sequential colour map, colour list

**Keyed label colour map**:
A **colour map** for a **label overlay** that names a colour for each listed label value; labels it doesn't list are transparent.
_Avoid_: non-sequential colour map, lookup table, LUT

**Colour volume**:
The result of compositing: a 3D image with an RGB value at each voxel, viewable in ITK-SNAP, and the only input slices are cut from.
_Avoid_: colour image, RGB image, overlay

**Radiological convention**:
Showing slices as if facing the patient: the patient's left on the right of the picture, superior at the top of coronal and sagittal slices, anterior at the top of axial slices and on the right of sagittal slices (as FSL slicer shows them).
_Avoid_: radiological orientation, viewer orientation

**Montage**:
One PNG image holding many axial slices of a **colour volume**, laid out in rows from inferior to superior.
_Avoid_: mosaic, lightbox, grid (which means an image's voxel layout)
