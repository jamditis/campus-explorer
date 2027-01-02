"""Writes the pictures of our own map for the screens of `office.py` to `screen_map.json`.

    python blender/scripted/screen_map.py      (needs shapely)

The lines and the colours are those of the viewer's small map (`viewer/map-campus.json`,
`viewer/map-math.js`), with no street names. A picture is a list of parts, the whole land first and
then what lies on it, none over another:
[part of the map, colour, points (thousandths of the picture's width, from its middle), triangles].
`near` shows the campus round the College of Communication and Media, `wide` the land round it."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SHAPE = 0.314 / 0.544  # height to width of a monitor's glass
COLLEGE = (-2.0, 10.0)  # metres east and south of the model's origin
# metres across, the least building (square metres), the simplest outline kept (metres), street
# widths by kind (freeway, main, through, side, service) in metres; 0 leaves a kind out
VIEWS = {
    "near": (620.0, 250, 2.5, (16, 14, 11, 8, 5)),
    "wide": (1900.0, 1500, 7.0, (34, 28, 20, 9, 0)),
}


def rings(line):
    """A line of the map's file in metres: the first point, then steps of a quarter metre."""
    x = z = 0
    out = []
    for dx, dz in zip(line[::2], line[1::2], strict=True):
        x, z = x + dx, z + dz
        out.append((x / 4, z / 4))
    return out


def picture(data, across, least, simple, widths):
    from shapely import constrained_delaunay_triangles, unary_union
    from shapely.geometry import LineString, Point, Polygon, box

    (x, z), w, h = COLLEGE, across / 2, across * SHAPE / 2
    window = box(x - w, z - h, x + w, z + h)

    def area(outlines):
        whole = Polygon(rings(outlines[0]), [rings(r) for r in outlines[1:]])
        return whole.buffer(0)

    streets, main = [], []
    for kind, _, _, line in data["roads"]:
        if widths[kind] and len(line) > 2:
            road = LineString(rings(line)).simplify(simple / 2)
            (main if kind < 2 else streets).append(
                road.buffer(widths[kind] / 2, quad_segs=1, join_style="mitre", mitre_limit=2)
            )
    halls = [
        Polygon(rings(line)).buffer(0)
        for own, size, line in data["buildings"]
        if own and size >= least
    ]
    layers = [
        ("land", "#eef0f2", [window]),
        ("green", "#cfe0c4", [area(shape) for _, shape in data["green"]]),
        ("water", "#8cc0de", [area(shape) for shape in data["water"]]),
        ("street", "#ffffff", streets),
        ("main", "#ffd166", main),
        ("own", "#73859c", halls),
        ("here", "#c8102e", [Point(x, z).buffer(across * 0.016, quad_segs=3)]),
    ]
    flat, over = [], Polygon()
    for part, colour, shapes in reversed(layers):
        shape = unary_union([s for s in shapes if s.intersects(window)])
        shape = shape.simplify(0 if part == "here" else simple).intersection(window)
        # cut out what lies over it: the parts share one plane, with the whole land under them
        flat.insert(0, (part, colour, shape if part == "land" else shape.difference(over)))
        over = over.union(shape)
    out = []
    for part, colour, shape in flat:
        points, faces = {}, []
        for piece in getattr(shape, "geoms", [shape]):
            if piece.geom_type != "Polygon" or piece.area < least / 4:
                continue
            for t in constrained_delaunay_triangles(piece).geoms:
                ring = list(t.exterior.coords)[:3]
                if not t.exterior.is_ccw:
                    ring.reverse()
                at = [
                    (round((a - x) / across * 1000), round((z - b) / across * 1000))
                    for a, b in ring
                ]
                (ax, ay), (bx, by), (cx, cy) = at = at[::-1]  # south is down: turn it round
                if (bx - ax) * (cy - ay) > (by - ay) * (cx - ax):  # not flat after the rounding
                    faces.append([points.setdefault(p, len(points)) for p in at])
        if faces:
            out.append([part, colour, [list(p) for p in points], faces])
    return out


def main():
    data = json.loads((ROOT / "viewer/map-campus.json").read_text())
    made = {name: picture(data, *view) for name, view in VIEWS.items()}
    for name, layers in made.items():
        print(name, sum(len(layer[3]) for layer in layers), [(p, len(t)) for p, _, _, t in layers])
    about = {
        "about": "screen_map.py makes these pictures of the viewer's small map for screens",
        "licence": data["licence"],
    }
    path = Path(__file__).with_suffix(".json")
    path.write_text(json.dumps({**about, **made}, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
