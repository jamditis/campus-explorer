"""A residence hall of Machuga Heights: a long flat-roofed wing with the same storeys, windows and
mouldings as its three sisters. A plan file per hall says how long and how high it stands, which
window each column has in each row, and where a stair block juts out of its ends. Pure.

The hall's frame: s runs north along it, u west into it, so the long walls look east and west.
"""

import math
from itertools import pairwise

from facade import blocks, masonry, sashes, serifs
from facade.courses import convex, course
from facade.outline import Outline
from facade.relief import Patch

from . import annex


def parts(plan):
    work = Wing(plan)
    for side in ("east", "west"):
        work.front(side)
    for end in plan["ends"]:
        work.end(end)
    work.doors()
    work.joints()
    out = [
        (
            "_walls",
            [*work.body.faces("wall", "roof", plan["parapet"]["wide"], plan["roof"]).items()],
        ),
        ("_mouldings", [*work.trim.items()]),
        ("_eaves", work.eaves()),
    ]
    if "sign" in plan:
        out.append(("_name", [("letter", sign(work.body, plan["sign"]))]))
    if "boxes" in plan:
        out.append(("_wall_boxes", [("lamp", work.boxes())]))
    if work.unseen:
        out.append(("_hidden_windows_UNVERIFIED", [*work.unseen.items()]))
    return [(label, pieces, []) for label, pieces in out]


def sign(body, n):
    """The raised letters of a name between two places on a wall."""
    a = sorted(body.a(n["side"], *n["at"]))
    return serifs.word(body.line(n["side"]), n["text"], a, n["z"], n["off"])


def outline(plan):
    """The ring of the walls, anticlockwise from the south end of the east front, and the place of
    each side in it."""
    (s0, s1), (u0, u1) = plan["s"], plan["u"]
    ring, names = [(s0, u0), (s1, u0)], ["east"]
    for end, s, first, last in (("north", s1, 0, 1), ("south", s0, 1, 0)):
        if end == "south":
            ring += [(s1, u1), (s0, u1)]
            names += ["west"]
        b = plan["blocks"].get(end)
        if b:
            p, q = b["u"][first], b["u"][last]
            ring += [(s, p), (b["s"], p), (b["s"], q), (s, q)]
            sides = ("east", "west") if end == "north" else ("west", "east")
            names += [f"{end}_{sides[0]}", f"{end}_block_{sides[0]}", f"{end}_block"]
            names += [f"{end}_block_{sides[1]}", f"{end}_{sides[1]}"]
        else:
            names.append(end)
    return ring, {name: k for k, name in enumerate(names)}


class Wing:
    def __init__(self, plan):
        self.p, self.g = plan, plan["window"]
        self.ring, names = outline(plan)
        self.body = Outline(self.ring, (plan["foot"], plan["top"]), names)
        self.trim, self.unseen = {"wall": []}, {}
        self.base()
        self.belts()

    # what runs along the walls

    def base(self):
        """The tan ground storey, on the hall's own walls only: `tan` gives its top on each."""
        n = len(self.ring)
        for side, k in self.body.names.items():
            top = self.p.get("tan", {}).get(side)
            if top is None:
                continue
            long = math.dist(self.ring[k], self.ring[(k + 1) % n])
            left, right = (  # clear of a corner where the next wall has another colour
                0.0 if convex(self.ring, i % n) and self.top_at(j) == top else 0.02
                for i, j in ((k, k - 1), (k + 1, k + 1))
            )
            patch = Patch(left, long - right, self.p["foot"], top, 0.0, "tan")
            self.body.patches.setdefault(side, []).append(patch)

    def top_at(self, k):
        """How high the tan goes on the side at a place in the ring."""
        names = {place: name for name, place in self.body.names.items()}
        return self.p["tan"].get(names[k % len(self.ring)])

    def belts(self):
        """The belts of the hall and the strings of its stair blocks."""
        for belt in self.p["belts"]:
            what = self.trim.setdefault(belt.get("what", "wall"), [])
            for side, places in belt.get("spans", {}).items():
                line = self.body.line(side)
                points = [line.at(a) for a in sorted(self.body.a(side, *places))]
                what += blocks.strip(points, belt["profile"])
            for names in belt.get("on", ()):
                what += course(self.ring, [self.body.names[n] for n in names], belt["profile"])
        for end, b in self.p["blocks"].items():
            if not b:
                continue
            order = ("east", "west") if end == "north" else ("west", "east")
            sides = [f"{end}_block_{order[0]}", f"{end}_block", f"{end}_block_{order[1]}"]
            for z in b["strings"]:
                places = [self.body.names[n] for n in sides]
                at = self.windows_at(z)
                self.trim["wall"] += course(self.ring, places, self.p["string"], z, at)

    def windows_at(self, z):
        """The spans of the end windows at a height, by side: a string stops at their frames."""
        found = {}
        for end in self.p["ends"]:
            for low, kind in end["rows"]:
                if low < z < low + end.get("tall", self.g["tall"]):
                    (left, right), _ = self.g["kinds"][kind][0]
                    a = sum(self.body.a(end["side"], end["at"], end["at"])) / 2
                    wide = self.g["surround"][0] - 0.01
                    places = found.setdefault(self.body.names[end["side"]], [])
                    places.append((a + left - wide, a + right + wide))
        return found

    def joints(self):
        """Fine joints in the stucco under everything else: level ones from corner to corner, and an
        upright one midway between two columns of windows. They stand out by a hair instead of
        lying in: as grooves they would cut every wall into many times the triangles."""
        j, faces = self.p["joint"], []
        half, out, top = j["wide"] / 2, j["proud"], self.p["eave"]["joint"]["z"]
        level = [self.body.names[n] for n in self.p["belts"][0]["on"][0]]
        profile = [(-0.03, 0.0), (out, 0.0), (out, j["wide"]), (-0.03, j["wide"])]
        for z in j["z"]:
            faces += course(self.ring, level, profile, z)
        for side, k in self.body.names.items():  # what the lowest one covers has its colour: the
            if side in self.p.get("tan", {}):  # stucco at a corner then runs up in one piece
                long = math.dist(self.ring[k], self.ring[(k + 1) % len(self.ring)])
                z = min(j["z"])
                under = Patch(0.03, long - 0.03, z, z + j["wide"], 0.0, "joint")
                self.body.patches[side].insert(1, under)
        for side in self.p["fronts"]:
            low = self.p.get("tan", {}).get(side, self.p["foot"])
            for a in self.between(side):
                at = (a - half, a + half), (-out, 0.03), (low, top)
                faces += masonry.block(self.body.line(side), *at)
        self.trim["joint"] = faces

    def between(self, side):
        """The middles between the columns of windows of a long wall."""
        columns = self.p["fronts"].get(side, {}).get("columns", ())
        return [sum(self.body.a(side, *p)) / 2 for p in pairwise(columns)]

    def boxes(self):
        """The dark floodlights on the walls, each a hood that leans out over its lamp."""
        n, out = self.p["box"], []
        for side, at, z in self.p["boxes"]:
            a, line = sum(self.body.a(side, at, at)) / 2, self.body.line(side)
            points = [line.at(a - n["half"]), line.at(a + n["half"])]
            out += blocks.strip(points, [(o, z + h) for o, h in n["profile"]])
        return out

    def doors(self):
        for d in self.p.get("doors", ()):
            a = sorted(self.body.a(d["side"], *d["at"]))
            self.body.patches.setdefault(d["side"], []).extend(annex.door({**d, "a": a}))

    # windows

    def window(self, side, middle, z, kind, face=0.0, **look):
        """The window of a kind about a place on a side; `look` goes to sashes.patches."""
        hidden = look.pop("hidden", False)
        a = sum(self.body.a(side, middle, middle)) / 2
        openings = sashes.lights(kind, a, self.g["kinds"])
        if hidden:
            for key, faces in sashes.proud(self.body.line(side), openings, z, self.g).items():
                self.unseen.setdefault(key, []).extend(faces)
            return
        self.body.patches.setdefault(side, []).extend(
            sashes.patches(openings, z, self.g, face, **look)
        )

    def front(self, side):
        """A long wall: every row of windows on the columns, and the two raised strips."""
        f = self.p["fronts"][side]
        for k in f["strips"]:
            self.strip(side, f["columns"][k], f["strip"])
        for row in f["rows"]:
            look, sill = {"near": row.get("near", False)}, row.get("sill", True)
            look["what"] = "tan" if row.get("base") else "wall"
            for k, kind in enumerate(row["kinds"]):
                on = k in f["strips"] and not row.get("base")
                look["sill"] = k in sill if isinstance(sill, list) else sill
                face = f["strip"]["sunk"] - f["strip"]["out"] if on else 0.0
                look["hidden"] = row.get("hidden", False) and not on
                self.window(side, f["columns"][k], row["z"], kind, face, trim=not on, **look)

    def strip(self, side, middle, n):
        """A strip of wall that stands out over all storeys above the belt, with a sunk panel round
        each window and a moulded sill under it."""
        half, inner = n["half"], n["panel"]
        a = sum(self.body.a(side, middle, middle)) / 2
        found = self.body.patches.setdefault(side, [])
        found.append(Patch(a - half, a + half, *n["z"], -n["out"], "wall"))
        line = self.body.line(side)
        for low, high in pairwise([*n["sills"], n["z"][1]]):
            d = n["sunk"] - n["out"]
            found.append(Patch(a - inner, a + inner, low + 0.05, high - n["head"], d, "wall"))
        for z in n["sills"]:
            w = half + n["longer"]
            points = [line.at(a - w), line.at(a + w)]
            self.trim["wall"] += blocks.strip(points, [(o, z + h) for o, h in n["sill"]])

    def end(self, end):
        """Windows in one column on an end wall or on a stair block."""
        for low, kind in end["rows"]:
            z = (low, low + end.get("tall", self.g["tall"]))
            self.window(end["side"], end["at"], z, kind, hidden=end.get("hidden", False))

    # the top

    def eaves(self):
        """The flat eave with the joints of its soffit, and the coping of the parapet."""
        e, c, out = self.p["eave"], self.p["parapet"], []
        out.append(("soffit", blocks.loop(self.ring, e["profile"])))
        out.append(("coping", blocks.loop(self.ring, c["profile"])))
        lines, n = [], len(self.ring)
        z, (o0, o1) = e["joint"]["z"], e["joint"]["out"]
        for side, k in self.body.names.items():
            line, long = blocks.side(self.ring, k)
            if long < 2.0:
                continue
            count = max(1, round(long / e["joint"]["step"]))
            places = self.between(side) or [i * long / count for i in range(1, count)]
            places += [0.0] if convex(self.ring, k) else []
            places += [long] if convex(self.ring, (k + 1) % n) else []
            for a in places:
                w = e["joint"]["wide"] / 2
                ring = [
                    line.at(a - w, -o1),
                    line.at(a + w, -o1),
                    line.at(a + w, -o0),
                    line.at(a - w, -o0),
                ]
                lines += [*blocks.shell(ring, z, z + 0.03)["wall"]]
                lines.append([(*p, z + 0.03) for p in ring])
        out.append(("joint", lines))
        return out
