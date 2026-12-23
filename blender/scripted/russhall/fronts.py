"""The stucco walls of Russ Hall's two wings and centre with their string courses, raised panels,
windows and round arches.

Pure: `parts` gives [(label, [(material key, faces), ...], rods), ...]; faces are rings of (s, u, z)
in the building's frame that look out, rods are thin round bars (material key, radius, foot, head).
The numbers are in fronts.json.
"""

from facade import blocks, lowroof, relief
from facade.carved import Side
from facade.masonry import block
from facade.relief import Patch

from . import sashes, wallthings

IN = 0.9  # m: how far the centre's walls run into the wings


class Wall:
    """One wall of the hall while it is put together. Places are the frame's own: s on a wall that
    looks north or south, u on the others."""

    def __init__(self, p, face, heading, places):
        self.p, self.side = p, Side(face, heading)
        self.line, self.ends = self.side.line, self.side.a(places)
        self.patches, self.arches, self.extra = [], [], []
        self.hidden = ()  # places where something else stands before the wall
        self.spans = {"third": [], "second": []}

    def middle(self, c):
        return self.side.sign * c

    def windows(self, at, wide, rows, lights=None, z=None):
        """Sash windows round the places `at` in the named rows, or between two heights `z`."""
        w = self.p["sash"]
        for c in map(self.middle, at):
            span = c - wide / 2, c + wide / 2
            for row in [None] if z else rows:
                self.patches += sashes.sash(span, z or self.p["rows"][row], w, lights)
                if row in self.spans:
                    self.spans[row].append(span)

    def pairs(self, at, wide, rows):
        self.windows(at, wide, rows, sashes.pair(wide, self.p["sash"]))

    def arch(self, at, wide, more):
        """Round arches of the kind that `more["look"]` names."""
        o = {**self.p["arches"][more["look"]], **more, "wide": wide}
        for c in map(self.middle, at):
            make = sashes.brown_arch if o["look"] == "brown" else sashes.white_arch
            self.arches.append(make(c, o))
            if "sill" in o:
                self.sill(c, wide, o["sill"], o.get("ear", 0.05), o.get("sill_out"))

    def sill(self, c, wide, z, ear=0.05, out=None):
        """A white sill round the middle `c` of an opening."""
        e, out = wide / 2 + ear, out or self.p["sash"]["sill_out"]
        self.extra.append(("wall", block(self.line, (c - e, c + e), (-out, 0.06), z)))

    def vents(self, name):
        """The small dark vents in the north wall that `name` says."""
        for v in self.p["vents"]:
            if v["wall"] == name:
                c, half = self.middle(v["s"]), v["wide"] / 2
                plate = block(self.line, (c - half, c + half), (-0.015, 0.05), v["z"])
                self.extra.append(("panel", plate))

    def bands(self, corners):
        """The two string courses: round the building's corners, or up to a wall that hides them."""
        s, (a0, a1) = self.p["strings"], self.ends
        a0, a1 = (a0, a1) if corners else (a0 + IN + s["out"], a1 - IN - s["out"])
        return [Patch(a0, a1, *s[k], -s["out"], "wall") for k in ("third", "second")]

    def skin(self, foot, corners=True, top=None, part=None):
        """The wall's skin {material: faces} from `foot` to the eaves, whole or only the `part`
        between two of its `a`. No panel shows at the places `hidden`."""
        spans = [*self.spans["third"], *(self.side.a(c) for c in self.hidden)]
        a = part or self.ends
        turns = tuple(corners and abs(p - q) < 1e-6 for p, q in zip(a, self.ends, strict=True))
        flat = sashes.panels(self.ends, spans, self.p["panels"])
        arches = [(sashes.cut(outline), pieces, outline) for pieces, outline in self.arches]
        arches = [one for one in arches if a[0] < one[0].a[0] and one[0].a[1] < a[1]]
        made = relief.skin(
            self.line, a, (foot, top or self.p["soffit"]),
            [*self.bands(corners), *flat, *self.patches, *(one[0] for one in arches)], turns,
        )  # fmt: skip
        for hole, pieces, outline in arches:
            made = sashes.fill(self.line, made, hole, pieces, outline)
        return made


def _north_centre(p):
    n, (u, ends) = p["north"]["centre"], (p["centre"]["u"][1], p["centre"]["s"])
    wall = Wall(p, u, 180, (ends[0] - IN, ends[1] + IN))
    wall.windows(n["at"], n["wide"], n["rows"])
    z0 = p["rows"]["ground"][0]
    for s in n["at"]:
        c, e = wall.middle(s), n["wide"] / 2 + 0.03
        if s in n["brown_panel"]["at"]:
            z = n["brown_panel"]["foot"], z0 - 0.02
            wall.extra.append(("panel", block(wall.line, (c - e, c + e), (-0.02, 0.05), z)))
        elif s != n["louvre_box"]["at"]:
            wall.sill(c, n["wide"], n["sill"], 0.08)
    wall.vents("centre")
    wall.extra += _louvre_box(wall.line, n["louvre_box"])
    b, c = p["north"]["bay"], wall.middle(p["north"]["bay"]["at"])
    for row in ("third", "second"):
        wall.windows([b["at"]], 2 * b["half"], [], b["lights"], b[row])
        wall.spans[row].append((c - b["half"], c + b["half"]))
    d = b["portal"]
    wall.patches.append(Patch(c - d["half"], c + d["half"], *d["z"], d["deep"], "carving"))
    return wall


def _louvre_box(line, b):
    """The dark box under the westmost window: a sloping lid over slats that lean out."""
    a0, a1 = sorted(-s for s in b["s"])
    n, out, z0, z1 = b["slats"], b["out"], b["foot"], b["front"]
    made = lowroof.bracket(line, (a0 + a1) / 2, a1 - a0 - 0.06, [
        (-0.05, z0), (out - 0.05, z0), (out - 0.05, z1), (-0.05, b["back"] - 0.05),
    ])  # fmt: skip
    lid = [(-0.05, b["back"] - 0.03), (out, z1 - 0.01), (out, z1 + 0.02), (-0.05, b["back"])]
    made += lowroof.bracket(line, (a0 + a1) / 2, a1 - a0, lid)
    for k in range(n):
        z = z0 + (k + 0.6) * (z1 - z0) / (n + 0.4)
        ring = [(out - 0.08, z), (out, z - 0.04), (out, z - 0.02), (out - 0.08, z + 0.03)]
        made += lowroof.bracket(line, (a0 + a1) / 2, a1 - a0, ring)
    return [("panel", made)]


def _north_wing(p, name):
    w, wing = p["north"]["wings"], p[name + "_wing"]
    wall = Wall(p, wing["u"][1], 180, wing["s"])

    def mine(at):
        return [s for s in at if wing["s"][0] < s < wing["s"][1]]

    wall.pairs(mine(w["pairs"]["at"]), w["pairs"]["wide"], w["rows"])
    wall.windows(mine(w["singles"]["at"]), w["singles"]["wide"], w["rows"])
    wall.vents(name)
    arches = w["arches_" + name]
    wall.arch(arches["at"], arches["wide"], arches)
    for s in mine(p["floodlights"]["at"]):
        wall.extra += wallthings.floodlight(wall.line, wall.middle(s), p["floodlights"])
    if (d := p["cellar_door"])["wing"] == name:
        a, half = wall.middle(d["s"]), d["wide"] / 2
        wall.patches += _door((a - half, a + half), d["z"], d["deep"])
    return wall


def _court_side(p, name):
    """The wall of a wing toward the centre: in the north beside the terrace, in the south beside
    the lots; between them it lies inside the centre."""
    wing, r = p[name + "_wing"], p["returns"]
    face, heading = (wing["s"][1], 90) if name == "west" else (wing["s"][0], 270)
    wall = Wall(p, face, heading, wing["u"])
    wall.hidden = [(p["centre"]["u"][0] - 1.2, p["centre"]["u"][1])]
    wall.windows(r["windows"]["u"], r["windows"]["wide"], r["windows"]["rows"])
    arch = {"crown": r["arch"]["crown"], **r["arch"][name]}
    wall.arch([arch["u"]], arch["wide"], arch)
    if (v := r["arch"]["louvre"])["side"] == name:
        a, half = wall.middle(arch["u"]), arch["wide"] / 2 - 0.17
        wall.patches.append(Patch(a - half, a + half, *v["z"], 0.06, "panel"))
    c = p["court_side"]
    wall.pairs([c["pairs"]["u"]], c["pairs"]["wide"], c["pairs"]["rows"])
    one = c["single"]
    wall.windows([one["u"]], one["wide"], [], z=one["z"])
    return wall


def _end(p, name):
    """The wing's long outer wall."""
    wing, e = p[name + "_wing"], p[name]
    face, heading = (wing["s"][0], 270) if name == "west" else (wing["s"][1], 90)
    wall = Wall(p, face, heading, wing["u"])
    wall.pairs(e["pairs"]["u"], e["pairs"]["wide"], e["pairs"]["rows"])
    wall.arch(e["arches"]["u"], e["arches"]["wide"], e["arches"])
    if "ground" in e:
        wall.pairs(e["ground"]["u"], e["ground"]["wide"], ["ground"])
    if d := e.get("door"):
        a = wall.middle(d["u"])
        span, z = (a - d["wide"] / 2, a + d["wide"] / 2), (d["foot"], d["foot"] + d["tall"])
        wall.patches += _door(span, z)
    return wall


def _door(a, z, deep=0.06):
    """A plain brown door with a pane in its upper half, `deep` behind the wall's face."""
    bar = 0.08
    return [
        Patch(*a, *z, deep, "frame"),
        Patch(a[0] + bar, a[1] - bar, z[0], z[1] - bar, deep + 0.04, "panel"),
        Patch(a[0] + 0.22, a[1] - 0.22, z[0] + 1.0, z[1] - 0.25, deep + 0.06, "glass"),
    ]


def _south_wing(p, name):
    wing, w = p[name + "_wing"], p["south"]["wings"]
    wall = Wall(p, wing["u"][0], 0, wing["s"])
    at = [s for s in w["at"] if wing["s"][0] < s < wing["s"][1]]
    wall.windows(at, w["wide"], w["rows"])
    slit = p["south"]["slit"]
    if wing["s"][0] < slit["at"] < wing["s"][1]:
        a, half = slit["at"], slit["wide"] / 2
        wall.patches += sashes.sash((a - half, a + half), slit["z"], p["slim"], meeting=False)
    return wall


def _south_centre(p):
    c, ends = p["south"]["centre"], p["centre"]["s"]
    wall = Wall(p, p["centre"]["u"][0], 0, (ends[0] - IN, ends[1] + IN))
    wall.windows(c["upper"]["at"], c["upper"]["wide"], c["upper"]["rows"])
    wall.windows(c["ground"]["at"], c["ground"]["wide"], [], z=c["ground"]["z"])
    n = c["narrow"]
    for a in n["at"]:
        span = a - n["wide"] / 2, a + n["wide"] / 2
        wall.patches += sashes.sash(span, n["z"], p["slim"], meeting=False)
    return wall


def _ring(s, u):
    return [(s[0], u[0]), (s[1], u[0]), (s[1], u[1]), (s[0], u[1])]


def _closed(body):
    """A shell's faces with its lid, which lies under the roof, in a material of the hall."""
    return [("roofing" if key == "dark" else key, faces) for key, faces in body.items()]


def _body(p, ring, foot, walls):
    """A closed body over an outline. A side that lies on one of the `walls` takes the windows of
    that part of it; the others lie inside the wing and stay plain."""
    skins = {}
    for k, ends in enumerate(zip(ring, [*ring[1:], ring[0]], strict=True)):
        for wall in walls:
            (a, d), (b, e) = (wall.line.reach(q) for q in ends)
            if abs(d) < 1e-6 and abs(e) < 1e-6:
                skins[k] = wall.skin(foot, part=(a, b))
    return _closed(blocks.shell(ring, foot, p["soffit"], skins))


def _wing(p, name):
    """A wing as two closed bodies side by side: what the photographs show, and the `unseen` part
    at its south-east corner, which in the east reaches along the whole end."""
    wing, foot = p[name + "_wing"], p["depth"][name]
    (s0, s1), (u0, u1), (s, u) = wing["s"], wing["u"], p["unseen"][name]
    end, plinth = _end(p, name), wallthings.plinth(p["plinth"], wing, p["plinth"][name])
    walls = [_south_wing(p, name), _north_wing(p, name), _court_side(p, name), end]
    corner = [(s, u), (s1, u), (s1, u1)] if u < u1 else [(s, u1)]
    seen = _body(p, [(s0, u0), (s, u0), *corner, (s0, u1)], foot, walls)
    unseen = _body(p, _ring((s, s1), (u0, u)), foot, walls)
    (unseen if name == "east" else seen).append(("wall", plinth))
    for wall in walls:
        (unseen if name == "east" and wall is end else seen).extend(wall.extra)
    return seen, unseen


def _centre(p):
    (s0, s1), u, foot = p["centre"]["s"], p["centre"]["u"], p["depth"]["centre"]
    south, north = _south_centre(p), _north_centre(p)
    top = p["soffit"] - 0.02  # clear of the lids of the wings
    south.hidden, north.hidden = p["south"]["hidden"], [(s0 - IN, s0), (s1, s1 + IN)]
    skins = {0: south.skin(foot, False, top), 2: north.skin(foot, False, top)}
    body = blocks.shell(_ring((s0 - IN, s1 + IN), u), foot, top, skins)
    return [*_closed(body), *south.extra, *north.extra]


def parts(p):
    """The centre and the two wings, closed bodies with the sills on them; what no photograph shows
    of a wing is a part of its own."""
    west, west_corner = _wing(p, "west")
    east, east_end = _wing(p, "east")
    return [
        ("_centre", _centre(p), []),
        ("_west_wing", west, []),
        ("_west_wing_corner_UNVERIFIED", west_corner, []),
        ("_east_wing", east, []),
        ("_east_end_UNVERIFIED", east_end, []),
    ]
