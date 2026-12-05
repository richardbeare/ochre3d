# Spec: ochre3d overlay compositing CLI

Status: ready-for-agent

## Problem Statement

Researchers working with 3D medical images want to produce colour figures that show anatomy together with segmentations, masks and functional maps: label images over a structural scan, or fMRI activation maps on top of labels and a structural scan. Today that means either screenshotting a viewer slice by slice, or hand-writing one-off scripts that window the scan, colour the labels, threshold and colour the activation map, and blend them, with every script making slightly different choices about colours, opacity and overlap. There is no repeatable, scriptable way to turn a **base image** plus a set of **overlays** into a single 3D **colour volume** that can be opened in ITK-SNAP and reproduced exactly.

## Solution

`ochre3d` is a command-line tool. The user names an intensity **base image**, then lists **overlays** in order, each followed by its own options, and an output file. ochre3d draws the base image as opaque greyscale through an intensity window, turns each overlay into colour plus opacity using its **colour map** and constant opacity, optionally applies **clipping** to restrict the overlay to the inside or outside of a **clip mask**, and composites the **overlay stack** onto the base image with the Duff-Porter Over operator, later overlays on top. The result is written as an 8-bit RGB **colour volume** on the base image's grid, viewable in ITK-SNAP.

Example:

```
ochre3d t1.nii.gz --window 0 800 \
  --label seg.nii.gz --cmap my_labels.txt --opacity 0.5 \
  --intensity zstat.nii.gz --cmap hot --opacity 0.8 \
      --clip seg.nii.gz --clip-labels 17 --clip-mode inside \
  -o figure.nii.gz
```

## User Stories

### Base image and output

1. As a researcher, I want to pass a structural scan as the base image, so that every overlay is shown in its anatomical context.
2. As a researcher, I want the base image drawn as opaque greyscale, so that the anatomy reads the way it does in a viewer.
3. As a researcher, I want the base image's intensity window to default to its full value range, so that a first run gives a sensible picture with no tuning.
4. As a researcher, I want to set the base image's window with `--window LOW HIGH`, so that I can bring out the contrast I care about.
5. As a researcher, I want intensities below the window to show black and above it to show white, so that windowing behaves like it does in ITK-SNAP.
6. As a researcher, I want to run ochre3d with only a base image and no overlays, so that I can produce a windowed greyscale colour volume as a starting point.
7. As a researcher, I want the output to be an 8-bit RGB colour volume, so that ITK-SNAP opens and displays it as colour directly.
8. As a researcher, I want the colour volume to share the base image's grid (size, spacing, origin and direction), so that it lines up with my other images in ITK-SNAP.
9. As a researcher, I want to choose the output file with `-o`, so that I control where the result goes.
10. As a researcher, I want the output format chosen from the output file's extension, so that I can write NIfTI (preferred) or any other format SimpleITK writes.
11. As a researcher, I want to read inputs in any format SimpleITK reads, so that I can use NIfTI, NRRD or MetaImage files without converting them.

### Overlay stack

12. As a researcher, I want to add any number of overlays in one run, so that I can build a whole figure in one command.
13. As a researcher, I want overlays composited in the order I give them, with later ones on top, so that I control what sits above what.
14. As a researcher, I want each overlay blended onto the result so far using its opacity (Duff-Porter Over), so that overlapping overlays look the way they do in a viewer.
15. As a researcher, I want to set each overlay's opacity with `--opacity`, so that I can let the anatomy or a lower overlay show through.
16. As a researcher, I want opacity to default to 1.0, so that an overlay is fully visible unless I say otherwise.
17. As a researcher, I want an overlay's options to apply to the overlay just before them, ImageMagick style, so that each overlay's settings sit next to it in my command.
18. As a researcher, I want transparent overlay voxels to leave the result beneath unchanged, so that only the coloured parts of an overlay affect the picture.

### Label overlays

19. As a researcher, I want to add a segmentation with `--label`, so that each structure appears in its own colour.
20. As a researcher, I want label 0 to be transparent, so that the background of a segmentation doesn't cover the anatomy.
21. As a researcher, I want a label overlay to use ITK-SNAP's default label colours unless I say otherwise, so that labels look the same as they do in ITK-SNAP.
22. As a researcher, I want the default label colours to cycle when there are more labels than colours, so that every label is visible.
23. As a researcher, I want to supply my own label colour map as an ITK-SNAP label description file with `--cmap`, so that I can reuse the colours I already set up in ITK-SNAP.
24. As a researcher, I want labels that my own colour map doesn't list to be transparent, so that I can show only some structures by leaving others out of the file.
25. As a researcher, I want a warning that names the label values my colour map is missing, so that I notice if I left one out by accident.
26. As a researcher, I want to show a binary mask as a label overlay, so that I can outline a region in one colour without a separate concept.
27. As a researcher, I want a label overlay that isn't integer-valued to be rejected with a clear error, so that I don't accidentally colour a continuous map as labels.
28. As a researcher, I want a label image stored as floating point but holding whole numbers to be accepted, so that segmentations saved by other tools still work.

### Intensity overlays

29. As a researcher, I want to add a functional map with `--intensity`, so that activation appears coloured over the anatomy.
30. As a researcher, I want voxels with value 0 to be transparent, so that a map I thresholded beforehand only shows where activation survived.
31. As a researcher, I want the colour map to run from the map's lowest non-zero value to its highest value, so that the full colour range is used by the activation that's actually there.
32. As a researcher, I want intensity overlays to use `hot` by default, so that activation looks conventional with no options.
33. As a researcher, I want to name any matplotlib colour map with `--cmap`, so that I can use `viridis`, `cool`, `winter` or whatever suits the figure.
34. As a researcher, I want to supply my own intensity colour map as a colour-stop text file with `--cmap`, so that I can match a lab or journal style.
35. As a researcher, I want an unknown colour map name to be rejected with an error that lists the suggested names, so that a typo doesn't silently fall back to a default.
36. As a researcher, I want a map with only one non-zero value to still be coloured sensibly, so that a constant-valued region isn't an error.

### Clipping

37. As a researcher, I want to clip an overlay to a clip mask with `--clip`, so that I can show fMRI activation only inside a region.
38. As a researcher, I want the clip mask never to be drawn itself, so that clipping doesn't add colour to the figure.
39. As a researcher, I want `--clip-mode inside` (Duff-Porter In) to keep the overlay only inside the clip mask, so that I can restrict activation to a region.
40. As a researcher, I want `--clip-mode outside` (Duff-Porter Out) to keep the overlay only outside the clip mask, so that I can hide activation in a region such as the ventricles.
41. As a researcher, I want `inside` to be the default clip mode, so that the common case needs no extra option.
42. As a researcher, I want a clip mask's region to be its non-zero voxels by default, so that a binary mask works directly.
43. As a researcher, I want to choose one or more label values with `--clip-labels`, so that I can clip to the left hippocampus in a full segmentation without extracting it first.
44. As a researcher, I want to clip an overlay to the same segmentation I'm also displaying, so that one file serves both purposes.
45. As a researcher, I want a clip mask that isn't integer-valued to be rejected with a clear error, so that clipping is always to a well-defined region.

### Errors and safety

46. ~~As a researcher, I want ochre3d to stop with an error naming the file when an overlay or clip mask isn't on the base image's grid, so that I don't get a figure built from misaligned images.~~ Superseded: such images are now resampled onto the base image's grid; see `.scratch/overlay-resampling/spec.md` and ADR 0003.
47. As a researcher, I want ochre3d to stop with an error naming the file when an input isn't a single-channel 3D image, so that I don't feed it a 2D slice, a 4D series or an RGB image by mistake.
48. As a researcher, I want an error when an input or colour map file doesn't exist or can't be read, so that I know which path is wrong.
49. As a researcher, I want an error when an overlay option such as `--opacity` comes before any overlay, so that I don't think I set something that was ignored.
50. As a researcher, I want an error when `--clip-mode` or `--clip-labels` is given without `--clip` for that overlay, so that a half-specified clip isn't silently dropped.
51. As a researcher, I want an error when the same option is given twice for one overlay, so that it's never ambiguous which value applied.
52. As a researcher, I want an error when opacity is outside 0 to 1 or the window's low value isn't below its high value, so that impossible settings are caught.
53. As a researcher, I want an error when `-o` is missing, so that a run never fails to save its result silently.
54. As a researcher, I want errors printed as a single clear message with a non-zero exit status and no traceback, so that scripts and people can both tell what went wrong.
55. As a researcher, I want `ochre3d --help` to describe the base image, overlay kinds and their options, so that I can use the tool without reading the source.

### Scripting

56. As a researcher, I want the same command and inputs always to produce the same colour volume, so that my figures are reproducible.
57. As a researcher, I want ochre3d to run non-interactively with no display, so that I can use it on a cluster or in a batch script.

## Implementation Decisions

- **One command, `ochre3d`**, installed as a console script from the existing Python package, running on SimpleITK (I/O and image checks), numpy (compositing) and matplotlib (named intensity colour maps, used only as colour data, with no plotting or display backend required).
- **Argument parsing is order-sensitive.** The first positional argument is the base image. `--window LOW HIGH` applies to the base image and must come before the first overlay. `--label PATH` and `--intensity PATH` each start a new overlay; `--cmap`, `--opacity`, `--clip`, `--clip-labels VALUE [VALUE ...]` and `--clip-mode {inside,outside}` apply to the most recent overlay. `-o PATH` may appear anywhere. A standard parser that discards order can't express this, so the CLI builds an ordered description of the run (base image, window, then each overlay with its kind, colour map, opacity and optional clip) before any image is read.
- **Suggested module shape.** A parser that turns argv into that ordered run description; a loading and validation step that reads every image and checks grids and pixel types; colour-map resolution (built-in label colours, ITK-SNAP label description files, matplotlib names, colour-stop files); and a renderer that takes the validated base image and overlays and returns the colour volume. The renderer is the deep module: its interface is "base image, window, ordered overlays in; colour volume out". These are internal; tests do not reach them (see Testing Decisions).
- **Compositing arithmetic, in floating point 0.0 to 1.0:**
  - Base: `g = clamp((v - low) / (high - low), 0, 1)`; the result starts as RGB `(g, g, g)`, fully opaque. Default `low`/`high` are the base image's min and max; if they are equal, the base is drawn black.
  - Each overlay gives a colour `C` and an alpha `a` per voxel. `a = opacity` where the overlay is visible, `0` where it is transparent (label 0, intensity 0, a label missing from a user colour map).
  - Clipping multiplies alpha: inside (Duff-Porter In) `a = a × m`; outside (Duff-Porter Out) `a = a × (1 - m)`, where `m` is 1 in the clip mask's region and 0 elsewhere.
  - Over onto the opaque result `R`: `R = C × a + R × (1 - a)`. The result stays opaque throughout, so no background colour or final flattening is needed.
  - Output: each channel `round(R × 255)` as unsigned 8-bit, written as a three-component vector image with the base image's spacing, origin and direction.
- **Intensity colour-map position** for a non-zero voxel value `v`: `t = (v - min_nonzero) / (max - min_nonzero)`, with `t = 1` when `max == min_nonzero`. Colour is the colour map sampled at `t`.
- **Label colour maps.** The default is ITK-SNAP's default label colour table, indexed by label value and cycling past its end. A user label colour map is an ITK-SNAP label description file: each data line gives index, R, G, B (0–255), alpha, visibility, mesh visibility and a quoted name; `#` lines are comments. Only index and R, G, B are used: per-overlay opacity replaces the file's alpha (see Further Notes on visibility). Label 0 is always transparent regardless of the file.
- **Intensity colour maps.** `--cmap NAME` for any matplotlib colour map name; `hot` is the default; `--help` suggests `hot`, `autumn`, `winter`, `cool` and `viridis`. A `--cmap` value that names an existing file is read as a colour-stop file: one stop per line, `position R G B`, position from 0 to 1 and R, G, B from 0 to 1, positions increasing and covering 0 and 1, `#` lines are comments; colours are interpolated linearly between stops.
- **`--cmap` is interpreted by overlay kind**: a label overlay expects an ITK-SNAP label description file; an intensity overlay expects a matplotlib name or a colour-stop file.
- **Grid check.** ~~Every overlay and clip mask must match the base image's size exactly, and spacing, origin and direction within a small tolerance; otherwise ochre3d stops with an error naming the file and the mismatching property.~~ Superseded by resampling onto the base image's grid; see `.scratch/overlay-resampling/spec.md` and ADR 0003.
- **Pixel-type check.** Every input must be a single-component 3D image. Label overlays and clip masks must be integer-valued: integer pixel types are accepted, and floating-point images are accepted if every voxel is a whole number.
- **Warnings and errors** go to standard error. Errors exit with a non-zero status and a one-line message, without a Python traceback. The colour volume is written only if the whole run succeeds.
- Respects ADR 0001 (overlay stack with clipping): only Over, In and Out are implemented; the other Duff-Porter operators and the blending modes are not exposed.

## Testing Decisions

- **One seam: the `ochre3d` command**, invoked in-process through its entry point with an argument list exactly as typed on the command line, so tests exercise parsing, option ordering, file I/O, colour maps, compositing, warnings and errors together. No test imports an internal module.
- A good test states a user-visible behaviour (e.g. "a label overlay at opacity 0.5 blends its colour half and half with the windowed base"), builds the smallest inputs that show it, and asserts on what the user sees: specific voxel RGB values in the written colour volume, the output's grid, the exit status, and the text of warnings and errors.
- **Inputs are built per test** with SimpleITK in pytest's temporary directory: tiny volumes (e.g. 4×4×4) with hand-chosen values so expected colours can be worked out independently, as literals, not recomputed with the same formula the code uses.
- **Expected colours** for the default label colours and matplotlib maps come from known reference values (ITK-SNAP's table; matplotlib map endpoints such as `hot` at 0 and 1), not from calling the same lookup the code uses.
- Tests run with pytest (`uv run pytest`). There is no prior art in the codebase yet beyond the placeholder package test; these tests establish the pattern.

## Out of Scope

- A recipe file (TOML or YAML) describing the stack instead of command-line options.
- An explicit value range for an intensity overlay's colour map.
- Special handling of negative values in intensity overlays, such as deactivation in a second colour map.
- More than one clip mask per overlay.
- Duff-Porter operators other than Over, In and Out, and ImageMagick's blending modes (Multiply, Screen, Plus and so on); see ADR 0001.
- Per-label opacity.
- DICOM input or output.
- 2D output: rendering slices or projections to PNG.
- Thresholding intensity overlays: users threshold them before running ochre3d.

## Further Notes

- The exact ITK-SNAP default label colour table must be taken from ITK-SNAP's source or documentation, not recalled from memory; record its source in a comment next to the table.
- The ITK-SNAP label description file has a visibility column. This spec ignores it (every listed label is drawn). If users expect hidden labels to stay hidden, honouring it is a small follow-up.
- The colour-stop file's R, G, B range (0 to 1) was chosen to match matplotlib's convention; it was not discussed explicitly.
- Domain terms follow GLOSSARY.md: base image, overlay, label overlay, intensity overlay, overlay stack, clip mask, clipping, colour map, colour volume.
