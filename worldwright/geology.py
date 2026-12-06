"""Regional bedrock and likely surface exposure on the 1 km grid."""

import numpy as np
from scipy import ndimage as ndi

BEDROCK = (
    ("Granite", "#dd9a8c"),
    ("Gneiss", "#937c9b"),
    ("Lower sandstone", "#d6aa60"),
    ("Limestone", "#81aea4"),
    ("Mudstone", "#9ba6bd"),
    ("Upper sandstone", "#f0d58e"),
    ("Basalt", "#386354"),
)
EXPOSURE = (
    ("Undetermined", "#ebe7d9"),
    ("Likely covered", "#708da8"),
    ("Likely exposed", "#a4693d"),
)
SUBMERGED = 255


def settings():
    return {
        "preset": "regional-bedrock-v1",
        "bedrock": [{"label": name, "color": color} for name, color in BEDROCK],
        "exposure": [{"label": name, "color": color} for name, color in EXPOSURE],
        "submerged_code": SUBMERGED,
    }


def rock_field(rng, shape, spacing_km):
    coordinates = np.indices(shape, dtype=float) / spacing_km + 2
    grid_shape = tuple(int(axis.max()) + 4 for axis in coordinates)
    return ndi.map_coordinates(rng.normal(size=grid_shape), coordinates, order=3, mode="nearest")


def bedrock(seed, elevation):
    rng = np.random.default_rng(np.random.SeedSequence([seed, 5501]))
    basement = rock_field(rng, elevation.shape, 105)
    basin = rock_field(rng, elevation.shape, 145)
    folds = rock_field(rng, elevation.shape, 55)
    lava = rock_field(rng, elevation.shape, 72)
    # Four sedimentary units above an irregular granite or gneiss basement.
    level = 620 * basin + 130 * folds + 0.24 * elevation.astype(float) + 120
    units = np.searchsorted([0, 210, 370, 550], level, side="right") + 1
    units = np.where(level < 0, basement < 0, units)
    units[lava > 0.95] = 6
    return units.astype(np.uint8)


def surface_exposure(fields, graph):
    land = ~fields["water"]
    z = fields["z"]
    weights = ndi.gaussian_filter(land.astype(float), 4)
    mean = ndi.gaussian_filter(np.where(land, z, 0.0), 4) / np.maximum(weights, 1e-9)
    local_relief = z - mean
    grade = fields["grade"]
    channels = np.zeros(land.shape, dtype=bool)
    for reach in graph["reaches"]:
        channels.flat[reach["cells"]] = True
    codes = np.zeros(land.shape, dtype=np.uint8)
    codes[(grade >= 0.060) | (local_relief >= 30)] = 2
    if channels.any():
        near_channel = ndi.distance_transform_edt(~channels) <= 3
        codes[channels | (near_channel & (local_relief <= 0) & (grade <= 0.045))] = 1
    codes[~land] = SUBMERGED
    return codes


def copper_occurrences(seed, rock, exposure, dry, legacy):
    """Keep the established bog-iron occurrences and try a granite-contact copper model."""
    # The historical sampler shares draws between iron and copper. Resolve its cell
    # collisions in the original order before replacing copper, to keep iron identical.
    original = {}
    for deposit in legacy:
        if not deposit["hidden"] or deposit["cell"] not in original:
            original[deposit["cell"]] = deposit
    iron = [d for d in original.values() if d["mineral"] == "bog iron"]
    granite = rock == 0
    country = np.isin(rock, [1, 2, 5])
    if not granite.any() or not country.any():
        return iron
    host = dry & (granite | country)
    zone = host & (ndi.distance_transform_edt(~granite) <= 8)
    zone &= ndi.distance_transform_edt(~country) <= 8
    rng = np.random.default_rng(np.random.SeedSequence([seed, 5502]))
    height, width = rock.shape
    occupied = {d["cell"] for d in iron}
    deposits = list(iron)
    for hidden in (False, True):
        eligible = zone if hidden else zone & (exposure == 2)
        for y in range(0, height, 16):
            for x in range(0, width, 16):
                cells = np.argwhere(eligible[y : y + 16, x : x + 16])
                if not len(cells) or rng.random() >= 0.48:
                    continue
                row, col = cells[rng.integers(len(cells))] + [y, x]
                cell = int(row * width + col)
                if cell in occupied:
                    continue
                dy, dx = ((1, 0), (0, 1), (1, 1), (1, -1))[rng.integers(4)]
                trace = [cell]
                for sign in (-1, 1):
                    arm = []
                    for distance in range(1, int(rng.integers(2, 6))):
                        yy, xx = row + sign * dy * distance, col + sign * dx * distance
                        if not (0 <= yy < height and 0 <= xx < width and host[yy, xx]):
                            break
                        next_cell = int(yy * width + xx)
                        if next_cell in occupied:
                            break
                        arm.append(next_cell)
                    trace = arm[::-1] + trace if sign < 0 else trace + arm
                occupied.update(trace)
                deposits.append(
                    {"mineral": "copper", "cell": cell, "hidden": hidden, "trace": trace}
                )
    return deposits


def quarry_sources(seed, rock, exposure):
    """Sparse workable outcrops. The two sandstone units can supply suitable grit locally."""
    rng = np.random.default_rng(np.random.SeedSequence([seed, 5503]))
    suitable = (exposure == 2) & np.isin(rock, [2, 5, 6])
    height, width = rock.shape
    sources = []
    for y in range(0, height, 8):
        for x in range(0, width, 8):
            options = np.argwhere(suitable[y : y + 8, x : x + 8])
            if len(options) and rng.random() < 0.35:
                yy, xx = options[rng.integers(len(options))] + [y, x]
                sources.append(
                    {
                        "cell": int(yy * width + xx),
                        "kind": "basalt" if rock[yy, xx] == 6 else "sandstone",
                    }
                )
    return sources
