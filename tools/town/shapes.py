"""Plan geometry that the ground, the station and the roofs share: triangles of an outline, one net
of faces from several outlines. Needs shapely."""

import shapely
from shapely.geometry import LineString, box
from shapely.ops import polygonize, unary_union
from shapely.strtree import STRtree


def cdt(poly):
    """Triangles of a polygon with holes, anticlockwise."""
    out = []
    for t in shapely.constrained_delaunay_triangles(poly).geoms:
        c = shapely.geometry.polygon.orient(t).exterior.coords[:-1]
        if t.area > 1e-6:
            out.append([(p[0], p[1]) for p in c])
    return out


def areas(shape):
    """The areas of a shape. A union can leave lines beside them, and then it has no boundary."""
    return [g for g in getattr(shape, "geoms", [shape]) if g.area > 0]


def faces_of(shapes, bounds, cell, lines=()):
    """One net of faces from several outlines and a square grid: neighbours share every point.
    `lines`: creases that the net follows too.
    Returns [(polygon, name of the first shape in `shapes` that holds it)]."""
    parts = {k: areas(s) for k, s in shapes.items()}
    x0, y0, x1, y1 = bounds
    net = [box(*bounds).boundary]
    net += [LineString([(x, y0), (x, y1)]) for x in frange(x0, x1, cell)]
    net += [LineString([(x0, y), (x1, y)]) for y in frange(y0, y1, cell)]
    net += [g.boundary for own in parts.values() for g in own]
    net += lines
    net = unary_union(shapely.set_precision(net, 0.01))
    trees = {k: STRtree(own) for k, own in parts.items()}
    out = []
    for f in polygonize(net):
        if f.area < 1e-3:
            continue
        c = f.representative_point()
        name = next((k for k in shapes
                     if any(parts[k][i].contains(c) for i in trees[k].query(c))), None)  # fmt: skip
        out.append((f, name))
    return out


def fine(shape, step=2.5):
    """Lines every `step` metres over a shape, for `lines` of `faces_of`: under a thin sheet (a
    drive, pavers) the ground needs points as close as the sheet's, or a wide triangle of it comes
    up through the sheet."""
    if shape.is_empty:
        return []
    x0, y0, x1, y1 = (round(v / step) for v in shape.buffer(step).bounds)
    rows = [LineString([(i * step, y0 * step), (i * step, y1 * step)]) for i in range(x0, x1 + 1)]
    rows += [LineString([(x0 * step, j * step), (x1 * step, j * step)]) for j in range(y0, y1 + 1)]
    cut = shape.intersection(shapely.multilinestrings([r.coords for r in rows]))
    return [g for g in getattr(cut, "geoms", [cut]) if g.length > 0]


def sheet(shape):
    """Triangles of a thin sheet, with the points of `fine` in it."""
    net = unary_union([shape.segmentize(2.5).boundary, *fine(shape)])
    return [t for f in polygonize(net) if shape.contains(f.representative_point()) for t in cdt(f)]


def frange(a, b, step):
    n = round((b - a) / step)
    return [a + step * i for i in range(1, n)]


def edges(face):
    """The edges of a face, its inside on the left. A sliver under a millimetre wide rounds to a
    line that runs out and back: it has none, or it would part the two faces beside it."""
    f = shapely.geometry.polygon.orient(face)
    rings = [[(round(p[0], 3), round(p[1], 3)) for p in r.coords]
             for r in (f.exterior, *f.interiors)]  # fmt: skip
    both = [e for c in rings for e in zip(c, c[1:], strict=False)]
    seen = set(both)
    yield from ((a, b) for a, b in both if (b, a) not in seen)


def scraps(lawn, yard, ways, small=60.0):
    """A small patch of paving in the middle of a lawn, away from every street, walk and lot, is a
    dark spot in the aerial, not a drive: it goes to the lawn. Returns (lawn, yard)."""
    near, green = ways.buffer(0.4), lawn.buffer(0.15)
    take = lambda g: g.area < small and not g.intersects(near) and (  # noqa: E731
        g.exterior.intersection(green).length > 0.5 * g.exterior.length)  # fmt: skip
    parts = [g for g in getattr(yard, "geoms", [yard]) if g.geom_type == "Polygon"]
    out = [g for g in parts if take(g)]
    keep = [g for g in parts if not take(g)]
    return unary_union([lawn, *(g.buffer(0.02) for g in out)]), unary_union(keep)


def edge_strips(rows, wide=3.0, near=2.5):
    """The ids of "buildings" that are only the edge of a mapped one: the scan's roof lies a little
    off the map's outline, and what is left beside it is a strip not `wide` metres across. `rows`:
    (id, outline, on the map or not)."""
    known = [g for _, g, mapped in rows if mapped]
    tree = STRtree(known)
    return {k for k, g, mapped in rows
            if not mapped and g.buffer(-wide / 2).is_empty
            and len(tree.query(g, predicate="dwithin", distance=near))}  # fmt: skip
