"""The two long street sides of the Franklin Street Residence Hall.

The bays are measured with tools/evidence/wall_photo.py on the builder's photograph of the west side
(looks.json names it), the wall's length and height taken from the scan: a brick block with two
slim windows and a cream top storey every 13.3 m, and between the blocks three storeys of wide
windows over grey metal, each under a sunshade. UNVERIFIED: how far the blocks stand out, and that
the east side repeats the same bays, and how far apart the columns of the arcade on Broad
Street stand (seen by eye in street-level imagery)."""

import math

GLASS = ("glass", "window", "#2b3640")
STEP, FIRST, BLOCK, OUT = 13.3, 8.5, 7.0, 0.8
CREAM = ("limestone", "wall_e6dcc0", "#e6dcc0")
BRICK = ("brick", "wall_a65b45", "#a65b45")
PANEL = ("metal", "wall_a9aeb2", "#a9aeb2")
FRAME = ("metal", "trim_f0efe9", "#f0efe9")
STOREYS = (5.4, 8.6, 11.85)


class Side:
    """A wall from the plan point `a` (at the tower) to `b`, the outside `out` away from it."""

    def __init__(self, m, a, b, left, low):
        self.m, self.a, self.low, self.long = m, a, low, math.dist(a, b)
        self.u = ((b[0] - a[0]) / self.long, (b[1] - a[1]) / self.long)
        self.w = (-self.u[1], self.u[0]) if left else (self.u[1], -self.u[0])
        self.left = left

    def at(self, s, t):
        return tuple(self.a[i] + self.u[i] * s + self.w[i] * t for i in (0, 1))

    def bar(self, s0, s1, z0, z1, t0, t1, mat):
        half = ((s1 - s0) / 2, (t1 - t0) / 2)
        self.m.box(self.at((s0 + s1) / 2, (t0 + t1) / 2), self.u, half, self.low + z0,
                   self.low + z1, mat, True)  # fmt: skip

    def pane(self, s0, s1, z0, z1, t, panes=1, mat=GLASS):
        """A window with its frame; `panes`: how many side by side."""
        p, q = self.at(s0, t), self.at(s1, t)
        if self.left:
            p, q = q, p
        a, b = self.low + z0, self.low + z1
        self.m.poly([(*p, a), (*q, a), (*q, b), (*p, b)], mat)
        for i in range(panes + 1):
            s = s0 + (s1 - s0) * i / panes
            self.bar(s - 0.05, s + 0.05, z0, z1, t - 0.03, t + 0.05, FRAME)


def block(w, s):
    """One brick block: two slim windows three floors high, two small ones in the cream storey."""
    e = s + BLOCK
    w.bar(s, e, 4.4, 11.9, 0, OUT, BRICK)
    w.bar(s, e, 11.9, 14.4, 0, OUT, CREAM)
    w.bar(s - 0.15, e + 0.15, 11.9, 12.15, 0, OUT + 0.15, CREAM)
    w.bar(s - 0.5, e + 0.5, 14.4, 14.85, 0, OUT + 0.9, CREAM)
    for x in (s + 1.1, s + 4.6):
        w.pane(x, x + 1.25, 4.7, 10.3, OUT + 0.03, 2)
        for z in (6.2, 7.6, 9.0):
            w.bar(x, x + 1.25, z, z + 0.08, OUT, OUT + 0.07, FRAME)
        w.bar(x - 0.15, x + 1.4, 10.3, 10.5, OUT, OUT + 0.12, CREAM)
        w.pane(x + 0.1, x + 1.1, 12.4, 13.8, OUT + 0.03, 2)
    for x in (s + 0.2, s + 3.35, s + 6.5):  # the brackets under the eaves
        w.bar(x, x + 0.3, 13.7, 14.4, OUT, OUT + 0.6, CREAM)


def recess(w, s, e):
    """Between two blocks: windows, grey metal under them, a sunshade over them."""
    m = (s + e) / 2
    w.bar(m - 1.9, m + 1.9, 4.4, 13.3, 0, 0.06, PANEL)
    for z in STOREYS:
        w.pane(m - 1.75, m + 1.75, z, z + 1.45, 0.09, 3)
        for i in range(4):
            w.bar(m - 1.9, m + 1.9, z + 1.65, z + 1.7, 0.2 + i * 0.27, 0.32 + i * 0.27, FRAME)
        for x in (m - 1.9, m + 1.8):
            w.bar(x, x + 0.1, z + 1.6, z + 1.72, 0, 1.15, FRAME)


def side(m, a, b, left, low):
    w = Side(m, a, b, left, low)
    n = int((w.long - FIRST - 1) // STEP + ((w.long - FIRST - 1) % STEP >= BLOCK))
    w.bar(0.5, w.long, 3.0, 4.4, 0, 0.25, CREAM)
    w.bar(0.5, w.long, -0.6, 3.0, 0, 0.03, CREAM)
    for k in range(n):
        s = FIRST + k * STEP
        block(w, s)
        recess(w, s - (STEP - BLOCK) if k else 1.0, s)
    if not left:
        return arcade(w)
    for k in range(int((w.long - 3) // 6)):  # the shop windows, and the pillars between them
        s = 2.4 + 6.0 * k
        w.pane(s, s + 2.7, 0.35, 2.9, 0.05, 3)
        w.bar(s - 1.9, s - 1.1, -0.6, 3.0, 0, OUT, CREAM)


def arcade(w):
    """Broad Street's ground floor: open square columns under the upper floors, shops behind."""
    reach, n = OUT + 0.25, round((w.long - 1.4) / 3.33)
    step = (w.long - 1.4) / n
    w.bar(0.4, w.long, 3.25, 4.4, 0.25, reach, CREAM)
    w.bar(0.3, w.long, 4.25, 4.45, 0.25, reach + 0.15, CREAM)
    for k in range(n + 1):
        s = 0.4 + step * k
        w.bar(s, s + 0.6, -0.6, 3.25, reach - 0.6, reach, CREAM)
        w.bar(s - 0.06, s + 0.66, -0.6, 0.35, reach - 0.66, reach + 0.06, CREAM)
        w.bar(s - 0.06, s + 0.66, 3.05, 3.25, reach - 0.66, reach + 0.06, CREAM)
        if k < n:  # a shop's front between two columns, every third with its door
            a, b = s + 0.55, s + step + 0.05
            if k % 3 == 1:
                w.pane(a, a + 1.0, 0.02, 2.95, 0.06, 1)
                w.bar(a + 0.05, a + 0.95, 2.2, 2.28, 0.06, 0.12, FRAME)
                a += 1.1
            w.pane(a, b, 0.4, 2.95, 0.06, 2)


def sides(m, row):
    r = row["body"][0][0]
    side(m, r[10], r[0], False, row["low"])
    side(m, r[4], r[3], True, row["low"])
