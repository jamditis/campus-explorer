"""Words on an inside wall: capitals (letters.py) or somebody's own hand. Pure Python (no bpy).

A floor's `writing` is a list of {"name", "text", "from", "to": [x, y] where the line begins and
ends for its reader, "z": its foot, "height", "kind", "colour"}. The words fill the line from `from`
to `to`; they are flat, a few millimetres off the wall, and look at the reader. With `hand` (a file
beside this one) they are the outlines of real handwriting, {"width", "shapes": [[outline, holes
...], ...]} on a field 1 high; the line then has the height that its length gives. With `flat` they
lie on the floor at `z`, to be read by somebody who stands at their foot. With `down` they are
turned a quarter to the right and run that many metres down from `z`; `from` to `to` is then the
height of the letters, from their feet.
"""

import json
import math
from pathlib import Path

import geom
import letters

PROUD = 0.004
HERE = Path(__file__).resolve().parent


def shapes(spec):
    """Each piece of ink as rings of (along, up) in metres: its outline, then its holes."""
    long = math.dist(spec["from"], spec["to"])
    if spec.get("down"):  # along the wall is up the letters, and down the wall along the words
        ink = letters.fitted(spec["text"], 0.0, spec["down"], 0.0, long)
        turned = [[(y, -x) for x, y in ring] for ring in ink]
        return [[ring if geom.area(ring) > 0 else ring[::-1]] for ring in turned]
    if spec.get("hand"):
        trace = json.loads((HERE / spec["hand"]).read_text())
        k = long / trace["width"]
        return [[[(x * k, y * k) for x, y in ring] for ring in shape] for shape in trace["shapes"]]
    flat = letters.fitted(spec["text"], 0.0, long, 0.0, spec["height"])
    return [[ring if geom.area(ring) > 0 else ring[::-1]] for ring in flat]


def pieces(spec):
    """The same on the wall: rings of [x, y, z], outlines anticlockwise for the reader."""
    (x0, y0), (x1, y1) = spec["from"], spec["to"]
    long = math.dist((x0, y0), (x1, y1))
    ux, uy = (x1 - x0) / long, (y1 - y0) / long
    if spec.get("flat"):
        return [
            [
                [(x0 + ux * s - uy * t, y0 + uy * s + ux * t, spec["z"] + PROUD) for s, t in r]
                for r in q
            ]
            for q in shapes(spec)
        ]
    nx, ny = uy * PROUD, -ux * PROUD  # towards the reader
    return [
        [[(x0 + ux * s + nx, y0 + uy * s + ny, spec["z"] + z) for s, z in ring] for ring in shape]
        for shape in shapes(spec)
    ]
