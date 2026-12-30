"""Feather flags told by a list in a plan file: a tall cloth on a bent pole, with letters that stand
one over the other, right on the side they are read from and mirrored on the other, as the print
shows through. Pure; faces are rings of (s, u, z)."""

import math

from facade import fittings, typed

FINE = 28  # pieces from the foot to the tip
THICK = 0.012  # m: the cloth
FILM = 0.03, 0.06  # m: how far coloured fields and what is printed on them stand off the cloth


class Flag:
    """The shape of one flag in its own plane: `a` metres along `way` from the foot, `z` up."""

    def __init__(self, v):
        self.at, self.high, self.lean, self.wide = v["at"], v["high"], v["lean"], v["wide"]
        n = math.hypot(*v["way"])
        self.way = v["way"][0] / n, v["way"][1] / n

    def pole(self, t):
        """How far the pole's side has bent over at the height `t` (0 the foot, 1 the tip)."""
        return self.lean * t**1.9

    def edges(self, t):
        """The two edges of the cloth at the height `t`: narrow at the foot, round at the tip."""
        wide = self.wide * min(0.55 + 1.5 * t, 1) * math.sqrt(max(1 - max(t - 0.82, 0) / 0.18, 0))
        return self.pole(t), self.pole(t) + wide

    def ring(self, low, high):
        steps = [low + (high - low) * i / FINE for i in range(FINE + 1)]
        near = [(self.edges(t)[0], t * self.high) for t in steps]
        far = [(self.edges(t)[1], t * self.high) for t in steps]
        ring = near + far[::-1]
        return [p for i, p in enumerate(ring) if math.dist(p, ring[i - 1]) > 1e-6]

    def place(self, a, z, off):
        """A point of the plane, `off` metres to the side the print is read from."""
        (s, u, foot), (x, y) = self.at, self.way
        return s + a * x - off * y, u + a * y + off * x, foot + z

    def film(self, ring, off):
        """A flat field on both sides of the cloth, each looking out."""
        ring = ring if fittings.area(ring) > 0 else ring[::-1]
        front = [self.place(a, z, -off) for a, z in ring]
        return [front, [self.place(a, z, off) for a, z in ring[::-1]]]


def strips(flag, low, high):
    """The rings of a field over the cloth between two heights, piece by piece (each convex)."""
    n = max(1, round((high - low) * FINE))
    for i in range(n):
        a, b = (low + (high - low) * k / n for k in (i, i + 1))
        (a0, a1), (b0, b1) = flag.edges(a), flag.edges(b)
        ring = [(a0, a * flag.high), (a1, a * flag.high), (b1, b * flag.high), (b0, b * flag.high)]
        yield [p for k, p in enumerate(ring) if math.dist(p, ring[k - 1]) > 1e-6]


def cloth(flag):
    """The cloth as a closed board, piece by piece along its height."""
    ring = flag.ring(0, 1)
    ring = ring if fittings.area(ring) > 0 else ring[::-1]
    front, back = ([flag.place(a, z, d) for a, z in ring] for d in (-THICK / 2, THICK / 2))
    n = len(ring)
    rim = [[back[i], back[(i + 1) % n], front[(i + 1) % n], front[i]] for i in range(n)]
    faces = [f for r in strips(flag, 0, 1) for f in flag.film(r, THICK / 2)]
    return faces, rim


def letters(flag, v):
    """The words of a flag as flat rings in its plane: one letter over the other, or in a line."""
    low, high = v["span"]
    text = [v["text"]] if v.get("line") else list(v["text"])
    for i, c in enumerate(text):
        t = high - (high - low) * (i + 0.5) / len(text)
        a0, a1 = flag.edges(t)
        long = (a1 - a0) * (0.74 if v.get("line") else 0.62)
        for ring in typed.word(c, (0, 0, 0), 0, v["high"], long):
            yield [((a0 + a1) / 2 + x, t * flag.high + z - v["high"] / 2) for x, _, z in ring]


def parts(plan):
    out = []
    for v in plan["feathers"]:
        flag, faces = Flag(v), {}
        skin, rim = cloth(flag)
        faces[v["cloth"]] = skin + rim
        for low, high, what in v["ends"]:
            for ring in strips(flag, low, high):
                faces.setdefault(what, []).extend(flag.film(ring, FILM[0]))
        if "disc" in v:
            t, r, what = v["disc"]
            mid = sum(flag.edges(t)) / 2, t * flag.high
            turn = [math.tau * i / 16 for i in range(16)]
            ring = [(mid[0] + r * math.cos(w), mid[1] + r * math.sin(w)) for w in turn]
            faces.setdefault(what, []).extend(flag.film(ring, FILM[1]))
        for word in v["words"]:
            for ring in letters(flag, word):
                faces.setdefault(word["what"], []).extend(flag.film(ring, FILM[1]))
        steps = [i / 8 for i in range(9)]
        line = [flag.place(flag.pole(t) - 0.02, t * flag.high - 0.25, 0) for t in steps]
        rods = [("dark", 0.018, p, q) for p, q in zip(line, line[1:], strict=False)]
        out.append((v["part"], list(faces.items()), rods))
    return out
