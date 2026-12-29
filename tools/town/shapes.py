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


def faces_of(shapes, bounds, cell):
    """One net of faces from several outlines and a square grid: neighbours share every point.
    Returns [(polygon, name of the first shape in `shapes` that holds it)]."""
    x0, y0, x1, y1 = bounds
    net = [box(*bounds).boundary]
    net += [LineString([(x, y0), (x, y1)]) for x in frange(x0, x1, cell)]
    net += [LineString([(x0, y), (x1, y)]) for y in frange(y0, y1, cell)]
    net += [s.boundary for s in shapes.values()]
    net = unary_union(shapely.set_precision(net, 0.01))
    trees = {k: STRtree(parts := list(getattr(s, "geoms", [s]))) for k, s in shapes.items()}
    parts = {k: list(getattr(s, "geoms", [s])) for k, s in shapes.items()}
    out = []
    for f in polygonize(net):
        if f.area < 1e-3:
            continue
        c = f.representative_point()
        name = next((k for k in shapes
                     if any(parts[k][i].contains(c) for i in trees[k].query(c))), None)  # fmt: skip
        out.append((f, name))
    return out


def frange(a, b, step):
    n = round((b - a) / step)
    return [a + step * i for i in range(1, n)]


def edges(face):
    """The edges of a face, its inside on the left."""
    f = shapely.geometry.polygon.orient(face)
    for r in (f.exterior, *f.interiors):
        c = [(round(p[0], 3), round(p[1], 3)) for p in r.coords]
        yield from zip(c, c[1:], strict=False)
