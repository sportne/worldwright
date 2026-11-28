# Mapgen4-style relief in Python

The regional atlas previously ran Mapgen4 through Node for one step: the seeded relief raster and the rainfall at each mesh region. All later stages were Python. The creator asked for the same algorithms in Python, assembled in roughly the same way, without requiring bit-identical output. `worldwright.mapgen` now provides that step, and Node is no longer part of generation.

## What was implemented

The implementation follows the pinned Mapgen4 source at `c1d8cb018a11a8b9e17d59233c36c176429d37eb`. Only the parts the atlas consumed were rebuilt. [map.ts](https://github.com/redblobgames/mapgen4/blob/c1d8cb018a11a8b9e17d59233c36c176429d37eb/map.ts) · [painting.ts](https://github.com/redblobgames/mapgen4/blob/c1d8cb018a11a8b9e17d59233c36c176429d37eb/painting.ts) · [geometry.ts](https://github.com/redblobgames/mapgen4/blob/c1d8cb018a11a8b9e17d59233c36c176429d37eb/geometry.ts)

| Stage | Mapgen4 approach | Python version |
| --- | --- | --- |
| Random numbers and noise | A hash-based generator (`@redblobgames/prng`, `hash-int`) seeds `simplex-noise` 2D | Same hash, permutation table and simplex corners, vectorized with NumPy. The 128 × 128 land-shape grid for seed 9001 is identical to Mapgen4's saved output. |
| Land shape | Five-octave noise with an island falloff and folded mountain ridges on a 128 × 128 grid | Same formula |
| Mesh | Poisson-disc points with fixed seed 12345, interior and exterior boundary rows, and mountain peaks at 35-unit spacing, triangulated by Delaunator | Independent sampler using the same rule: candidates on a circle just outside the radius, stepped around each active point. SciPy's Qhull does the triangulation. The mesh has 151,910 regions and 643 peaks, against upstream's 150,905 and 641. |
| Elevation | Bilinear land shape, coastline noise, simplex hills, and mountains that fall away with breadth-first distance from the nearest peak | Same mix. SciPy breadth-first search gives the distance. Mapgen4 starts that search at −1 on the peaks, which makes mountains slightly taller and the peak triangles small rings, and the Python version mirrors this. |
| Rainfall | Regions in wind order take humidity from upwind neighbors, rain on rising ground, and evaporate from the sea | Same loop and parameters |
| Drainage and carving | A priority flood from deep ocean sets downslope sides. Flow accumulates, and each trunk is lowered to its tributary. | Same, using `heapq` |
| Height raster | Every mesh side becomes a ridge or valley triangle, rasterized at 1 km cell centres | The cell centre is located in its mesh triangle, and the same ridge or valley half is interpolated |

The ghost triangles that Delaunator adds outside the hull are omitted. Edges on the hull are always ridges, as in Mapgen4, because they touch the exterior boundary row. The Node adapter's rainfall arrived as 32-bit floats and was widened before use. The first Python wiring kept 32 bits. On seed 9022 that left a closed lake 1.8 × 10⁻⁸ m³/s out of balance, and the lake model's budget check stopped generation. Rainfall is now returned in double precision, and the check passes on all seven seeds below. The failure message now names the lake and its loss.

## Comparison with saved Node regions

Seven regions generated through Node supplied the reference. For each seed, the Python relief ran with that region's saved wind angle. Land uses the atlas's own sea level at the 60th height percentile. Height quantiles are in native relief units above that sea level. Precipitation uses the atlas's nearest-region conversion to millimetres a year.

| Seed | Land and sea agree | Height correlation | Correlation on shared land | 98th percentile of land, Node / Python | Precipitation correlation on land | Mean land precipitation, Node / Python (mm) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 9001 | 99.9% | 0.986 | 0.863 | 0.492 / 0.484 | 0.989 | 985 / 988 |
| 9003 | 99.8% | 0.993 | 0.843 | 0.270 / 0.259 | 0.975 | 1012 / 1023 |
| 9004 | 99.1% | 0.987 | 0.807 | 0.384 / 0.381 | 0.975 | 893 / 893 |
| 9017 | 99.9% | 0.986 | 0.850 | 0.481 / 0.499 | 0.988 | 949 / 945 |
| 9018 | 99.9% | 0.990 | 0.862 | 0.433 / 0.430 | 0.981 | 1006 / 1003 |
| 9021 | 98.9% | 0.985 | 0.814 | 0.440 / 0.410 | 0.982 | 922 / 927 |
| 9022 | 98.5% | 0.981 | 0.809 | 0.543 / 0.523 | 0.975 | 764 / 782 |

Coastlines, islands and mountain ranges are recognizably the same on every seed. Individual peaks sit at different mesh points because the sampler and triangulation differ. That is the main reason correlation on land stays near 0.8–0.86 while the overall correlation is about 0.98–0.99. The atlas rescales relief so the 98th percentile of land is 1,500 m. Remaining differences in that percentile change the metres-per-unit scale, not the shape of the region.

These are new worlds for the same seeds. Rivers, lakes, biomes and the settlement history are recomputed from the new relief. Specific places named in earlier reviews may move or change, even where the region looks the same. Regions saved before generator version 7 keep their Node relief.

## Cost

The shared mesh takes about 13 seconds to build once per process. Each seed's relief and rainfall then take about 1.5 seconds. Measured on Windows with Python 3.12.10, NumPy 2.2.6 and SciPy 1.15.3. Generation needs no Node, pnpm, esbuild or terrain bundle.

## Reproduce

The comparison script is the workspace file `runs/python-relief/compare.py`. It reads the seven saved regions listed in the script and writes `metrics.json` and `relief-comparison.png` beside itself. Unit tests in `tests/test_mapgen.py` pin the seed 9001 land-shape grid. They also check Poisson spacing and coverage, windward rain on a ridge, and that every land triangle drains to deep water without rising.

## Licensing

`worldwright.mapgen` is written for Worldwright and contains no upstream source. It follows Mapgen4's published design and parameters closely. Its header credits Mapgen4 (Apache-2.0), `@redblobgames/prng` (Apache-2.0) and `simplex-noise` (MIT). Whether this close reimplementation should carry Apache-2.0 notices in addition to that credit is a creator decision before distribution. [Reuse inventory](reuse.md)
