"""Regional relief rendering shared with the original blind review."""

import numpy as np
from PIL import Image
from scipy import ndimage as ndi


def terrain_image(height, land, waterline, q, threshold=128):
    unit = np.quantile(height[land], 0.98) - waterline
    rel = (height - waterline) / unit
    surface = ndi.gaussian_filter(rel, 0.85)
    gy, gx = np.gradient(surface * 17)
    lighting = (0.48 * gx + 0.48 * gy + 0.735) / np.sqrt(1 + gx * gx + gy * gy)
    stops = [0, 0.13, 0.38, 0.65, 0.85, 1.0]
    colors = [
        (162, 186, 150),
        (183, 193, 151),
        (210, 199, 158),
        (198, 173, 140),
        (210, 199, 178),
        (244, 237, 219),
    ]
    rgb = np.stack(
        [np.interp(rel, stops, channel) for channel in zip(*colors, strict=True)], axis=-1
    )
    rgb *= (1 + 0.49 * (lighting - 0.735))[..., None]
    rgb[~land] = (155, 194, 205)
    rgb[~land & ndi.binary_dilation(land)] = (114, 161, 171)
    rgb[land & (q >= threshold)] = (52, 115, 142)
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))
