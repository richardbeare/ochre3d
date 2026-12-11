# 01: Write one axial slice of a colour volume as a PNG

**What to build:** The tracer bullet. A new `ochre3d-slicer` console script that reads a colour volume and writes `-z <slice> <png>` outputs: the command-line reader (main options before outputs, help/usage, unknown and misplaced options), the colour-volume input check, the closest-axis orientation and radiological display for axial slices, the fraction and slice-number rules, in-plane spacing correction with linear interpolation, and checking every output path before any are written. See the spec.

**Status:** done

- [x] `ochre3d-slicer` entry point in `pyproject.toml`; no arguments, `-h`, `--help` print usage and exit 0
- [x] Input that isn't 3D, 3-component, unsigned 8-bit is an error saying a colour volume is expected
- [x] `-z 0.5 out.png` writes the middle axial slice as 8-bit RGB PNG, anterior at the top, patient's right on the left, for identity, LPS and permuted direction matrices
- [x] Fraction and negative slice-number rules, counted along the input's voxel axis; `0`, > 1, non-whole or out-of-range positions are errors
- [x] Anisotropic in-plane spacing gives square pixels at the smallest spacing
- [x] Several `-z` outputs in one run; overwriting allowed; non-`.png` name or missing directory is an error with nothing written
- [x] `-l`/`-i`/`-e`/`-t` (and any other unknown option) and a second input are errors naming the option
- Moved to 03: a main option after an output option, and a repeated main option, are errors naming it

## Comments

- Implemented test-first through `ochre3d.slicer_cli.main` (`tests/test_slicer.py`), plus an installed-script check in `tests/test_package.py`.
- The misplaced and repeated main-option errors moved to 03: no main option exists until then, and recognising `-L`/`-s`/`-n`/`-u`/`-c` without acting on them would have meant either ignoring them silently or adding a temporary "not supported yet" error. Until 03 they are unknown options.
- `--help` lists only `-z`; later issues add their options to it.
- Modules: `slicer_arguments.py` (command line, `Position`), `slices.py` (`OrientedVolume`, `Plane`, `square_pixels`), and `read_colour_volume`, `check_png_path`, `write_png` in `images.py`. Planes `-x`/`-y` only need new `Plane` constants and option names.
- Closest-axis matching is a brute-force choice among the six permutations, maximising total alignment, so oblique images can't map two physical axes to one voxel axis. The oblique test passed as soon as it was written; it guards against matching axes by voxel index.
- Spacing correction resamples the extent exactly (output pixels tile the input's extent) and is skipped when pixels are already square, so plain slices are copied bit for bit.
- Every output path is checked before the input is read, and every picture is made before any is written.
