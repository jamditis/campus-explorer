"""The hawk's wings: a thick arm along the leading edge, coverts behind it in rows on both faces
and the long flight feathers, all hung on the feather lines of measured.json."""

import json
from pathlib import Path

import numpy as np
from redhawk import body, fans, mesh, picture, plumage, shapes

MEASURED = json.loads(Path(__file__).with_name("measured.json").read_text())
# along a flight feather: where it comes out from under the coverts, by its number (the hand's come
# out of the arm itself), the places v from there on, and how round its end is
BARE = ((0, 1, 6, 8, 12, 16), (-0.06, -0.05, -0.04, 0.18, 0.30, 0.40))
ALONG = (0.89, 0.950, 0.986, 1.0)
ROUND = (1, 0.91, 0.66, 0.30)
# its vanes toward the next feather and the last one, as shares of the spacing, and how much of
# them the vanes behind the hand gain where the feathers lie closer toward the body
COVER, CLOSE = (0.68, 0.50), ((6, 12), (1.0, 1.36))
# the hand's first feathers: width of both vanes past the place where they part, 0.93 of the way
# to the end, and how far they slant; from their edges in seven photographs, within 1.5 cm
FREE = {
    "left": (
        *((0.042, 0.032, 0.15), (0.053, 0.025, 0.33), (0.071, 0.021, 0.19)),
        *((0.061, 0.044, 0.16), (0.056, 0.039, 0.15), (0.068, 0.041, 0.18)),
    ),
    "right": (
        *((0.066, 0.038, -0.08), (0.064, 0.046, 0.14), (0.050, 0.046, 0.55)),
        *((0.071, 0.046, 0.58), (0.074, 0.029, 0.22), (0.057, 0.039, 0.15)),
    ),
}
GROW = 0.37  # and how much wider they get toward the root, per whole length
# from here on the outer vane of the second to the seventh draws back from under its neighbour,
# which it reaches LAP under before; NOTCH further on it has its free width. So their edges part at
# 0.53, 0.60, 0.88, 0.86, 0.90 and 0.93, read off five photographs, the same on both wings to 0.04
PART, NOTCH, LAP = (0.45, 0.50, 0.84, 0.82, 0.86, 0.90), 0.20, 0.010
TILT, THICK = 0.16, 0.011  # slant and half thickness
# the coverts as the unrolled photographs show them: on the underside a short row at the arm, then
# two rows that end earlier toward the hand; the ends lean toward the tip on the right wing and
# toward the body on the outer left one. The back's lie under snow or far away: UNVERIFIED there
LEAN = {"left": ((9, 1.4), (17, 0)), "right": ((0, -0.9),)}
FROM = {"left": 5.5, "right": 2.3}  # and the feather from which on the longest row covers them
UNDER = (
    fans.Row(
        *(((4, 0.02), (8, 0.06), (14, 0.12), (18, 0.13), (25, 0.15)),),
        *(((1, 0.12), (4, 0.24), (8, 0.33), (12, 0.41), (15, 0.48), (18, 0.56), (25, 0.68)),),
        *(1.36, 0.020),
    ),
    fans.Row(((0, 0.0),), ((7, 0.10), (10, 0.16), (13, 0.26), (25, 0.31)), 1.32, 0.019, 6.5),
    fans.Row(((0, -0.07),), ((8, 0.05), (25, 0.10)), 1.1, 0.015, 7.0, every=0.78),
)
BACK = (
    fans.Row(((0, 0.24),), ((0, 0.50), (12, 0.52), (25, 0.60)), 1.40, 0.022, 2.8, ((0, -0.8),)),
    fans.Row(((0, 0.11),), ((0, 0.40),), 1.36, 0.021, 3.3, ((0, -0.7),)),
    fans.Row(((0, 0.0),), ((0, 0.26),), 1.32, 0.019, 2.8, ((0, -0.5),)),
)
LIFT = 0.008  # of the arm's feathers, about WIDE apart in ROWS rows; and how the way from row to
WIDE, ROWS, STEP = 0.058, 19, (0.050, 0.088)  # row grows from the shoulder to the wrist
SCALED = (-2.85, 1.65)  # round the arm from its front: toward the back, toward the underside
WRIST = 0.22  # so far before the arm's end its feathers give way to the hand
# the hand: a flat body that carries the arm's front edge on and runs out into the first feathers.
# How far before the arm's end (negative: past it), how far its middle lies to the front, half
# its width, half its thickness
FIST = (
    *((0.29, 0, 0.050, 0.050), (0.20, 0.002, 0.056, 0.052), (0.10, 0.008, 0.060, 0.044)),
    *((0.02, 0.012, 0.056, 0.030), (-0.04, 0.005, 0.042, 0.015), (-0.08, 0.000, 0.026, 0.006)),
)
# and the big feathers laid round it: angle from its front toward the underside, where root and
# tip lie before the arm's end, width; the first is the thumb
HAND = ((-0.15, 0.27, 0.0, 0.058), (-1.05, 0.25, -0.05, 0.105), (-2.05, 0.31, 0.01, 0.105))


def arm(side):
    """The arm under its feathers: rows of (x, y, z, half thickness, half depth), the first one
    inside the shoulder."""
    x, y, z, r = body.SHOULDERS[side][1]
    return np.array([[x, y, z, r, r], *(np.array(MEASURED["arms"][side]) - [0, 0, 0, LIFT, LIFT])])


def oval(x, y, z, arm):
    """A tube through rows of (x, y, z, half thickness, half depth), deeper from front to back
    than it is thick, as a distance shape for lists of points."""
    p, out = np.stack([x, y, z], 1), np.inf
    line = shapes.path(arm, 4)
    for a, b in zip(line, line[1:], strict=False):
        way, more = b[:3] - a[:3], b[3:] - a[3:]
        long = np.linalg.norm(way)
        way = way / long
        front = fans.unit(np.array([1.0, 0, 0]) - way[0] * way)
        off = p - a[:3]
        t = np.clip(off @ way / long, 0, 1)
        thick, deep = a[3:, None] + t * more[:, None]
        off = off - (t * long)[:, None] * way
        ahead = (off @ front) ** 2
        aside = np.maximum((off**2).sum(1) - ahead, 0)
        near = np.sqrt(ahead / deep**2 + aside / thick**2)
        slope = np.sqrt(ahead / deep**4 + aside / thick**4)
        out = np.minimum(out, near * (near - 1) / (slope + shapes.EPS))
    return out


class Wing(fans.Sheet):
    """One wing: its long feathers from the first at the tip to the last at the body."""

    thick = ((0, 0.022, 0.040), (0.12, 0.022, 0.030), (0.26, 0.018, 0.020), (0.42, 0.012, 0.012))
    ends = ((0, 1, 3, 5, 8, 12, 25), (0.15, 0.15, 0.30, 0.37, 0.45, 0.55, 0.62))
    full = (
        (0, 4, 8, 12, 16),
        (0.12, 0.3, 0.5, 0.8, 1.0),
    )  # thin at the hand, where the feathers bare their roots
    rest = (
        *((-0.05, 0.036, 0.045), (0, 0.036, 0.062), (0.06, 0.036, 0.056), (0.12, 0.036, 0.046)),
        *((0.26, 0.033, 0.034), (0.42, 0.027, 0.027), (0.58, 0.018, 0.018)),
    )

    def __init__(self, side):
        lines = MEASURED["feathers"][side]
        fine = np.linspace(0, 1, 80)
        lines = [fans.even(fans.curve(p, fine), fans.FINE) for p in lines]
        super().__init__(lines, 1 if side == "left" else -1)
        self.side = side
        self.arm = arm(side)
        line = shapes.path(self.arm, 8)[:, :3]
        self.long_arm = np.linalg.norm(np.diff(line, axis=0), axis=1).sum()

    def vanes(self, i, v):
        """Widths of a flight feather's inner and outer vane at places v, and its slant there."""
        before, after = np.interp(i, *CLOSE) * np.clip(self.spacing(v)[i], 0.035, 0.16).T
        inner, outer, tilt = COVER[0] * after, COVER[1] * before, np.full(len(v), TILT)
        free = FREE[self.side]
        if i >= len(free):
            return inner, outer, tilt
        grow = 1 + GROW * (0.93 - v)
        inner = np.minimum(inner, free[i][0] * grow)
        loose = np.ones(len(v))
        if i:
            last = np.minimum(COVER[0] * before, free[i - 1][0] * grow)
            loose = np.clip((v - PART[i - 1]) / NOTCH, 0, 1)
            loose = loose**2 * (3 - 2 * loose)  # its edge draws back in a soft curve
            outer = np.maximum(before - last + LAP, free[i][1] * grow)
        outer = outer + loose * (free[i][1] * grow - outer)
        return inner, outer, tilt + loose * (free[i][2] - tilt)

    def hem(self, p):
        """The wedge closes the gap between the last feather and the body."""
        away, out = mesh.probe(body.field, p)
        return p - np.clip(away + 0.02, 0, 0.16)[:, None] * out

    def rows(self):
        """Its rows of coverts: on the back and on the underside."""
        first = [FROM[self.side], *(row.first for row in UNDER[1:])]
        lean = LEAN[self.side]
        return BACK, [r._replace(first=f, lean=lean) for r, f in zip(UNDER, first, strict=True)]

    def places(self, i):
        """The places v along a flight feather at which it is shaped, more where it bends more and
        where its vane steps back."""
        start = np.interp(i, *BARE)
        if i in (1, 2):
            step = PART[i - 1] + NOTCH * np.array([0, 0.25, 0.5, 0.75, 1])
            return np.r_[np.linspace(start, step[0], 3, endpoint=False), step, ALONG]
        steps = 6 if i == 0 else 3 if i < 9 else 2
        return np.r_[np.linspace(start, ALONG[0], steps, endpoint=False), ALONG]

    def shape(self, i):
        """Those places, the widths of the two vanes and the slant there."""
        along = self.places(i)
        ends = np.r_[np.ones(len(along) - len(ROUND)), ROUND]
        if i < 7:
            ends[0] = 0.8  # its root hides in the hand
        inner, outer, tilt = self.vanes(i, along)
        return along, inner * ends, outer * ends, tilt

    def flight(self, i):
        """One flight feather."""
        return self.blade(i, *self.shape(i), THICK)

    def onward(self, to_go):
        """The hand at places before the arm's end: middle, the ways to the front and to the
        underside there, half width and half thickness."""
        to_go = np.asarray(to_go, float)
        c, _, front, below = self.along(np.minimum(self.long_arm - to_go, self.long_arm))
        c, past = c[:, :3], np.maximum(-to_go, 0)
        lead = 0.5 * (self.lines[0] + self.lines[1])  # past the arm it follows the first feathers
        way = np.r_[0, np.cumsum(np.linalg.norm(np.diff(lead, axis=0), axis=1))]
        c = c + np.stack([np.interp(past, way, lead[:, k] - lead[0, k]) for k in range(3)], 1)
        places, *rules = np.array(FIST[::-1]).T
        shift, wide, high = (np.interp(to_go, places, rule) for rule in rules)
        return c + shift[:, None] * front, front, below, wide, high

    def fist(self):
        """The hand's solid body, and where its triangle corners lie in the picture of strands."""
        c, front, below, wide, high = self.onward(np.linspace(FIST[0][0], FIST[-1][0], 9))
        turn = 2 * np.pi * np.arange(10) / 10
        ring = np.cos(turn)[:, None, None] * (wide[:, None] * front)
        ring = ring + np.sin(turn)[:, None, None] * (high[:, None] * below)
        ring = (c + ring).transpose(1, 0, 2)
        spot = picture.place("bark", 0, *mesh.wrapped(*ring.shape[:2], 0))
        return mesh.tube(ring if self.way > 0 else ring[:, ::-1]), spot

    def hand(self):
        """The big feathers that lie close round the hand: the thumb in front, two on the back."""
        thumb = np.array(MEASURED["landmarks"][f"thumb_feather_{self.side}"][:3])
        points, faces = plumage.BROAD
        a, b, h = points.T
        parts = []
        for turn, root, end, across in HAND:
            c, front, below, wide, high = self.onward(root + a * (end - root))
            turn = turn - b * across / np.maximum(0.5 * (wide + high), 0.03)
            out = np.cos(turn)[:, None] * front / wide[:, None]
            out = fans.unit(out + np.sin(turn)[:, None] * below / high[:, None])
            q = c + (np.cos(turn) * wide)[:, None] * front + (np.sin(turn) * high)[:, None] * below
            q = q + (h * 0.014)[:, None] * out
            if root == HAND[0][1]:  # its tip is measured
                q = q + (a**2)[:, None] * (thumb - q[a.argmax()])
            parts.append((q, faces if self.way > 0 else faces[:, ::-1]))
        return mesh.gather(parts)

    def skin(self, x, y, z):
        """What the arm's feathers lie on, as a distance shape: the arm and the body."""
        return np.minimum(oval(x, y, z, self.arm), body.field(x, y, z))

    def bone(self):
        """The arm's skin."""
        line = shapes.path(self.arm, 2)
        return mesh.limb(line[:, :3], line[:, 3], line[:, 4], 8, up=(1, 0, 0))

    def along(self, s):
        """The arm at the ways `s` from the shoulder: its row in measured.json, the way on, and the
        two ways square to it, to the front and to the underside."""
        line = shapes.path(self.arm, 8)
        way = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line[:, :3], axis=0), axis=1))]
        c, more, less = (
            np.stack([np.interp(q, way, column) for column in line.T], 1)
            for q in (s, s + 0.01, s - 0.01)
        )
        d = fans.unit((more - less)[:, :3])
        front = fans.unit(np.array([1.0, 0, 0]) - d[:, :1] * d)
        return c, d, front, np.cross(d, front) * self.way

    def sleeve(self):
        """The flat feathers that lie close round the arm from the shoulder to the wrist, their
        round ends toward the wing's tip; the longest coverts of the underside begin beside them."""
        rng = np.random.default_rng(11 + self.way)
        at, out, along, size = [], [], [], []
        steps = np.interp(np.linspace(0, 1, ROWS), (0, 1), STEP)
        steps *= (self.long_arm - WRIST) / steps.sum()
        rows = zip(steps, *self.along(np.cumsum(steps) - steps[0]), strict=True)
        turn = np.linspace(*SCALED, 60)
        for k, (step, c, d, front, below) in enumerate(rows):
            oval = np.stack([c[4] * np.cos(turn), c[3] * np.sin(turn)], 1)
            way = np.r_[0, np.cumsum(np.linalg.norm(np.diff(oval, axis=0), axis=1))]
            n = int(round(way[-1] / WIDE))
            q = (np.arange(n) + 0.5 * (k % 2) + rng.uniform(-0.12, 0.12, n)) / n * way[-1]
            a, b = (np.interp(q, way, side)[:, None] for side in oval.T)
            at.append(c[:3] + a * front + b * below + rng.uniform(-0.2, 0.2, (n, 1)) * step * d)
            out.append(fans.unit(a / c[4] ** 2 * front + b / c[3] ** 2 * below))
            aside = np.cross(out[-1], d)
            along.append(fans.unit(d + rng.uniform(-0.14, 0.14, (n, 1)) * aside))
            size.append(step * rng.uniform(1.9, 2.3, n))
        at, out, along, size = (np.concatenate(v) for v in (at, out, along, size))
        free = body.field(*at.T) > -0.05
        at, out, along, size = (v[free] for v in (at, out, along, size))
        wide = 1.14 * WIDE * rng.uniform(0.9, 1.1, len(at))
        return plumage.lay(plumage.PLATE, at, along, out, size, wide, LIFT, self.skin)
