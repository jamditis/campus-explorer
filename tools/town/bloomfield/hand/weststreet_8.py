"""Five gabled houses at the north end of West Street, four with a low front room under a roof of
its own, in other colours than the house behind it; the fifth is here for its pale chimney. The plan
holds two of them as one building; here each has its own outline and look. The others are the kit's
houses as their looks say them (looks/3_-4.json), one with the solar panels that the 2020 aerial
shows on its south slope.

Places, heights and the panels are from the 2023 scan and the 2020 aerial; colours, doors, windows
and front rooms as seen in the street, October 2026. The low side room of the first house and the
two roof windows of the red one are from the aerial and words of December 2026. UNVERIFIED: the
windows of the backs and most of those of the sides, how far back the chimneys stand, and the side
room's height, walls and windows."""

from pathlib import Path

import houses
import looks
import sides
from facade import Wall
from shapely.geometry import Point

TWO, SOLAR, RED, PALE = "s482_-509", "s485_-522", "s486_-541", "s490_-556"
IDS = {TWO, SOLAR, RED, PALE}
BLOCK = looks.material("block", "#c6c4bd")  # small chimneys of grey block
ROOMS = {  # the colours of the low front rooms
    TWO: {"wall": ["brick", "#d6d4ce"], "roof": "#a9aeb0"},
    SOLAR: {"roof": "#8d5f4a"},
    RED: {"wall": ["siding", "#d9c48f"], "casing": "#5c2f28"},
}
SECOND = {
    "front": "e", "wall": ["siding", "#e3d49c"], "trim": "#4d3a2e", "casing": "#4d3a2e",
    "frame": "#54443a", "door": "#eeece6", "roof": "#54473e", "base_high": 0.55,
    "wings": True, "porches": [{"kind": "none"}], "panes": [1, 1, 1, 1],
    "chimneys": [[13.0, 6.4, 9.2]],
    "windows": {
        "front": {"1": [[0.17, "door", {"light": 0.4}], [0.63, "flanked", {"w": 2.7}]],
                  "2": [[0.27, "sash"], [0.73, "sash"]], "attic": [[0.5, "small"]]},
        "left": {"1": [[0.3, "sash"], [0.62, "small"], [0.93, "small"]],
                 "2": [[0.25, "sash"], [0.62, "sash"]]},
        "right": {"1": [[0.4, "sash"], [0.72, "small"]], "2": [[0.38, "sash"], [0.75, "sash"]]},
        "back": {"1": 1, "2": 2, "attic": []}},
    "fences": [{"kind": "hedge", "side": "front", "out": 0.75, "high": 0.75, "from": 0.32,
                "to": 1.0}],
    "unverified": ["base", "windows.left", "windows.right", "windows.back"]}  # fmt: skip
SECOND_ROOM = {"wall": ["siding", "#80493c"], "roof": "#55585a", "trim": "#efece4",
               "casing": "#f1efe9"}  # fmt: skip
PARTS = [  # x runs south along the street, y east to it
    [[1.0, 7.5, 4.5, 13.0, "ridge_y", 5.85, 0.9], [1.4, 7.1, 1.0, 4.5, "flat", 3.6, 0.0],
     [1.0, 7.5, 13.0, 15.4, "shed_s", 3.0, 0.35], [-0.6, 1.0, 3.2, 9.6, "flat", 2.9, 0.0]],
    [[10.0, 16.0, 4.6, 13.0, "ridge_y", 5.76, 0.93], [10.0, 16.0, 1.4, 4.6, "flat", 5.96, 0.0],
     [10.0, 16.0, 13.0, 15.4, "shed_s", 3.0, 0.32]],
]  # fmt: skip


class Fronted(houses.House):
    """A house whose low rooms at the street have colours of their own."""

    room = None

    def low_room(self, p):
        """Whether a part is a low room before the front of the main one."""
        s = self.head
        way = 1 if s in "ne" else -1
        return p is not self.main and way * (self.face_of(p, s) - self.face_of(self.main, s)) > 0.5

    def tinted(self, draw, *parts):
        old = self.mats
        if self.room and any(map(self.low_room, parts)):
            self.mats = looks.recolored(old, self.room)
        draw()
        self.mats = old

    def wall(self, p, *rest):
        self.tinted(lambda: super(Fronted, self).wall(p, *rest), p)
        self.dark_boards(p, *rest)

    def row_on(self, p, s, name, floor, t0, length):
        row = super().row_on(p, s, name, floor, t0, length)
        if floor == 1:
            self.ground_row = row
        return row

    def dark_boards(self, p, s, ends, *rest):
        """The ground floor's own casing on the walls behind the front room."""
        a, b = ends
        if self.room is not ROOMS[RED] or self.low_room(p):
            return
        row, self.ground_row = getattr(self, "ground_row", []), []
        w = Wall(self.m, self.xy(*a), self.xy(*b), looks.recolored(self.mats, self.room))
        for t, kind, more in row:
            wide, tall, sill, _ = sides.size(kind, more)
            c, d, k = self.low + self.base + sill, self.low + self.base + sill + tall, 0.11
            e, f = t - wide / 2, t + wide / 2
            top = d + k + 0.03
            for q in (
                (e - k, e, c - k, d),
                (f, f + k, c - k, d),
                (e, f, c - k, c),
                (e - k, f + k, d, top),
            ):
                w.flat(*q, "casing", 0.05)

    def roof(self, p):
        self.tinted(lambda: super(Fronted, self).roof(p), p)

    def joints(self, p, porches):
        beside = [n[2] for s in "en" for n in p.next[s]]
        self.tinted(lambda: super(Fronted, self).joints(p, porches), p, *beside)


def house(m, p, row, known, fine, room):
    road, mats = p.shape("road"), looks.home_mats(row, known) | {"chimney": BLOCK}
    home = Fronted(m, row, mats, p.z, lambda x, y: road.distance(Point(x, y)))
    home.room = room
    with m.inferred(looks.guessed(row, known).__contains__):
        home.build(fine)
    return home


def panels(m, home):
    """Two rows of dark panels, a hand over the slope that looks south."""
    q, mat, edge = home.main, looks.paint("#1c222b"), looks.paint("#4a5058")
    x0, x1, y0, y1, n = q.x0 + 0.35, q.x1 - 0.25, (q.y0 + q.y1) / 2 + 0.25, q.y1 - 0.45, 6
    at = lambda x, y, up=0.12: home.pt(x, y, q.z(x, y) + up)  # noqa: E731
    m.poly([at(x0, y0, 0.1), at(x1, y0, 0.1), at(x1, y1, 0.1), at(x0, y1, 0.1)], edge)
    ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for a, b in zip(ring, [*ring[1:], ring[0]], strict=True):
        m.poly([at(*a, 0.0), at(*b, 0.0), at(*b, 0.1), at(*a, 0.1)], edge)
    dx, dy = (x1 - x0) / n, (y1 - y0) / 2
    for i in range(n):
        for j in range(2):
            a, b = x0 + dx * i + 0.03, x0 + dx * (i + 1) - 0.03
            c, d = y0 + dy * j + 0.03, y0 + dy * (j + 1) - 0.03
            m.poly([at(a, c), at(b, c), at(b, d), at(a, d)], mat)


def roof_windows(m, home):
    """Two small white windows on the slope that looks south, near the ridge."""
    q, white, glass = home.main, looks.paint("#eceeec"), looks.paint("#8d979c")
    y = (q.y0 + q.y1) / 2 + 0.35
    for x in (q.x0 + 3.8, q.x1 - 1.1):
        for grow, up, mat in ((0.0, 0.1, white), (0.07, 0.11, glass)):
            a, b, c, d = x - 0.28 + grow, x + 0.28 - grow, y + grow, y + 0.6 - grow
            ring = [(a, c), (b, c), (b, d), (a, d)]
            m.poly([home.pt(*s, q.z(*s) + up) for s in ring], mat)
            for s, t in zip(ring, [*ring[1:], ring[0]], strict=True):
                m.poly([home.pt(*s, q.z(*s)), home.pt(*t, q.z(*t)),
                        home.pt(*t, q.z(*t) + up), home.pt(*s, q.z(*s) + up)], mat)  # fmt: skip


def build(m, p):
    table = looks.table(Path(__file__).parents[1])
    for b in p.d["buildings"]:
        if b["id"] not in IDS:
            continue
        fine = p.own.detail(Point(b["at"]))
        if b["id"] == TWO:
            both = ((table[TWO], ROOMS[TWO]), (SECOND, SECOND_ROOM))
            for parts, (known, room) in zip(PARTS, both, strict=True):
                row = {k: b[k] for k in ("id", "low", "at", "turn", "use")} | {"parts": parts}
                house(m, p, looks.shaped(row, known, 1908), known, fine, room)
            continue
        home = house(m, p, b, table[b["id"]], fine, ROOMS.get(b["id"]))
        if b["id"] == SOLAR:
            panels(m, home)
        elif b["id"] == RED:
            roof_windows(m, home)
