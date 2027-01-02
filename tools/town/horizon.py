"""The land that the campus's own far land leaves open, as a net of heights.

The model's far land (models/main/context.glb, BD_farfield_3DEP_ortho) was made for the eye on the
ground of the campus: it ends 1.4 km west and 3.3 km north of it, and has a hole where the campus
stands. From the air that is an edge in the sky, and from a place south of the campus a hole in the
ground too. This net lies under it and goes on so far that the haze has hidden all land before the
net ends (29 km, viewer/haze-math.js HAZE_END), from wherever a visitor flies over either place:
300 m wide near both places, 600 m over the hills round Paterson, 2 km wide far out.

usage: python tools/town/horizon.py OUT.json HEIGHTS.tif        (fetches HEIGHTS.tif once)

Heights from the USGS 3D Elevation Program (public domain), less what the earth's curve takes off
from the campus on, as in the far land itself (tools/skyline/build.py, DROP).
"""

import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

DEM = "https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage"
E0, N0, FT = 575880.0, 738340.0, 3937 / 1200  # the campus's frame in the state's (plan.py)
DROP = 6.83e-8  # m per m2
FINE, HILLS, WIDE = 300, 600, 2000  # metres between two heights
# metres east and south: where the net begins, then up to where with which step. Lines lie at 1950 m
# on each side, where the campus's own 4 km of ground end (viewer/horizon-math.js SKIRT)
X = (-32000, (-9000, WIDE), (-1950, FINE), (1950, FINE), (5550, HILLS), (32000, WIDE))
Z = (-32000, (-12900, WIDE), (-6000, HILLS), (-1950, FINE), (1950, FINE), (11100, FINE),
     (39000, WIDE))  # fmt: skip


def axis(start, *spans):
    """The lines of the net: each span has steps of one length, as near to the one it asks for as
    whole steps come."""
    out = [start]
    for end, step in spans:
        a, n = out[-1], max(1, round((end - out[-1]) / step))
        out += [round(a + (end - a) * (i + 1) / n) for i in range(n)]
    return out


def fetch(path):
    """The heights of the whole box as one picture of numbers, FINE metres to a point."""
    w, h = round((X[-1][0] - X[0]) / FINE), round((Z[-1][0] - Z[0]) / FINE)
    west, north = E0 + X[0] * FT, N0 - Z[0] * FT
    box = (west, north - h * FINE * FT, west + w * FINE * FT, north)
    ask = {"bbox": ",".join(f"{v:.1f}" for v in box), "bboxSR": 6527, "imageSR": 6527,
           "size": f"{w},{h}", "format": "tiff", "pixelType": "F32",
           "interpolation": "RSP_BilinearInterpolation", "f": "image"}  # fmt: skip
    req = urllib.request.Request(f"{DEM}?{urllib.parse.urlencode(ask)}",
                                 headers={"User-Agent": "places-builder/1.0"})  # fmt: skip
    with urllib.request.urlopen(req, timeout=180) as r:
        Path(path).write_bytes(r.read())


def samples(points, path):
    """Heights in metres at (x, z) of the campus's frame, between the four points round each."""
    import numpy as np
    from PIL import Image

    img = np.asarray(Image.open(path), dtype=float)
    img = np.where((img > -100) & (img < 2000), img, 0.0)
    h, w = img.shape
    out = []
    for x, z in points:
        u, v = ((x - X[0]) / FINE - 0.5, (z - Z[0]) / FINE - 0.5)
        u, v = min(max(u, 0), w - 1.001), min(max(v, 0), h - 1.001)
        i, j, s, t = int(u), int(v), u % 1, v % 1
        top = img[j, i] * (1 - s) + img[j, i + 1] * s
        low = img[j + 1, i] * (1 - s) + img[j + 1, i + 1] * s
        out.append(top * (1 - t) + low * t)
    return out


def net(xs, zs, heights):
    """Whole metres, row by row from the north; no land lies under the sea."""
    flat = [(x, z) for z in zs for x in xs]
    return [round(max(h, 0.0) - DROP * (x * x + z * z)) for (x, z), h in
            zip(flat, heights, strict=True)]  # fmt: skip


def main(out, cache):
    xs, zs = axis(*X), axis(*Z)
    cache = Path(cache)
    if not cache.exists():
        fetch(cache)
    y = net(xs, zs, samples([(x, z) for z in zs for x in xs], cache))
    about = ("The land that the far land of the campus leaves open, heights in whole metres, "
             "rows from the north (tools/town/horizon.py)")  # fmt: skip
    data = {"about": about, "source": "USGS 3DEP, public domain", "xs": xs, "zs": zs, "y": y}
    Path(out).write_text(json.dumps(data, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:])
