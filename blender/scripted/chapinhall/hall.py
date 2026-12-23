"""The old hall's stucco walls with their windows, blind arches, strings and sills, the north bay
under its roof and the north-east door.

Pure: `parts` gives [(label, [(material key, faces), ...], rods), ...]; faces are rings of (s, u, z)
in the building's frame that look out, rods are thin round bars (material key, radius, foot, head).
The numbers are in hall.json.
"""

from facade import blocks, inlay, relief
from facade.carved import Side
from facade.masonry import block
from facade.patchwork import Piece, arched, around, box
from facade.relief import Patch

from . import sashes

LAP = 0.016  # m: so much a sill covers of the opening it lies in


class Wall:
    """One wall while it is put together. Places are the frame's own: s on a wall that looks east
    or west, u on the others."""

    def __init__(self, p, face, heading, places):
        self.p, self.side = p, Side(face, heading)
        self.line, self.ends = self.side.line, self.side.a(places)
        self.patches, self.inlays, self.extra = [], [], []

    def window(self, places, z, sill=True):
        a = self.side.a(places)
        self.patches += sashes.patches(a, z, self.p["sash"])
        if sill:
            self.sill(a, z[0])

    def cellar(self, places, z):
        a, c = self.side.a(places), self.p["cellar_window"]
        self.patches += sashes.cellar(a, z, c)
        wide, depth = (a[0] - 0.05, a[1] + 0.05), (-0.035, c["back"] + 0.02)
        self.extra += block(self.line, wide, depth, (z[0] - c["sill"], z[0] + LAP))

    def arched(self, places, z):
        """A window in a shallow niche under a round arch."""
        a, n = self.side.a(places), self.p["blind_arch"]
        whole = arched(a[0] - n["wider"], a[1] + n["wider"], z[0], n["top"], sashes.ROUND)
        window, outline = sashes.pieces(a, z, self.p["sash"], n["deep"])
        self.inlays.append(([Piece(_niche(whole, outline), n["deep"], "wall"), *window], whole))
        self.sill(a, z[0], n["deep"])

    def sill(self, a, z, back=0.0):
        """A plain white sill that runs in under the window's casing."""
        s, e = self.p["sill"], self.p["sill"]["wider"]
        depth = (-s["out"], back + self.p["sash"]["depths"]["casing"] + 0.02)
        self.extra += block(self.line, (a[0] - e, a[1] + e), depth, (z - s["high"], z + LAP))

    def skin(self):
        """The wall's skin {material: faces}."""
        z = self.p["walls"]["foot"], self.p["walls"]["top"]
        holes = [inlay.hole(ring, 0.05) for _, ring in self.inlays]
        made = relief.skin(self.line, self.ends, z, [*self.patches, *holes], (True, True))
        for cut, (pieces, outline) in zip(holes, self.inlays, strict=True):
            made = inlay.fill(self.line, made, cut, pieces, outline)
        return made


def _niche(whole, window):
    """What a round-headed niche shows round a window that stands on its foot."""
    left, right, *arch = whole
    (a0, z0), (a1, _), (_, z1), _ = window
    return [left, (a0, z0), (a0, z1), (a1, z1), (a1, z0), right, *arch]


def _east(p):
    wall, rows = Wall(p, p["walls"]["u"][0], 0, p["walls"]["s"]), p["rows"]["east"]
    for places in (*p["axes"]["east"]["south_half"], *p["axes"]["east"]["north_half"]):
        wall.cellar(places, rows["cellar"])
        wall.arched(places, rows["first"])
        wall.window(places, rows["second"], sill=False)  # it stands on the string
        wall.window(places, rows["third"])
    return wall


def _west(p):
    wall, rows, first = (
        Wall(p, p["walls"]["u"][1], 180, p["walls"]["s"]),
        p["rows"]["west"],
        p["west_first_row"],
    )
    for places in p["axes"]["west"]:
        wall.window(places, rows["second"], sill=False)
        wall.window(places, rows["third"])
        if places[1] > first["north_most"]:
            continue
        if places[0] < first["door"] < places[1]:
            _terrace_door(wall, first["door"])
        else:
            wall.arched([v + first["shift"] for v in places], rows["first"])
    return wall


def _terrace_door(wall, at):
    """The door to the roof terrace under a round arch with a raised band."""
    d, c = wall.p["terrace_door"], wall.side.sign * at
    n, half, (z0, z1) = d["arch"], d["wide"] / 2, d["z"]
    inner = n["half"] - n["band"]
    whole = arched(c - n["half"], c + n["half"], z0, n["crown"], sashes.ROUND)
    field = arched(c - inner, c + inner, z0, n["crown"] - n["band"], sashes.ROUND)
    door, pane = (
        box(c - half, c + half, z0, z1),
        box(c - half + 0.12, c + half - 0.12, z0 + 0.3, z1 - 0.12),
    )
    pieces = [Piece(r, -n["out"], "wall") for r in sashes.band(whole, field, foot=False)]
    pieces.append(Piece(_niche(field, door), n["deep"], "wall"))
    pieces += [Piece(r, n["deep"] + d["back"], "frame") for r in around(door, [pane])]
    pieces.append(Piece(pane, n["deep"] + d["back"] + 0.04, "glass"))
    wall.inlays.append((pieces, whole))


def _north(p):
    wall, rows = Wall(p, p["walls"]["s"][1], 90, p["walls"]["u"]), p["rows"]["north"]
    for places in p["axes"]["north"]:
        wall.window(places, rows["second"], sill=False)
        wall.window(places, rows["third"])
    for places in p["axes"]["north_first_row"]:
        wall.arched(places, rows["first"])
    return wall


def ring(s, u):
    """The outline of a block, anticlockwise from its south-east corner."""
    return [(s[0], u[0]), (s[1], u[0]), (s[1], u[1]), (s[0], u[1])]


def dentils(line, ends, d):
    """The small teeth of a string along a wall between two values of `a`."""
    n = round((ends[1] - ends[0]) / d["pitch"])
    step, half = (ends[1] - ends[0]) / n, d["wide"] / 2
    depth = -d["out"][1], -d["out"][0]
    middles = (ends[0] + (k + 0.5) * step for k in range(n))
    return [f for a in middles for f in block(line, (a - half, a + half), depth, d["z"])]


def _strings(p):
    """The string course under the second row and the water table over the cellar, all round. The
    teeth stand on the court side and on the north, where a photograph shows them."""
    outline, string = ring(p["walls"]["s"], p["walls"]["u"]), p["string"]
    made = blocks.loop(outline, string["profile"]) + blocks.loop(
        outline, p["water_table"]["profile"]
    )
    (s0, s1), (u0, _), d = p["walls"]["s"], p["walls"]["u"], string["dentils"]
    g0, g1 = p["behind_gable"]
    east, north = Side(u0, 0).line, Side(s1, 90).line
    for line, ends in ((east, (s0, g0)), (east, (g1, s1)), (north, (u0, p["bay"]["u"][0]))):
        made += dentils(line, ends, d)
    return made


def _things(p):
    """The flood light between the windows of the court side, a pale box on a dark arm, and the lamp
    on the north wall."""
    line, f = Side(p["walls"]["u"][0], 0).line, p["flood_light"]
    s, z = f["s"], f["z"]
    box = block(line, (s - 0.11, s + 0.11), (-0.16, -0.03), (z, z + 0.14))
    arm = block(line, (s - 0.04, s + 0.04), (-0.11, 0.02), (z - 0.05, z + 0.02))
    f, line = p["north_lamp"], Side(p["walls"]["s"][1], 90).line
    lamp = block(line, (f["u"] - 0.08, f["u"] + 0.08), (-0.12, 0.02), (f["z"], f["z"] + 0.1))
    return [("iron_worn", box), ("gutter", arm + lamp)]


def _bay(p):
    """The square bay of the north end and what joins it to the hall under the eave."""
    b, u = p["bay"], p["bay"]["u"]
    outline, door, window = ring(b["s"], u), b["door"], b["south_window"]
    a, z = [s - b["s"][0] for s in door["s"]], (door["sill"], door["head"])
    leaf = (a[0] + 0.07, a[1] - 0.07, z[0], z[1] - 0.07)
    pane = (a[0] + 0.22, a[1] - 0.22, z[0] + 1.0, z[1] - 0.25)
    patches = [
        Patch(*a, *z, 0.1, "frame"), Patch(*leaf, 0.13, "door"), Patch(*pane, 0.15, "glass"),
    ]  # fmt: skip
    (east, long), (south, wide) = blocks.side(outline, 0), blocks.side(outline, 3)
    zs = b["foot"], b["top"]
    v, h = [u[1] - x for x in window["u"][::-1]], window["z"]
    light = [Patch(*v, *h, 0.1, "frame")]
    light.append(Patch(v[0] + 0.07, v[1] - 0.07, h[0] + 0.07, h[1] - 0.07, 0.14, "glass"))
    skins = {
        0: relief.skin(east, (0.0, long), zs, patches, (True, True)),
        3: relief.skin(south, (0.0, wide), zs, light, (True, True)),
    }
    made = blocks.shell(outline, *zs, skins)
    lintel = (a[0] - 0.12, a[1] + 0.12), (-0.04, 0.08), (z[1] - LAP, z[1] + 0.14)
    sill = (v[0] - 0.08, v[1] + 0.08), (-0.05, 0.12), (h[0] - 0.12, h[0] + LAP)
    link = ring((p["walls"]["s"][1] - 0.3, b["s"][0]), u)
    under = blocks.shell(link, b["foot"], b["top_under_the_eave"])
    trim = [("wall", block(east, *lintel)), ("wall", block(south, *sill))]
    return [*_closed(made), *_closed(under), *trim]


def _closed(body):
    """A shell's faces, with its lid, which lies under a roof, in the flat roofs' material."""
    return [("roofing" if key == "dark" else key, faces) for key, faces in body.items() if faces]


def parts(p):
    walls = [_east(p), _north(p), _west(p)]
    outline = ring(p["walls"]["s"], p["walls"]["u"])
    skins = {k: wall.skin() for k, wall in enumerate(walls)}
    body = blocks.shell(outline, p["walls"]["foot"], p["walls"]["top"], skins)
    sills = [f for wall in walls for f in wall.extra]
    return [
        ("_walls", _closed(body), []),
        ("_sills", [("wall", sills)], []),
        ("_strings", [("wall", _strings(p))], []),
        ("_wall_lamps", _things(p), []),
        ("_north_bay_UNVERIFIED", _bay(p), []),
    ]
