"""Terrain treatment for a deliberately shaped valley at compact-world resolution."""

import numpy as np
from scipy import ndimage as ndi


def _fade(value):
    t = np.clip(value, 0, 1)
    return 1 - t * t * (3 - 2 * t)


def protected_valley(terrain, channel_cut, guide, ocean, cell_m):
    """Blend the guide's lowering onto low ground, preserving the cut in its inner corridor."""
    mask = np.ones(terrain.shape, dtype=bool)
    mask.flat[guide] = False
    distance, indices = ndi.distance_transform_edt(mask, sampling=cell_m, return_indices=True)
    nearest = tuple(indices)
    offset = (terrain - channel_cut)[nearest]
    keep = _fade(distance / 120)
    offset = keep * offset + (1 - keep) * ndi.gaussian_filter(offset, 78.125 / cell_m)
    rise = np.maximum(0, terrain - terrain[nearest])
    outer = terrain - offset * _fade(distance / 600) * _fade(rise / 60)
    protect = _fade((distance - 78.125) / 78.125)
    return np.where(ocean, terrain, protect * channel_cut + (1 - protect) * outer)
