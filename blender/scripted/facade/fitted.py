"""Windows, doors and shutters as closed bodies that stand in an opening of a lapped wall, so that
the wall's courses need not meet their frames point for point: the casing covers the opening's edge.

Pure. Everything is made in a place's own (a, d, h) as in lapped.py and put there by `at`.
"""

from .lapped import lapped
from .relief import Patch, rim, skin


class _Flat:
    """A line whose points are its own (a, d)."""

    @staticmethod
    def at(a, d=0.0):
        return a, d


def body(at, outline, front, patches, back, key):
    """A closed block over `outline` (a0, a1, h0, h1) from the depth `front` to `back`, whose face
    has `patches` (relief.py) that may not reach its edge: {material key: faces}."""
    a0, a1, h0, h1 = outline
    whole = Patch(a0 - 1, a1 + 1, h0 - 1, h1 + 1, front, key)
    made = skin(_Flat, (a0, a1), (h0, h1), [whole, *patches])
    edge = list(rim(made))
    sides = (
        (sorted(p for p in edge if abs(p[2] - h0) < NEAR), (a0, a1), lambda v: (v, back, h0)),
        (sorted((p for p in edge if abs(p[0] - a1) < NEAR), key=lambda p: p[2]), (h0, h1),
         lambda v: (a1, back, v)),
        (sorted((p for p in edge if abs(p[2] - h1) < NEAR), reverse=True), (a1, a0),
         lambda v: (v, back, h1)),
        (sorted((p for p in edge if abs(p[0] - a0) < NEAR), key=lambda p: -p[2]), (h1, h0),
         lambda v: (a0, back, v)),
    )  # fmt: skip
    for points, (first, last), behind in sides:
        made[key].append([*points[::-1], behind(first), behind(last)])
    made[key].append([(a0, back, h0), (a0, back, h1), (a1, back, h1), (a1, back, h0)])
    return {k: [[at(*p) for p in ring] for ring in faces] for k, faces in made.items()}


NEAR = 1e-3


def casing(spans, h, g):
    """The outline of the boards round openings side by side: (a0, a1, h0, h1)."""
    wide = g["casing"][0]
    return spans[0][0] - wide, spans[-1][1] + wide, h[0] - 0.04, h[1] + wide


def sash_window(at, spans, h, g, grid=(1, 1), rail=0.5, lower=None):
    """A window of double-hung sashes behind one casing. `spans` are the openings side by side,
    (a0, a1); `grid` parts each sash into panes across and up, `lower` the lower one if it differs.
    `g` holds the casing's width and how far it stands out (`casing`), the depth of the sashes
    (`sash`), of the panes behind them (`pane`), their `bar`, the thin `grille` and how deep the
    body goes (`back`)."""
    proud = g["casing"][1]
    (h0, h1), bar, deep = h, g["bar"], g["sash"] + g["pane"]
    outline = casing(spans, h, g)
    middle, patches = h0 + rail * (h1 - h0), []
    for a0, a1 in spans:
        patches.append(Patch(a0, a1, h0, h1, g["sash"], "sash"))
        halves = (h0 + bar, middle - bar / 2, lower or grid), (middle + bar / 2, h1 - bar, grid)
        for z0, z1, panes in halves:
            patches.append(Patch(a0 + bar, a1 - bar, z0, z1, deep, "glass"))
            patches += _bars((a0 + bar, a1 - bar), (z0, z1), g["sash"], g["grille"], panes)
    return body(at, outline, -proud, patches, g["back"], "trim")


def _bars(a, h, d, wide, grid):
    out = []
    for k in range(1, grid[0]):
        v = a[0] + k * (a[1] - a[0]) / grid[0]
        out.append(Patch(v - wide / 2, v + wide / 2, *h, d, "sash"))
    for k in range(1, grid[1]):
        v = h[0] + k * (h[1] - h[0]) / grid[1]
        out.append(Patch(*a, v - wide / 2, v + wide / 2, d, "sash"))
    return out


def fixed_pane(at, a, h, g, grid=(1, 1)):
    """A pane that does not open in the same casing: a picture window, a light over a door."""
    proud, bar = g["casing"][1], g["bar"]
    inner = (a[0] + bar, a[1] - bar), (h[0] + bar, h[1] - bar)
    patches = [
        Patch(*a, *h, g["sash"], "sash"),
        Patch(*inner[0], *inner[1], g["sash"] + g["pane"], "glass"),
        *_bars(*inner, g["sash"], g["grille"], grid),
    ]
    return body(at, casing([a], h, g), -proud, patches, g["back"], "trim")


def panelled_door(at, a, h, g, panels, lights=()):
    """A door leaf in its casing. `panels` and `lights` are parts of the leaf, (from the left, to,
    from below, to) in fractions of its width and height: recessed fields and panes."""
    proud, leaf = g["casing"][1], g["sash"]
    patches = [Patch(*a, *h, leaf, "door")]
    for key, fields in (("door", panels), ("glass", lights)):
        for x0, x1, y0, y1 in fields:
            w, t = a[1] - a[0], h[1] - h[0]
            place = a[0] + x0 * w, a[0] + x1 * w, h[0] + y0 * t, h[0] + y1 * t
            patches.append(Patch(*place, leaf + 0.018, key))
    return body(at, casing([a], h, g), -proud, patches, g["back"], "trim")


SIX_PANELS = [(x, y, p, q) for p, q in ((0.06, 0.34), (0.43, 0.72), (0.80, 0.94))
              for x, y in ((0.13, 0.46), (0.54, 0.87))]  # fmt: skip


def louvred_shutter(at, a, h, out, thick=0.04, stile=0.05, slat=0.18):
    """A shutter that lies against the wall: two stiles, three rails and sloping slats between
    them. `out` is how far its back stands from the plane d = 0."""
    (a0, a1), (h0, h1), mid = a, h, (h[0] + h[1]) / 2
    fields = ((h0 + stile, mid - stile / 2), (mid + stile / 2, h1 - stile))
    holes = [Patch(a0 + stile, a1 - stile, *f, -out - 0.016, "shutter") for f in fields]
    faces = body(at, (a0, a1, h0, h1), -out - thick, holes, -out, "shutter")["shutter"]
    for z0, z1 in fields:
        ring = [(a0 + stile, z0), (a1 - stile, z0), (a1 - stile, z1), (a0 + stile, z1)]
        n = max(1, round((z1 - z0) / slat))

        def deeper(x, d, y):
            return at(x, d - out - 0.030, y)

        made = lapped(deeper, ring, (z1 - z0) / n, 0.008, 0.015)
        faces += [r for v in made.values() for r in v]
    return faces
