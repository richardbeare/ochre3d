"""Cutting slices of a colour volume in the radiological convention."""

import itertools
import math
from dataclasses import dataclass

import numpy as np
import SimpleITK as sitk

# Physical axes, as SimpleITK (LPS) numbers them: towards the patient's left, posterior,
# superior.
LEFT, POSTERIOR, SUPERIOR = 0, 1, 2


@dataclass(frozen=True)
class Plane:
    """A slice plane: the physical axis it cuts across, and the physical axes and directions
    its picture's rows (downwards) and columns (rightwards) run along."""

    across: int
    rows: tuple[int, int]
    columns: tuple[int, int]


# Radiological convention: patient's right on the picture's left (axial and coronal);
# anterior at the top of axial slices, superior at the top of the others.
AXIAL = Plane(across=SUPERIOR, rows=(POSTERIOR, +1), columns=(LEFT, +1))
CORONAL = Plane(across=POSTERIOR, rows=(SUPERIOR, -1), columns=(LEFT, +1))
# Sagittal slices have anterior on the right, as FSL slicer shows them.
SAGITTAL = Plane(across=LEFT, rows=(SUPERIOR, -1), columns=(POSTERIOR, -1))


@dataclass(frozen=True)
class VoxelAxis:
    """The input voxel axis closest to one physical axis, and whether it runs along it (+1)
    or against it (-1)."""

    index: int
    sign: int


class OrientedVolume:
    """A colour volume with each physical axis matched to its closest voxel axis."""

    def __init__(self, volume: sitk.Image):
        self._colours = sitk.GetArrayFromImage(volume).transpose(2, 1, 0, 3)  # (i, j, k, 3)
        self._axes = _closest_voxel_axes(volume.GetDirection())
        self._spacing = volume.GetSpacing()

    def slice_count(self, plane: Plane) -> int:
        return self._colours.shape[self._axes[plane.across].index]

    def indices_in_physical_order(self, plane: Plane) -> list[int]:
        """The plane's slice indices ordered along its physical axis: for axial slices,
        inferior to superior, whichever way the voxel axis runs."""
        indices = list(range(self.slice_count(plane)))
        return indices if self._axes[plane.across].sign > 0 else indices[::-1]

    def cut(self, plane: Plane, index: int) -> sitk.Image:
        """The slice at input voxel index along the plane's axis, as a 2D RGB image with
        the spacing of the voxel axes its columns and rows run along."""
        across = self._axes[plane.across].index
        slab = np.take(self._colours, index, axis=across)
        remaining = [axis for axis in range(3) if axis != across]
        rows, columns = self._axes[plane.rows[0]], self._axes[plane.columns[0]]
        picture = slab.transpose(remaining.index(rows.index), remaining.index(columns.index), 2)
        if rows.sign != plane.rows[1]:
            picture = picture[::-1, :]
        if columns.sign != plane.columns[1]:
            picture = picture[:, ::-1]
        image = sitk.GetImageFromArray(np.ascontiguousarray(picture), isVector=True)
        image.SetSpacing((self._spacing[columns.index], self._spacing[rows.index]))
        return image


def resize(picture: sitk.Image, scale: float = 1.0, nearest: bool = False) -> sitk.Image:
    """The picture resampled, linearly or by nearest neighbour, so its pixels are square at
    its smaller spacing, then scaled, with unit spacing; copied unchanged if that leaves its
    size as it is."""
    spacing = picture.GetSpacing()
    pixel = min(spacing) / scale
    size = [
        max(1, math.floor(n * s / pixel + 0.5))
        for n, s in zip(picture.GetSize(), spacing, strict=True)
    ]
    if list(picture.GetSize()) == size:
        same = sitk.Image(picture)
        same.SetSpacing((1.0, 1.0))
        return same
    # Output pixels tile exactly the same extent as the input's.
    out_spacing = [n * s / m for n, s, m in zip(picture.GetSize(), spacing, size, strict=True)]
    origin = [(o - s) / 2 for o, s in zip(out_spacing, spacing, strict=True)]
    resampled = sitk.Resample(
        sitk.Cast(picture, sitk.sitkVectorFloat32),
        size,
        sitk.Transform(),
        sitk.sitkNearestNeighbor if nearest else sitk.sitkLinear,
        origin,
        out_spacing,
    )
    colours = np.clip(np.rint(sitk.GetArrayFromImage(resampled)), 0, 255).astype(np.uint8)
    return sitk.GetImageFromArray(colours, isVector=True)


def side_by_side(pictures: list[sitk.Image]) -> sitk.Image:
    """The pictures left to right on black, each centred vertically in the height of the
    tallest; an odd row of padding goes below, as FSL slicer puts it."""
    arrays = [sitk.GetArrayFromImage(picture) for picture in pictures]
    height = max(array.shape[0] for array in arrays)
    padded = []
    for array in arrays:
        above = (height - array.shape[0]) // 2
        below = height - array.shape[0] - above
        padded.append(np.pad(array, ((above, below), (0, 0), (0, 0))))
    return sitk.GetImageFromArray(np.concatenate(padded, axis=1), isVector=True)


def tiled(pictures: list[sitk.Image], columns: int) -> sitk.Image:
    """Same-sized pictures in rows of columns from the top-left on black, as few columns as
    there are pictures when there are fewer."""
    arrays = [sitk.GetArrayFromImage(picture) for picture in pictures]
    rows_of, columns_of = arrays[0].shape[:2]
    columns = min(columns, len(arrays))
    rows = math.ceil(len(arrays) / columns)
    sheet = np.zeros((rows * rows_of, columns * columns_of, 3), np.uint8)
    for n, array in enumerate(arrays):
        r, c = divmod(n, columns)
        sheet[r * rows_of : (r + 1) * rows_of, c * columns_of : (c + 1) * columns_of] = array
    return sitk.GetImageFromArray(sheet, isVector=True)


def _closest_voxel_axes(direction: tuple[float, ...]) -> dict[int, VoxelAxis]:
    """For each physical axis, the voxel axis closest to it: the one-to-one matching with
    the largest total alignment, so an oblique image is treated as its nearest plain one."""
    matrix = np.array(direction).reshape(3, 3)  # matrix[physical, voxel]
    best = max(
        itertools.permutations(range(3)),
        key=lambda voxel_of: sum(abs(matrix[p, voxel_of[p]]) for p in range(3)),
    )
    return {p: VoxelAxis(best[p], 1 if matrix[p, best[p]] > 0 else -1) for p in range(3)}
