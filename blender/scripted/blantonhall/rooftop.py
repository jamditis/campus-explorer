"""What stands on the roof of Blanton Hall: the raised roof with its white eave over a clerestory,
eight round fans, plain blocks and the long ducts. Pure; faces are rings of (s, u, z) that look
out.
"""

import math

from facade import blocks, lowroof, relief
from facade.lines import steps
from facade.masonry import block, prism


def raised(plan):
    """The eave as a band round the outline and the roof with a low ridge that fills it."""
    n = plan["roof"]
    ring = [tuple(p) for p in n["ring"]]
    band = blocks.loop(ring, n["fascia"])
    return [("white", band), ("deck", lid(blocks.drawn_in(ring, [0.3] * len(ring)), n))]


def lid(ring, n):
    """The roof between the eaves: it falls from the ridge at one `u` to both long sides."""
    u0, top, edge, foot = n["ridge"]["u"], n["ridge"]["z"], n["edge"], n["soffit"]
    fall = (top - edge) / (u0 - ring[0][1])
    whole = []  # the outline with a corner more where the ridge meets it
    for p, q in zip(ring, [*ring[1:], ring[0]], strict=True):
        whole.append(p)
        if (p[1] - u0) * (q[1] - u0) < 0:
            t = (u0 - p[1]) / (q[1] - p[1])
            whole.append((p[0] + t * (q[0] - p[0]), u0))
    high = [(s, u, top - fall * abs(u - u0)) for s, u in whole]
    front, back = ([p for p in high if way * (p[1] - u0) <= 1e-9] for way in (1, -1))
    at = back.index(max((p for p in back if p[1] == u0), key=lambda p: p[0]))
    faces = [front, back[at:] + back[:at], [(s, u, foot) for s, u in whole[::-1]]]
    for a, b in zip(high, [*high[1:], high[0]], strict=True):
        faces.append([(*a[:2], foot), (*b[:2], foot), b, a])
    return faces


def clerestory(plan):
    """The wall under the eave: glass between posts, blind where the photograph shows a wall."""
    n, p = plan["clerestory"], relief.Patch
    ring = [tuple(p) for p in plan["roof"]["ring"]]
    ring = blocks.drawn_in(ring, n["set"])
    skins, (z0, z1), half = {}, n["glass"], n["bar"] / 2
    for k in range(len(ring)):
        line, long = blocks.side(ring, k)
        xs, patches = steps(0.3, long - 0.3, n["step"]), []
        for a, b in zip(xs, xs[1:], strict=False):
            s = line.at((a + b) / 2)[0]
            if any(lo < s < hi for lo, hi in n["blind"].get(str(k), ())):
                continue
            patches.append(p(a + half, b - half, z0, z1, n["back"], "glass"))
        skins[k] = relief.skin(line, (0.0, long), n["z"], patches, face="brown")
    made = blocks.shell(ring, *n["z"], skins)
    out = made.pop("wall") + made.pop("dark")
    made["brown"] += out
    return list(made.items())


def brackets(plan):
    """Brown steel under the eave of the front, from the clerestory out to the edge."""
    n, faces = plan["brackets"], []
    u0, half = plan["roof"]["ring"][0][1], n["wide"] / 2
    for s in n["at"]:
        a, b = ([(v, u0 + u, z) for u, z in n["ring"]] for v in (s - half, s + half))
        faces += lowroof.tube([b, a])
    return faces


def square(at, half, z, turn=0.0):
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    (x, y), (a, b) = at, half
    corners = ((-a, -b), (a, -b), (a, b), (-a, b))
    return prism([(x + v * c - w * s, y + v * s + w * c) for v, w in corners], *z)


def fans(plan):
    """Round fans that blow upward: a drum on a square curb, an open hood over it and the motor's
    box at its west side."""
    n = plan["fans"]
    out = {"white": [], "dark": [], "round dark": [], "round rust": [], "rust": []}
    for s in n["s"]:
        at = (s, n["u"])
        for name, key in (("curb", "white"), ("plate", "dark")):
            half, *z = n[name]
            out[key] += square(at, (half, half), z)
        for name, key in (("drum", "dark"), ("hood", "rust")):
            skin, ends = blocks.turned(at, n[name], 24)
            out["round " + key] += skin
            out[key] += ends
        m = n["motor"]
        out["dark"] += blocks.box([s + v for v in m["s"]], [n["u"] + v for v in m["u"]], m["z"])
    return list(out.items())


def houses(plan):
    """A stair head of brown block and two pale housings, with a light edge round their roofs."""
    walls, edges, deck = {}, [], []
    for b in plan["blocks"]:
        faces = square(b["at"], b["half"], b["z"], b["turn"])
        ring = [p[:2] for p in faces[-2]]
        walls.setdefault(b["of"], []).extend(faces[:-2] + faces[-1:])
        deck.append(faces[-2])
        edges += blocks.loop(ring, [(o, b["z"][1] - 0.09 + z) for o, z in plan["coping"]])
    return [*walls.items(), ("roof", deck), ("white", edges)]


def ducts(plan):
    """Wrapped ducts on thin posts, and the branches that bend down from them into the roof."""
    n = plan["ducts"]
    silver, steel, pale = [], [], []
    for run in n["runs"]:
        way, top = [tuple(p) for p in run["way"]], run["top"]
        low = top - run.get("high", n["high"])
        half = run.get("wide", n["wide"]) / 2
        section = [(-half, low), (half, low), (half, top), (-half, top)]
        silver += blocks.strip(way, section)
        for p, q in zip(way, way[1:], strict=False):
            long = math.dist(p, q)
            line = blocks.side([p, q], 0)[0]
            for a in steps(0.5, long - 0.5, n["seams"]):  # the raised seams between its lengths
                z, e = (low - n["seam"], top + n["seam"]), half + n["seam"]
                steel += block(line, (a - 0.02, a + 0.02), (-e, e), z)
            stops = steps(0.6, long - 0.6, n["posts"]) if long > 4 else []
            for a in stops:
                for d in (-half - 0.04, half + 0.04):
                    z = (plan["deck"] - 0.05, top + 0.04)
                    steel += square(line.at(a, d), (n["post"] / 2,) * 2, z)
    for name, way in (("drops", -1), ("back_drops", 1), ("inner_drops", -1)):
        for s in n[name]["s"]:
            pale += drop(s, n[name]["u"], way, n["drops"], plan["deck"])
    return [("silver", silver), ("steel", steel), ("white", pale)]


def drop(s, u, way, n, deck):
    """A branch that leaves a duct sideways and turns down in a quarter circle."""
    r, top, half, thick = n["reach"], n["top"], n["wide"] / 2, 0.4
    turn = [math.pi / 2 * i / 8 for i in range(9)]
    outer = [(u + way * r * math.sin(t), top - r + r * math.cos(t)) for t in turn]
    inner = [
        (u + way * (r - thick) * math.sin(t), top - r + (r - thick) * math.cos(t)) for t in turn
    ]
    ring = [*outer, (outer[-1][0], deck - 0.05), (inner[-1][0], deck - 0.05), *inner[::-1]]
    a, b = ([(v, *p) for p in ring] for v in (s - half, s + half))
    return lowroof.tube([a, b] if way > 0 else [b, a])


def parts(plan):
    """[(label, [(material key, faces)], rods)]."""
    units = [f for u in plan["units"] for f in blocks.box(*u)]
    return [
        ("_raised_roof", raised(plan), []),
        ("_clerestory_UNVERIFIED", clerestory(plan), []),
        ("_eave_brackets", [("rust", brackets(plan))], []),
        ("_fans", fans(plan), []),
        ("_blocks", houses(plan), []),
        ("_ducts", [*ducts(plan), ("unit", units)], []),
    ]
