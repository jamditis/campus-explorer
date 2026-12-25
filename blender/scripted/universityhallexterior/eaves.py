"""The eaves of the tiled roofs, all of one kind: a metal gutter under the lowest tiles, behind it
a level soffit, a board on the wall under it (or none), short beam ends, and square downpipes. Pure;
a path runs to the right as seen from outside, an outline is anticlockwise.

An eave is a dict: `over`, how far the tiles' edge lies out from the wall, the `gutter`'s depth and
height, how far the `soffit` lies under the edge, the `board` (its thickness and height) if it has
one, the `arms`: their width, their height, how far they stop behind the gutter, their pitch, and
the `steps` in which the soffit comes down toward its edge: [how far from the edge, how much].
An eave with a `fascia` has a flat board of that depth and height instead of the gutter.
"""

from facade import blocks, lowroof
from facade.lines import steps


def profiles(e, z):
    """{material: the ring of (out from the edge of the tiles, z)} for an edge at the height z."""
    if "fascia" in e:
        return _boarded(e, z)
    (deep, high), low, over = e["gutter"], z - e["soffit"], e["over"]
    foot, lip = z - high, z - 0.05  # the lip lies under the board that carries the tiles
    gutter = [
        (-deep, foot),
        (-0.45 * deep, foot),
        (-0.3 * deep, foot + 0.3 * (lip - foot)),
        (0.0, foot + 0.72 * (lip - foot)),
        (0.02, foot + 0.8 * (lip - foot)),
        (0.02, lip),
        (-deep, lip),
    ]
    top = min(low + 0.06, foot)
    under, before = [(-over - 0.05, low)], 0.0
    for d, h in e.get("steps", ()):
        under += [(-d, low - before), (-d, low - h)]
        before = h
    soffit = [*under, (-deep + 0.01, low - before), (-deep + 0.01, top), (-over - 0.05, top)]
    if "board" not in e:
        return {"frame": [gutter], "soffit": [soffit]}
    thick, tall = e["board"]
    board = [(-over - 0.08, low - tall), (-over + thick, low - tall), (-over + thick, low + 0.03),
             (-over - 0.08, low + 0.03)]  # fmt: skip
    return {"frame": [gutter, board], "soffit": [soffit]}


def _boarded(e, z):
    """An eave closed by a board with a small lip under the tiles, and a level soffit behind it."""
    (deep, high), over, low = e["fascia"], e["over"], z - e["soffit"]
    foot = z - high
    board = [
        (-deep, foot),
        (0.0, foot),
        (0.0, z - 0.16),
        (0.03, z - 0.14),
        (0.03, z - 0.05),
        (-deep, z - 0.05),
    ]
    soffit = [(-over - 0.05, low), (-deep, low), (-deep, low + 0.06)]
    return {"frame": [board], "soffit": [[*soffit, (-over - 0.05, low + 0.06)]]}


def round_all(ring, z, e):
    """The eave round a whole roof whose lowest tiles end over the outline `ring`."""
    made = {key: [f for p in some for f in blocks.loop(ring, p)]
            for key, some in profiles(e, z).items()}  # fmt: skip
    for p, q in zip(ring, [*ring[1:], ring[0]], strict=True):
        made["soffit"] += arms(p, q, z, e, (e["over"] + 0.3, e["over"] + 0.3))
    return made


def along(points, z, e, ends=(0.4, 0.4)):
    """The eave along a path, closed at its ends; `ends` is how far from each the first and the
    last beam end stand."""
    made = {key: [f for p in some for f in blocks.strip(points, p)]
            for key, some in profiles(e, z).items()}  # fmt: skip
    corner = e["over"] + 0.3
    last = len(points) - 2
    for k, (p, q) in enumerate(zip(points, points[1:], strict=False)):
        near = ends[0] if k == 0 else corner, ends[1] if k == last else corner
        made["soffit"] += arms(p, q, z, e, near)
    return made


def arms(p, q, z, e, ends):
    """The beam ends under the soffit between two corners of the edge."""
    if not e.get("arms"):
        return []
    (wide, high, stop, pitch), low = e["arms"], z - e["soffit"]
    line, long = blocks.side([p, q], 0)
    first, last = ends[0], long - ends[1]
    if last - first < 0:
        return []
    near, far = -e["over"] - 0.03, -e["gutter"][0] - stop
    ring = [(near, low - high), (far, low - high), (far, low + 0.03), (near, low + 0.03)]
    places = steps(first, last, pitch) if last - first > 0.5 * pitch else [(first + last) / 2]
    return [f for a in places for f in lowroof.bracket(line, a, wide, ring)]


def downpipe(line, a, z, e, n):
    """A square pipe before the wall `line` at the place `a`: from the gutter it leans back to the
    wall and runs down it. `z` are the height of the tiles' edge and of its foot; `n` has how
    `wide` it is, how far its straps are apart and, for deep eaves, through how much height it leans
    back at the most; with a `jog` [z, out] it steps out before a base that begins there. Under a
    gutter that ends at the wall it runs straight down."""
    top, foot, w = z[0] - e["gutter"][1], z[1], n["wide"]
    out, near = e["over"] - 0.5 * e["gutter"][0] + 0.02, 0.03 + w / 2
    lean = min(0.95 * (out - near), n.get("lean", 9.0), top - foot - 0.4)
    path = [(out, top + 0.05), (out, top - 0.12), (near, top - 0.12 - lean), (near, foot)]
    if out - near < 0.02:
        path = [(near, top + 0.05), (near, foot)]
    high = path[-2][1]
    if "jog" in n:
        step, more = n["jog"]
        path[-1:] = [(near, step + more), (near + more, step), (near + more, foot)]
        foot = step + more
    points = [(*line.at(a, -o), h) for o, h in path[::-1]]
    faces = lowroof.square_pipe(points, w, line.w)
    h, straps = foot + 0.5, []
    while h < high - 0.2:
        far = near + w / 2 + 0.015
        ring = [(-0.03, h), (far, h), (far, h + 0.05), (-0.03, h + 0.05)]
        straps += lowroof.bracket(line, a, w + 0.05, ring)
        h += n["strap"]
    return faces + straps
