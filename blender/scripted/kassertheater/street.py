"""The white wall under the south arcade, from its sill down to the street and on to the terrace's
wall, with what the photographs show on it: the joints, six louvres, four low windows, the loading
door, a door with a lamp, and the fire fittings between them. Pure, like gallery.py; the wall's face
is one relief (relief.py)."""

from facade import masonry
from facade.lines import heading
from facade.relief import Patch, rim, skin, walk, window

from . import gallery
from .galleryfit import disc


def solid(line, a, z, patches, thick):
    """A slab of wall with a relief for a face, closed by its ends, its top, its foot and its back:
    {material key: faces}."""
    corners = [(a[0], z[0]), (a[1], z[0]), (a[1], z[1]), (a[0], z[1])]
    out = skin(line, a, z, patches, nodes=corners)
    edge = rim(out)
    front, back = ([(*line.at(x, d), h) for x, h in corners] for d in (0, thick))
    for k in range(4):
        along = walk(edge, front[k - 1], front[k])
        out["wall"].append([*along[::-1], back[k - 1], back[k]])
    out["wall"].append(back[::-1])
    return out


def patches(g):
    """What does not lie in the wall's plane: thin joints at every pier and every arch's middle,
    the louvres, the windows and the two doors."""
    p = g.plan["street"]
    wide, deep = p["groove"]
    out = [
        Patch(a - wide / 2, a + wide / 2, p["foot"], g.plan["joint"][0], deep, "wall")
        for a in gallery.joints(g)
    ]
    v = p["louvres"]
    for m in v["at"]:
        a, (z0, z1), bar = (m - v["wide"] / 2, m + v["wide"] / 2), v["z"], 0.04
        out += [
            Patch(*a, z0, z1, 0.01, "louvre"),
            Patch(a[0] + bar, a[1] - bar, z0 + bar, z1 - bar, 0.09, "shade"),
        ]
        step = (z1 - z0 - 2 * bar) / v["blades"]
        for k in range(v["blades"]):
            low = z0 + bar + k * step
            out.append(Patch(a[0] + bar, a[1] - bar, low, low + 0.82 * step, 0.03, "louvre"))
    w = p["windows"]
    for m in w["at"]:
        out += window((m - w["wide"] / 2, m + w["wide"] / 2), w["z"], 0.1, 0.05)
    for d in (p["gate"], p["door"]):
        out.append(Patch(*d["a"], *d["z"], d["deep"], d["leaf"]))
    a, z, deep = p["gate"]["a"], p["gate"]["z"], p["gate"]["deep"]
    out.append(Patch(*a, z[1] - p["gate"]["hood"], z[1], deep - 0.12, "wall"))
    n = p["gate"]["slats"]
    for k in range(1, n):  # the seams between the door's sections
        h = z[0] + (z[1] - p["gate"]["hood"] - z[0]) * k / n
        out.append(Patch(*a, h - 0.01, h + 0.01, deep + 0.015, p["gate"]["leaf"]))
    return out


def walls(g):
    """The wall under the arches, and the thinner low one from the corner pier to the terrace's."""
    z, thin = (g.plan["street"]["foot"], g.plan["joint"][0]), g.plan["curb"]["inner"]
    thin = g.outer.reach((g.past, thin))[1]
    spans = ((g.west, g.east), g.thick), ((g.east, g.past), thin)
    return [
        piece for a, thick in spans for piece in solid(g.outer, a, z, patches(g), thick).items()
    ]


def fittings(g):
    """The lamp over the door, the door's pull, the signs, the bell, the hose connection, the small
    boxes beside it, and the post at the loading door."""
    line, faces = g.outer, {}
    for key, a0, a1, z0, z1, out, in_ in g.plan["street"]["boxes"]:
        faces.setdefault(key, []).extend(masonry.block(line, (a0, a1), (-out, in_), (z0, z1)))
    for key, a, z, r, out in g.plan["street"]["rounds"]:
        faces.setdefault(key, []).extend(boss(line, a, z, r, out))
    for key, a, d, r, z0, z1 in g.plan["street"]["posts"]:
        faces.setdefault(key, []).extend(disc(*line.at(a, -d), r, z0, z1))
    return list(faces.items())


def boss(line, a, z, r, out):
    """A round body on the wall that stands `out` proud of it."""
    ring = [(a + r * x, z + r * y) for x, y in map(heading, range(0, 360, 30))]
    low, high = ([(*line.at(x, d), h) for x, h in ring] for d in (0.02, -out))
    sides = [[low[k - 1], low[k], high[k], high[k - 1]] for k in range(12)]
    return [*sides, high, low[::-1]]
