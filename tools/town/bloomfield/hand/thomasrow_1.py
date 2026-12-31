"""Five gabled houses in a row. The outlines join three of them in one building of
the plan and two in another; here each is a house of its own, with its own colours.

Walls, trims, front windows and doors, porches, stoops and chimneys were seen in the street (views
of 2020 and October 2026), the roofs' colours from above
(Google Earth, by eye, December 2026). Places and heights are
from the 2023 scan and the 2020 aerial. UNVERIFIED: the windows at the sides and behind, how far the
creeper climbs, and all sizes of what the scan does not show."""

import math
import random

import houses
import looks
import sides
from facade import Wall
from shapely.affinity import affine_transform
from shapely.geometry import Point, box
from shapely.ops import unary_union

IDS = {"s-428_-504", "s-426_-484"}
LOW = 38.69
UNSURE = ["windows.left", "windows.right", "windows.back"]
SOUTH = dict(at=[-442.94, -495.2], turn=[-0.01786, -0.99984])  # x runs south, y east
NORTH = dict(at=[-440.61, -491.56], turn=[0.99999, 0.00398])  # x runs east, y north


def rows(low, up, attic, **more):
    """The windows of a house: its front, few at the sides, plain ones behind."""
    side = {"1": [[0.2, "sash"], [0.5, "sash"], [0.8, "sash"]],
            "2": [[0.2, "sash"], [0.55, "sash"], [0.8, "sash"]]}  # fmt: skip
    return {"front": {"1": low, "2": up, "attic": attic}, "left": side, "right": side,
            "back": {"1": 1, "2": 2, "attic": []}, **more}  # fmt: skip


THREE = [[0.2, "sash"], [0.5, "sash"], [0.8, "sash"]]
TWO = [[0.28, "sash"], [0.72, "sash"]]
STEPS = {"steps": ["brick", "#8f4a3c"]}

HOUSES = [
    dict(
        SOUTH,
        id="s-428_-504 north",
        parts=[
            [0.2, 6.9, 9.4, 18.4, "ridge_y", 6.9, 0.79],
            [0.2, 5.4, 6, 9.4, "flat", 6.4, 0],
            [0.2, 5, 2, 6, "ridge_y", 3.3, 0.33],
            [0.2, 6.9, 15.2, 20.6, "hip", 3.45, 0.24],
        ],
        chimneys=[],
        says=dict(
            wall=["siding", "#e2e5e4"],
            walls={"right": ["brick", "#8c5748"]},
            roof="#7a868f",
            door="#f0efe9",
            trim="#f1efe8",
            wings=True,
            windows=rows([[0.22, "door", {"light": 0.4}], [0.68, "pair"]], THREE, [[0.5, "sash"]]),
            porches=[
                dict(
                    kind="stoop",
                    at=0.22,
                    wide=1.8,
                    deep=1.2,
                    hood=True,
                    roof="gable",
                    rise=0.6,
                    brackets=True,
                    colors={"roof": "#7a6250", "steps": ["boards", "#e9e7e0"]},
                )
            ],
        ),
    ),
    dict(
        SOUTH,
        id="s-428_-504 middle",
        parts=[
            [7.4, 14.6, 9.2, 19.6, "ridge_y", 6.6, 0.76],
            [7.6, 13.5, 6, 9.2, "flat", 3.9, 0],
        ],
        chimneys=[[11.2, 13.2, 10.4]],
        says=dict(
            wall=["siding", "#e8dca6"],
            roof="#6f6057",
            door="#2c3a55",
            trim="#efeee8",
            frame="#46566a",
            rail="#26272a",
            base=["brick", "#8f4a3c"],
            base_high=0.9,
            windows=rows([[0.76, "door", {"light": 0.4}]], TWO, [[0.5, "sash"]]),
            bays=[
                dict(
                    side="front",
                    at=0.32,
                    wide=2.9,
                    deep=0.8,
                    floors=[1],
                    roof="hip",
                    wall=["siding", "#53677d"],
                    colors={"trim": "#53677d"},
                )
            ],
            dormers=[dict(side="left", at=0.24, wide=1.9, windows=1, back=0.8)],
            porches=[
                dict(
                    kind="stoop",
                    at=0.76,
                    wide=1.9,
                    deep=1.1,
                    hood=True,
                    roof="gable",
                    rise=0.6,
                    flight=1.3,
                    colors=STEPS | {"roof": "#6b3a30"},
                )
            ],
        ),
    ),
    dict(
        SOUTH,
        id="s-428_-504 south",
        parts=[
            [15.4, 22.8, 9, 17.6, "ridge_y", 7.0, 0.75],
            [15.5, 20.5, 6, 9, "flat", 6.5, 0],
            [16, 20, 4, 6, "flat", 3.9, 0],
        ],
        chimneys=[[21.0, 14.6, 9.6], [19.1, 9.6, 10.2]],
        says=dict(
            wall=["siding", "#eceae3"],
            roof="#96704f",
            split=[{"to": 0.5}, {"roof": "#44464a"}],
            chimney=["brick", "#b39a78"],
            door="#2c3a55",
            trim="#f1efe8",
            rail="#26272a",
            base=["limestone", "#c9c1b0"],
            base_high=0.9,
            windows=rows([[0.33, "triple"], [0.77, "door", {"light": 0.4}]], TWO, [[0.5, "arch"]]),
            porches=[
                dict(
                    kind="stoop",
                    at=0.77,
                    wide=2.2,
                    deep=1.2,
                    hood=True,
                    roof="shed",
                    rise=0.5,
                    flight=1.3,
                    colors=STEPS | {"roof": "#eef0f0"},
                )
            ],
        ),
    ),
    dict(
        NORTH,
        id="s-426_-484 south",
        parts=[
            [7.5, 16.5, 0.2, 8.7, "ridge_x", 6.5, 0.75],
            [0.6, 7.5, 2.5, 8.2, "flat", 6.2, 0],
            [0.6, 7.5, 0.2, 2.5, "flat", 3.6, 0],
            [15.9, 19.0, 0.2, 8.7, "shed_w", 3.35, 0.25],
        ],
        chimneys=[[8.4, 4.0, 11.0]],
        says=dict(
            wall=["siding", "#d6bba7"],
            roof="#9a453c",
            door="#6b3a2e",
            trim="#6e2a2c",
            rail="#f0eee6",
            wings=True,
            bays=[dict(side="right", at=0.3, wide=1.7, deep=0.5, floors=[1], shape="square")],
            windows=rows(
                [[0.12, "sash"], [0.33, "sash"], [0.54, "sash"], [0.8, "door", {"light": 0.5}]],
                THREE,
                [[0.5, "sash"]],
            ),  # fmt: skip
            porches=[
                dict(
                    kind="stoop",
                    at=0.8,
                    wide=1.9,
                    deep=1.1,
                    hood=True,
                    roof="gable",
                    rise=0.6,
                    flight=1.1,
                    colors={"trim": "#f0eee6", "roof": "#6e2a2c"},
                )
            ],
        ),
    ),
    dict(
        NORTH,
        id="s-426_-484 north",
        parts=[
            [7.8, 16.5, 9.3, 17.3, "gambrel_x", 7.0, 1.12],
            [2.6, 7.8, 9.3, 15.5, "flat", 7.0, 0],
            [0.2, 2.6, 9.3, 13.4, "flat", 4.2, 0],
            [15.9, 19.1, 9.3, 17.3, "shed_w", 3.35, 0.25],
        ],
        chimneys=[],
        says=dict(
            wall=["siding", "#e3e6e5"],
            roof="#a4a8a5",
            door="#3a3432",
            trim="#f3f2ec",
            shutters="#3d5a8c",
            shut=False,
            wings=True,
            dormers=[dict(side="left", at=0.72, wide=2.8, roof="gable", back=1.0, windows=2)],
            windows=rows(
                [
                    [0.2, "pair", {"w": 2.3}],
                    [0.45, "sash"],
                    [0.63, "door", {"light": 0.5}],
                    [0.85, "sash"],
                ],
                [[t, kind, {"shutters": True}] for t, kind in THREE],
                [[0.5, "pair"]],
            ),
            porches=[
                dict(
                    kind="stoop",
                    at=0.63,
                    wide=1.7,
                    deep=0.9,
                    flight=1.1,
                    colors={"steps": ["boards", "#8a7762"]},
                )
            ],
            fences=[dict(kind="picket", out=2.6, high=0.9, gate=0.62, over=0.2)],
        ),
    ),
]


class House(houses.House):
    """A house of the row with what a look cannot say."""

    def walls(self, p, rest, detail, porches):
        old, blue = self.mats, ["brick", "#34549c"]
        if self.row["id"] == "s-426_-484 north" and p.kind == "shed_w":
            self.mats = old | {"base": self.paint(blue)}  # under the closed front only
        super().walls(p, rest, detail, porches)
        self.mats = old

    def attic(self, w, name, t0, z, eaves, peak, s):
        super().attic(w, name, t0, z, eaves, peak, s)
        if peak - eaves < 1.5:  # the low roof of the closed front
            return
        if name == "front" and self.row["id"] == "s-428_-504 north":
            sawtooth(w, z + eaves, z + peak)
        if name == "front" and self.row["id"] == "s-426_-484 south":
            vent(w, w.len / 2, z + eaves + 2.15)


def sawtooth(w, z0, z1, out=houses.OVER - 0.03, tooth=0.3):
    """A board under both slopes of a gable with its lower edge cut in teeth."""
    mid, high = w.len / 2, z1 - z0
    n = round(math.hypot(mid, high) / tooth)
    for way in (-1, 1):
        at = lambda k, way=way: (mid + way * mid * (1 - k / n), z0 + high * k / n)  # noqa: E731
        for k in range(n):
            (s, a), (m, b), (t, c) = at(k), at(k + 0.5), at(k + 1)
            for ring in ([(s, a - 0.22), (t, c - 0.22), (t, c), (s, a)],
                         [(s, a - 0.22), (m, b - 0.5), (t, c - 0.22)]):  # fmt: skip
                ring = ring if way < 0 else ring[::-1]
                w.m.poly([w.at(q, v, out) for q, v in ring], w.mats["trim"])
                w.m.poly([w.at(q, v, out - 0.04) for q, v in ring[::-1]], w.mats["trim"])


def vent(w, s, z, r=0.24):
    """A round white vent with dark slits."""
    white = looks.paint("#f3f1ea")
    turn = [math.tau * k / 14 for k in range(14)]
    w.m.poly([w.at(s + r * math.cos(t), z + r * math.sin(t), 0.03) for t in turn], white)
    for k in (-1, 0, 1):
        half = 0.8 * math.sqrt(r * r - (k * r / 2) ** 2)
        w.flat(s - half, s + half, z + k * r / 2 - 0.02, z + k * r / 2 + 0.02, "iron", 0.04)


def creeper(h):
    """Red leaves over the brick of the right wall, thinner toward the top, clear of its windows."""
    s, draw = h.side_named("right"), random.Random(428)
    lo, hi = h.extent[s]
    reds = [looks.paint(c, "grass") for c in ("#9a3b2c", "#7f2f27", "#b14d33")]
    for p in h.solids:
        if p.next[s] or p.kind == "flat" or h.floors(p) < 1:
            continue
        a, b = p.side(s)
        w, t0 = Wall(h.m, h.xy(*a), h.xy(*b), h.mats), h.line(p, s)[0]
        foot = min(h.ground(*w.at(t, 0)[:2]) for t in (0, w.len))
        top, step = h.low + p.low - 0.3, h.storey(p)
        holes = []
        for floor in range(1, h.floors(p) + 1):
            for at, kind, more in sides.row_of(h.look, "right", floor) or []:
                wide, tall, sill, _ = sides.size(kind, more)
                mid, z = lo + (hi - lo) * at - t0, h.low + h.base + step * (floor - 1) + sill
                holes.append((mid - wide / 2 - 0.3, mid + wide / 2 + 0.3, z - 0.3, z + tall + 0.3))
        wave = [draw.uniform(0.6, 1.0) for _ in range(int(w.len) + 2)]
        for i in range(int(w.len / 0.24)):
            t = 0.12 + i * 0.24
            k = int(t)
            reach = foot + (top - foot) * (wave[k] + (wave[k + 1] - wave[k]) * (t - k))
            for j in range(int((reach - foot) / 0.24)):
                q, z = t + draw.uniform(-0.1, 0.1), foot + 0.1 + j * 0.24 + draw.uniform(-0.1, 0.1)
                if any(c < q < d and e < z < f for c, d, e, f in holes) or draw.random() < 0.12:
                    continue
                turn, r = draw.uniform(0, 1.6), draw.uniform(0.15, 0.22)
                ring = [(q + r * math.cos(turn + math.pi * n / 2),
                         z + r * math.sin(turn + math.pi * n / 2)) for n in range(4)]  # fmt: skip
                ring = [(min(max(u, 0.0), w.len), min(v, top + 0.1)) for u, v in ring]
                out = draw.uniform(0.045, 0.1)
                h.m.poly([w.at(u, v, out) for u, v in ring], draw.choice(reds))


def footprint():
    """The ground under the walls, which stand in from the eaves."""
    out = []
    for h in HOUSES:
        (ax, ay), (c, s) = h["at"], h["turn"]
        for x0, x1, y0, y1, *_ in h["parts"]:
            ring = box(x0 + 0.4, y0 + 0.4, x1 - 0.4, y1 - 0.4)
            out.append(affine_transform(ring, [c, -s, s, c, ax, ay]))
    return unary_union(out)


def build(m, p):
    road = p.shape("road")
    for h in HOUSES:
        says = h["says"] | {"front": "e", "unverified": UNSURE}
        row = {k: v for k, v in h.items() if k != "says"} | {"low": LOW, "use": "house"}
        row = looks.shaped(row, says, 1900)
        mats = looks.home_mats(row, says)
        home = House(m, row, mats, p.z, lambda x, y: road.distance(Point(x, y)))
        with m.inferred(looks.guessed(row, says).__contains__):
            home.build(2)
        if h["id"] == "s-428_-504 north":
            creeper(home)
        if p.props:  # no other fence or hedge was seen than the low white one of the last house
            p.props.edges[h["id"]] = ""
        if home.doorway:
            p.homes.append((h["id"], *home.doorway))
        p.fronts += home.fronts
