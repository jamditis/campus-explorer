"""A doorway that a walker goes through, and its door: a wall with a real hole, and two leaves of
boards or of glass that viewer/doors.js opens (nodes `DOOR_...` with the extras of
viewer/doors-math.js). Pure."""

import math

IN = 0.34  # metres from the wall's face to the back of its reveal
OPEN = 100  # degrees


def lump(w, s, z, out, mat):
    """A closed box on a wall's frame: `s`, `z` and `out` from and to."""
    (s0, s1), (z0, z1), (o0, o1) = s, z, out
    put = lambda *q: w.m.poly([w.at(*e) for e in q], w.mats[mat])  # noqa: E731
    put((s0, z0, o1), (s1, z0, o1), (s1, z1, o1), (s0, z1, o1))
    put((s1, z0, o0), (s0, z0, o0), (s0, z1, o0), (s1, z1, o0))
    put((s0, z0, o0), (s0, z0, o1), (s0, z1, o1), (s0, z1, o0))
    put((s1, z0, o1), (s1, z0, o0), (s1, z1, o0), (s1, z1, o1))
    put((s0, z1, o1), (s1, z1, o1), (s1, z1, o0), (s0, z1, o0))
    put((s0, z0, o0), (s1, z0, o0), (s1, z0, o1), (s0, z0, o1))


def hole(w, s, z, foot, top, mat="wall", back=IN):
    """The whole wall from `foot` to `top` with a way through it at `s` and `z`, open behind."""
    (s0, s1), (z0, z1) = s, z
    w.flat(0, s0, foot, top, mat)
    w.flat(s1, w.len, foot, top, mat)
    w.flat(s0, s1, z1, top, mat)
    w.flat(s0, s1, foot, z0, mat)
    sides(w, s, z, mat, back)


def sides(w, s, z, mat="wall", back=IN):
    """The four faces of a hole in a wall, from its front to its back."""
    (s0, s1), (z0, z1) = s, z
    put = lambda *q: w.m.poly([w.at(*e) for e in q], w.mats[mat])  # noqa: E731
    put((s0, z0, 0), (s0, z0, -back), (s0, z1, -back), (s0, z1, 0))
    put((s1, z0, -back), (s1, z0, 0), (s1, z1, 0), (s1, z1, -back))
    put((s0, z1, -back), (s1, z1, -back), (s1, z1, 0), (s0, z1, 0))
    put((s0, z0, 0), (s1, z0, 0), (s1, z0, -back), (s0, z0, -back))


def _pair(w, key, s, z0, origin, out):
    """Starts the node of each of the two leaves and says what it is: (side, from, to, hinge)."""
    mid = (s[0] + s[1]) / 2
    for side, a, b in (("w", s[0], mid), ("e", mid, s[1])):
        hinge, turn = (a, OPEN) if side == "w" else (b, -OPEN)
        x, y, _ = w.at(hinge, 0, out)
        door = {
            "id": key,
            "building": key,
            "kind": "swing",
            "axis": [0, 0, 1],
            "open": turn,
            "hinge": [round(x + origin[0], 4), round(y + origin[1], 4), round(z0, 4)],
        }
        w.m.named(f"DOOR_{key}_{side}", {"door": door})
        yield side, a, b, hinge
    w.m.named(None)


def glazed(w, key, s, z, origin, at=-0.15, thick=0.05, stile=0.09, kick=0.25):
    """Two leaves of glass in a frame, with an upright bar to pull at on both faces, which open
    inward as `leaves` do. Materials: `leaf`, `glass` and `grip`."""
    z0, z1 = z[0] + 0.015, z[1] - 0.005
    for side, a, b, _ in _pair(w, key, s, z[0], origin, at - thick):
        a, b, out = a + 0.004, b - 0.004, (at - thick, at)
        for p, q in ((a, a + stile), (b - stile, b)):
            lump(w, (p, q), (z0, z1), out, "leaf")
        for p, q in ((z0, z0 + kick), (z1 - stile, z1)):
            lump(w, (a + stile, b - stile), (p, q), out, "leaf")
        mid = at - thick / 2
        pane = (a + stile, b - stile), (z0 + kick, z1 - stile)
        lump(w, *pane, (mid - 0.005, mid + 0.005), "glass")
        grip = b - 0.055 if side == "w" else a + 0.025
        for p, q in ((at, at + 0.05), (at - thick - 0.05, at - thick)):
            lump(w, (grip, grip + 0.03), (z0 + 0.85, z0 + 1.3), (p, q), "grip")


def leaves(w, key, s, z, origin, at=-0.2, thick=0.06, planks=5):
    """Two leaves of upright boards with ledges, long hinges and a ring, which open inward. `key`:
    the door's name; `origin`: of the place in the campus's frame (place.json), where the viewer
    has them. Materials: `door`, `ledge` and `iron`."""
    (z0, z1), mid = z, (s[0] + s[1]) / 2
    for side, a, b, hinge in _pair(w, key, s, z0, origin, at - thick):
        step = (b - a) / planks
        for k in range(planks):  # every second board stands a little back
            back = 0.008 * (k % 2)
            lump(
                w,
                (a + k * step, a + (k + 1) * step),
                (z0 + 0.015, z1),
                (at - thick, at - back),
                "door",
            )
        for h in (0.14, 0.52, 0.86):
            q = z0 + (z1 - z0) * h
            lump(
                w,
                (a + 0.04, b - 0.04),
                (q - 0.07, q + 0.07),
                (at - thick - 0.035, at - thick),
                "ledge",
            )
        far = b - 0.12 if side == "w" else a + 0.12
        for h in (0.14, 0.86):
            q = z0 + (z1 - z0) * h
            lump(w, sorted((hinge, far)), (q - 0.03, q + 0.03), (at, at + 0.014), "iron")
        ring(w, mid + (-0.13 if side == "w" else 0.13), z0 + 1.05, at + 0.02)


def ring(w, s, z, out, r=0.055, wide=0.016, n=12):
    """A flat iron ring to pull at, on its plate."""
    lump(w, (s - 0.03, s + 0.03), (z + r - 0.03, z + r + 0.05), (out - 0.02, out), "iron")
    spots = [(math.cos(2 * math.pi * k / n), math.sin(2 * math.pi * k / n)) for k in range(n + 1)]
    for (c0, d0), (c1, d1) in zip(spots, spots[1:], strict=False):
        w.m.poly(
            [
                w.at(s + c0 * r, z + d0 * r, out + 0.004),
                w.at(s + c0 * (r + wide), z + d0 * (r + wide), out + 0.004),
                w.at(s + c1 * (r + wide), z + d1 * (r + wide), out + 0.004),
                w.at(s + c1 * r, z + d1 * r, out + 0.004),
            ],
            w.mats["iron"],
        )
