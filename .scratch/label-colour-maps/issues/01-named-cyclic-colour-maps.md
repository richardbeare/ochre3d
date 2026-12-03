# 01: Named cyclic colour maps: itksnap and matplotlib qualitative palettes

**Status:** ready-for-agent

**What to build:** A researcher colours a label overlay with `--cmap tab10` (or any of matplotlib's 12 qualitative palettes) or `--cmap itksnap`. Generalise `default_label_colours` to any list of colours (`LabelToRGB` with the list rotated by one entry). Resolve a label `--cmap` value the same way as for intensity overlays: an existing file is a file (read keyed, as now), anything else is a name. An unknown name, including a non-qualitative matplotlib name such as `viridis`, fails with an error that lists the valid names. Update the `--cmap` help text. See the spec.

**Blocked by:** None (can start immediately).

- [ ] `--cmap itksnap` gives the same colour volume as no `--cmap`
- [ ] Each matplotlib qualitative name colours label `v` with entry `(v−1) % n` of its `.colors`, scaled to 0–255; label 0 transparent; label `n+1` matches label 1
- [ ] `viridis` and an unknown name fail, listing the valid names; a missing file path gets the same error (it is now an unknown name)
- [ ] An existing file is still read as an ITK-SNAP label description file
- [ ] matplotlib is imported only when a matplotlib name is used
- [ ] Help text updated; tests and ruff pass
