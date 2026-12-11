# 01: Write one axial slice of a colour volume as a PNG

**What to build:** The tracer bullet. A new `ochre3d-slicer` console script that reads a colour volume and writes `-z <slice> <png>` outputs: the command-line reader (main options before outputs, help/usage, unknown and misplaced options), the colour-volume input check, the closest-axis orientation and radiological display for axial slices, the fraction and slice-number rules, in-plane spacing correction with linear interpolation, and checking every output path before any are written. See the spec.

**Status:** ready-for-agent

- [ ] `ochre3d-slicer` entry point in `pyproject.toml`; no arguments, `-h`, `--help` print usage and exit 0
- [ ] Input that isn't 3D, 3-component, unsigned 8-bit is an error saying a colour volume is expected
- [ ] `-z 0.5 out.png` writes the middle axial slice as 8-bit RGB PNG, anterior at the top, patient's right on the left, for identity, LPS and permuted direction matrices
- [ ] Fraction and negative slice-number rules, counted along the input's voxel axis; `0`, > 1, non-whole or out-of-range positions are errors
- [ ] Anisotropic in-plane spacing gives square pixels at the smallest spacing
- [ ] Several `-z` outputs in one run; overwriting allowed; non-`.png` name or missing directory is an error with nothing written
- [ ] A main option after an output option, a repeated main option, and `-l`/`-i`/`-e`/`-t`/a second input are errors naming the option

## Comments
