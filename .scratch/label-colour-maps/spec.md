# Spec: Cyclic and keyed label colour maps

Status: ready-for-agent

## Problem Statement

A label overlay can be coloured in only two ways today. With no `--cmap` it takes ITK-SNAP's default colour list. With `--cmap FILE` it reads an ITK-SNAP label description file. Researchers also want:

- the qualitative palettes they use in other figures, from matplotlib (`tab10`, `Set1`, …) and from R's ggsci (`npg`, `lancet`, `d3_category20`, …);
- FreeSurfer's colour table (FreeSurferColorLUT.txt), so FreeSurfer segmentations (aseg, aparc+aseg) take their usual colours;
- the colours from a label file applied in order to labels the file doesn't number. For example, a lab's ITK-SNAP file used as a palette for a segmentation numbered differently.

## Solution

Every label colour map is one of two kinds (see `GLOSSARY.md`):

- A **cyclic label colour map** is an ordered list of colours. Label `v` takes colour `(v−1) % n`, so every non-zero label gets a colour, and label 0 is transparent. This counts from the label value, not from the label's rank among the labels present, so a label keeps its colour from image to image, as in ITK-SNAP. The cost is that labels `n` apart share a colour.
- A **keyed label colour map** gives specific label values their colour. Labels it doesn't list are transparent and produce the existing warning.

Sources:

| `--cmap` value | Kind |
|---|---|
| (omitted) or `itksnap` | cyclic: ITK-SNAP's default list (as now) |
| a matplotlib qualitative name | cyclic |
| a ggsci palette name | cyclic |
| an ITK-SNAP label description file or FreeSurfer LUT | keyed; cyclic when followed by `--cycle` |

Example:

```
ochre3d t1.nii.gz \
  --label aseg.nii.gz --cmap $FREESURFER_HOME/FreeSurferColorLUT.txt --opacity 0.5 \
  --label lesions.nii.gz --cmap npg \
  --label tracts.nii.gz --cmap lab_colours.txt --cycle \
  -o figure.nii.gz
```

## User Stories

1. As a researcher, I want to colour a label overlay with `tab10` or another matplotlib qualitative palette, so that it matches my other figures.
2. As a researcher, I want to colour a label overlay with a ggsci palette such as `npg` or `lancet`, so that it matches figures made with ggplot2.
3. As a researcher, I want to name ITK-SNAP's default colours with `--cmap itksnap`, so that a script states its choice.
4. As a researcher, I want to give a FreeSurferColorLUT.txt as `--cmap`, so that aseg and aparc+aseg labels take FreeSurfer's colours.
5. As a researcher, I want `--cycle` to apply a label file's colours in line order, so that I can use any saved label file as a palette.
6. As a researcher, I want a clear error for an unknown colour map name, listing the valid names, so that I can fix a typo.
7. As a researcher, I want a label file with a repeated index to be refused, naming both lines, so that an edited file can't pick a colour silently.

## Implementation Decisions

- **Resolving `--cmap` for a label overlay:** if the value names an existing file, it is a file; otherwise it is a name. This is the same rule as for intensity overlays, so a file `./tab10` wins over the built-in `tab10`. If the value is neither, the error lists every valid name, grouped by source. This replaces today's "does not exist" error for a label `--cmap` that isn't a file.
- **Cyclic colouring:** generalise `default_label_colours` to any list of 8-bit RGB colours. Use `LabelToRGB` with the list rotated by one entry (last entry first), background value 0, and alpha equal to `opacity` where the label is non-zero. This works for any list length of 1 or more.
- **Built-in cyclic names:**
  - `itksnap`: `ITKSNAP_LABEL_COLOURS`, as now.
  - matplotlib: `tab10`, `tab20`, `tab20b`, `tab20c`, `Set1`, `Set2`, `Set3`, `Pastel1`, `Pastel2`, `Paired`, `Accent` and `Dark2`. Take each one's `.colors` list, scaled to 0–255 and rounded. Any other matplotlib name is an error, even though it would be valid for an intensity overlay. matplotlib is imported only when a matplotlib name is used.
  - ggsci: copied from py-ggsci v2.2.1 (MIT licence, https://github.com/nanxstats/py-ggsci, commit `fdef4c3969afc60fa67a887b72e4aec9249f2cab`, `src/ggsci/data.py`) into a module of its own. The module keeps py-ggsci's MIT copyright notice and the pinned URL. It is not added as a dependency, because py-ggsci requires plotnine. Include only the fixed-list families: npg, aaas, nejm, lancet, jama, bmj, jco, ucscgb, d3, observable, primer, atlassian, igv, locuszoom, uchicago, cosmic, simpsons, futurama, rickandmorty, startrek, tron, frontiers and flatui. Leave out material, bs5, tw3 and gsea (continuous), iterm (1,202 six-colour sets) and gephi (generated, with no fixed colours). The colours are not taken from the GPL R source.
  - Names: `family_variant` always works (`npg_nrc`, `d3_category20`, `uchicago_dark`). A family with only one variant also takes its bare name (`npg`, `lancet`, `simpsons`). `--help` lists the bare names and the multi-variant families' full names.
- **Label files:** there are two formats, and the first data line decides which one applies. Blank lines and `#` lines are skipped, as now.
  - ITK-SNAP: `index R G B alpha visibility mesh "name"`. This is today's pattern.
  - FreeSurfer: `index Name R G B A`. The name is unquoted with no spaces.
  - Every data line must match the format of the first line. Otherwise the error names the file, the line and both expected layouts. R, G and B must be 0–255. Alpha, `A` and the visibility columns are ignored, because `--opacity` sets the opacity.
- **Keyed reading** (the default for a file): index → colour. A repeated index is an error that names both line numbers. Label 0 is always transparent, whatever the file gives it (FreeSurfer's `0 Unknown 0 0 0 0` included). The missing-label warning is unchanged.
- **`--cycle`:** an overlay option that applies to the overlay before it, at most once, and takes no value. It reads the file as cyclic: index-0 lines are skipped, the other indices are ignored (repeats included), and the remaining lines in file order make the list. A file with no non-zero line under `--cycle` is an error. `--cycle` is an error on an intensity overlay, on a label overlay without `--cmap`, and with a built-in name.
- **Help text:** the `--cmap` paragraph for label overlays describes both kinds, the built-in names and both file formats, and introduces `--cycle`.

## Testing Decisions

- The seam is the `ochre3d` command run in-process, as before. Tests use tiny synthetic label images and check RGB values in the written colour volume.
- Colours from 8-bit sources are exact. Each source gets one check of its first colours against the published values, plus one cycling check (label `n+1` matches label 1).
- Each new error and the warning are checked by their message.
- The ggsci module gets one test that counts the variants and colours against the families listed above, so a bad copy fails.

## Out of Scope

- Rank-based cyclic colouring (colours assigned by a label's order among the labels present).
- A separate cyclic file format, or 0–1 colour values in label files.
- Bundling FreeSurferColorLUT.txt, or a `freesurfer` name.
- ggsci's continuous palettes as intensity colour maps.
- Using a label file's alpha or visibility columns.

## Further Notes

- Extends `.scratch/overlay-compositing/spec.md` (label colour maps). The SimpleITK pipeline (ADR 0002) is unchanged.
