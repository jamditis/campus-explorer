"""Red Hawk Deck's four fronts: the walls with their openings and what stands in these.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out. Along a front its places are the frame's own: s on the south and the north, u on the
others; `d` counts from the face of its paired bays into the wall. The wide bays stand back by a
step, and a deep pier stands at each end of a group of paired bays.
"""

from facade import carved, grilles, masonry
from facade.lines import steps

from .windows import window


class Front(carved.Side):
    def __init__(self, plan, name):
        self.plan, self.name, self.f = plan, name, plan["fronts"][name]
        super().__init__(self.f["face"], self.f["heading"])
        self.thick = self.f.get("thick", plan["walls"]["thick"])

    def wide(self, places, z):
        """The wide bay that holds these places at the height z, if there is one."""
        middle = sum(places[:2]) / 2
        for w in self.f.get("wides", ()):
            if w["at"][0] < middle < w["at"][1] and z > w.get("from", 0):
                return w
        return None

    def depth(self, places, z):
        """The face and the back of the wall there."""
        w = self.plan["walls"]
        return (w["step"], w["deep"]) if self.wide(places, z) else (0.0, self.thick)

    def openings(self):
        """[(fill, (c0, c1), post or None, (z0, z1)), ...]"""
        rows, out = self.plan["rows"], []
        for group in self.f["openings"]:
            starts = group.get("from", [0.0])
            places = [[start + c for c in at] for start in starts for at in group["at"]]
            for row in group["rows"]:
                head = group.get("head", rows["heads"][row])
                foot = group.get("sill", rows["heads"][row] - rows["high"])
                sills = group.get("sills", [foot] * len(places))  # they climb with the street
                out += [
                    (group["fill"], (c[0], c[1]), c[2] if len(c) > 2 else None, (low, head))
                    for c, low in zip(places, sills, strict=True)
                ]
        return out


def solids(front):
    """The boxes of a front's wall, its openings cut out of them."""
    f, w = front.f, front.plan["walls"]
    z, key = (w["foot"], f["top"]), front.name
    lo, hi = f["span"]
    out = [front.box((lo, hi), (0.0, front.thick), z, key)]
    edges = [lo, *(c for b in f.get("wides", ()) for c in b["at"]), hi]
    for b in f.get("wides", ()):
        foot = b.get("from", z[0])
        out.append(front.box(b["at"], (-0.1, w["deep"]), (foot, z[1] + 0.1), None))
        out.append(front.box(b["at"], (w["step"], w["deep"]), (foot, z[1]), key))
    wide = f.get("pier", w["pier"])
    for a, b in zip(edges[::2], edges[1::2], strict=True):  # the groups of paired bays
        if b - a > 2 * wide and f.get("wides"):
            for ends in ((a, a + wide), (b - wide, b)):
                out.append(front.box(ends, (0.0, w["deep"]), z, key))
                out.append(front.box(ends, (0.0, w["column"]), (z[0], w["roof"] - 0.5), key))
    if "low_top" in f:
        low = f["low_top"]
        out.append(front.box((lo - 1, low["to"]), (-0.1, 1.0), (low["top"], z[1] + 0.1), None))
    for _, at, _, high in front.openings():
        out.append(front.box(at, (-0.1, front.depth(at, high[1])[1]), high, None))
    for closed in f.get("windows", ()):
        out += window(front, closed, front.plan["closed"])
    return out


def cuts(front):
    """The thin joints in a front's face, its blind fields and the slots under the metal cap."""
    p, f, j = front.plan, front.f, front.plan["joints"]
    half, out = j["wide"] / 2, []
    lo, hi = f["span"]
    edges = [lo, *(c for b in f.get("wides", ()) for c in b["at"]), hi]
    for z in f.get("joints", j["at"]):
        for a, b in zip(edges[::2], edges[1::2], strict=True):
            out.append(front.box((a, b), (-0.1, j["deep"]), (z - half, z + half), None))
    seams = f.get("seams", {"at": []})
    for c in seams["at"]:
        out.append(front.box((c - half, c + half), (-0.1, j["deep"]), seams["z"], None))
    for at, z in f.get("blind", ()):
        out.append(front.box(at, (-0.1, f["blind_deep"]), z, None))
    foot = p["slots"]
    for at in f.get("slots", ()):
        out.append(front.box(at, (-0.1, front.depth(at, foot)[1]), (foot, f["top"] + 0.1), None))
    return out


def walls(plan):
    """The walls round the whole deck as one body, its faces told apart by where they look: into
    the deck they are bare concrete, which its lamps light at night."""
    w, fronts = plan["walls"], [Front(plan, name) for name in plan["fronts"]]
    z = (w["foot"], w["roof"])
    boxes = [((1.4, 82.9), (2.0, 56.3), z, "inside"), ((-4.6, 1.5), (13.9, 56.3), z, "inside")]
    for make in (solids, cuts):
        for front in fronts:
            boxes += make(front)
    made = carved.shell(boxes, {"inside": "inner"})
    plain = [f for name in plan["fronts"] for f in made.pop(name, [])]
    return [("wall", plain), *made.items()]


def guards(plan):
    """What stands in the openings: {front name: (frames, bars, posts, nets)}. A guard covers the
    foot of its opening; a grille fills it, with a wire net on its outer side."""
    g, out = plan["guards"], {}
    for name in plan["fronts"]:
        front, frames, slanted, posts, nets = Front(plan, name), [], [], [], []
        for fill, at, post, z in front.openings():
            if fill not in ("pair", "wide", "small", "grille", "low grille"):
                continue
            kind = g[fill if fill in g else "guard"]
            broad = front.wide(at, z[1]) is not None
            d = front.depth(at, z[1])[0] + kind["behind"][broad]
            a, gap = front.a(at), g["clear"][broad]
            ends = [(a[0] + gap, a[1] - gap)]
            if post is not None:
                m, half = front.sign * post, g["post"] / 2
                posts += masonry.block(front.line, (m - half, m + half), (d - half, d + half), z)
                ends = [(a[0] + gap, m - half - 0.06), (m + half + 0.06, a[1] - gap)]
            levels = [z[1] - plan["rows"]["high"] + r for r in kind["rails"]]
            levels = [h for h in levels if h > z[0] + 0.3] or levels[-1:]
            if len(levels) < len(kind["rails"]):  # the ground cuts it off: a rail at the sill
                levels.insert(0, z[0] + 0.05)
            for lo, hi in ends:
                if "net" in kind:
                    where = front.line, lo, hi, d - g["sizes"]["plate"][1] / 2 - 0.01
                    nets += grilles.net(*where, (z[0] + 0.01, z[1] - 0.01))
                long = hi - lo > 2.5
                count = max(1, round((hi - lo) / g["panel"])) if long else 1
                fields = 2 if long and len(kind["rails"]) > 2 or not long and hi - lo > 0.8 else 1
                stops = steps(lo, hi, (hi - lo) / (count * fields))
                thin = set(range(1, len(stops) - 1)) if fields == 2 else set()
                thin -= set(range(0, len(stops), fields)) if long else set()
                first = -1 if long and fields == 1 else 1
                top = [first * (-1) ** (k + (len(levels) > 2)) for k in range(count * fields)]
                leans = [[-v for v in top], top] if len(levels) > 2 else [top]
                size = {**g["sizes"], "pitch": kind["pitch"], "slope": kind["slope"]}
                made = grilles.field(front.line, stops, levels, d, leans, size, thin, light=True)
                frames += made[0]
                slanted += made[1]
        out[name] = frames, slanted, posts, nets
    return out


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    made = [("_walls", walls(plan), [])]
    for name, (frames, slanted, posts, nets) in guards(plan).items():
        if frames:
            pieces = [("steel", frames), ("steel", slanted), ("post", posts), ("net", nets)]
            made.append((f"_guards_{name}", pieces, []))
    cover = carved.shell([(s, u, z, "shade") for s, u, z in plan["to_the_theatre"]])
    return [*made, ("_joint_to_the_theatre_UNVERIFIED", list(cover.items()), [])]
