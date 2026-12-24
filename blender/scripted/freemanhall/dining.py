"""The dining hall's walls: a high block with walls of glass, a low one west of it and the link with
the patio's entrance between them and the tower. Sides that no photograph shows are parts of their
own. Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out.
"""

from facade import blocks
from facade.carved import Side, shell

from . import entrances
from .machines import gathered


def side(v):
    return Side(*v["side"])


def glazing(v):
    """A wall of glass in white bars: `lights` of one width between two ends, in each the `rows`
    [z0, z1, material key] from below. It runs `lap` into the walls round it."""
    wall, (a0, a1), (z0, z1), face, back = side(v), v["wall"], v["z"], v["face"], v["back"]
    lap, half, n = 0.05, v["post"] / 2, v["lights"]
    out = [wall.box((a0 - lap, a1 + lap), (face, back + lap), (z0 - lap, z1 + lap), "white_frame")]
    step = (a1 - a0) / n
    for k in range(n):
        x = a0 + k * step + half, a0 + (k + 1) * step - half
        for low, high, key in v["rows"]:
            out.append(wall.box(x, (face, face + 0.04), (low, high), None))
            out.append(wall.box(x, (face + 0.04, back), (low, high), key))
    for k in range(n + 1):
        c = a0 + k * step
        x = max(c - half, a0), min(c + half, a1)
        out.append(wall.box(x, (face - v["proud"], back), (z0, z1), "white_frame"))
    return out


def slope(v, z):
    """A block under the link's sloping roof: its (s, z) outline between two values of u."""
    ring = [(s, h + z) for s, h in v["top"]]
    ring = [(v["s"][0], v["foot"]), (v["s"][1], v["foot"]), *ring[::-1]]
    return prism(ring, v["u"])


def prism(ring, u):
    """A closed bar along u; `ring` is its outline (s, z), with s to the right and z up."""
    near, far = ([(s, w, z) for s, z in ring] for w in u)
    n = len(ring)
    rim = [[near[i], far[i], far[(i + 1) % n], near[(i + 1) % n]] for i in range(n)]
    return [near, far[::-1], *rim]


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    made = {}
    holes = [side(v).box(v["wall"], (-0.5, v["back"]), v["z"], None) for v in plan["glass"]]
    holes += [side(v).box(a, (-0.5, d), z, None) for v in plan["niches"] for a, d, z in v["holes"]]
    for v in plan["blocks"]:
        boxes = [(*map(tuple, box), v["key"]) for box in v["boxes"]]
        made.setdefault(v["label"], []).append(shell([*boxes, *holes]))
    glass = {}  # one solid for each label: walls of glass beside one another share a post
    for v in plan["glass"]:
        glass.setdefault(v["label"], []).extend(glazing(v))
    for label, boxes in glass.items():
        made.setdefault(label, []).append(shell(boxes))
    link = plan["link"]
    made.setdefault(link["label"], []).append({"brick": slope(link, -link["under"])})
    for v in plan["fronts"]:
        held = made.setdefault(v["label"], [])
        held.append(shell(entrances.frontage(v, side(v))))
        held += [{"silver": entrances.pull(p, side(v))} for p in v.get("pulls", ())]
    for label, key, s, u, z in plan["boxes"]:
        made.setdefault(label, []).append({key: blocks.box(s, u, z)})
    return [(label, gathered(pieces), []) for label, pieces in made.items()]
