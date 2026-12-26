"""An auditorium from a few measures: tiers that step down to a stage, three fanned blocks of seats,
a masked screen, side walls in slanted bays with blades of light, a wood ceiling and the control
room's window in the back wall. Pure Python (no bpy); fitout.py turns the parts into items.

Its one use is the Presentation Hall of the College of Communication and Media. Its shape, the
three blocks, the slanted bays, the stage at the far end and the control room behind the last row
come from the university's level 1 plan; 187 fixed seats, the 47 ft stage and the masked screen
from its rental page; colours from its photograph. The drop, the pitch of the rows and every height
are by eye (UNVERIFIED).

Local frame: s to the right of someone who looks at the stage, d from the back wall towards it,
z from the level of the entrances, which is the stage's level too.
"""

import math

SEATS = 187  # fixed seats (the university's rental page)
ROWS = 9
PITCH = 0.92  # from row to row
DROP = 0.07  # each row stands this much lower than the one behind it
BACK_AISLE = 1.35  # the level aisle behind the last row, with the six wheelchair places
STAGE = 12.0  # the stage's front edge from the back wall, on the axis
BOTTOM = -1.0
FAN = math.tan(math.radians(13.0))  # the side blocks turn towards the stage
BEND = 4.0  # half the straight middle part of the rows
SEAT = 0.58  # seat to seat
AISLE = 1.1

RED, OAK, SHELL = "#b3323a", "#b98548", "#7a4a2a"
CARPET, DARK, BLACK = "#56626e", "#2a211d", "#101114"
PALE, GLOW, WHITE = "#b7c1b4", "#8ec5e6", "#eef0f2"
WOOD, STEEL, GLASS = "#9a5f34", "#b9bcbf", "#9fb3bd"


def aisle(d):
    """The middle of the right-hand aisle at `d`: the middle block narrows towards the stage."""
    t = min(max((d - BACK_AISLE) / (ROWS * PITCH), 0.0), 1.0)
    return 5.0 - 1.6 * t


def bend(s, tilt=FAN):
    """How far a row's line at `s` lies nearer the stage than at the axis."""
    return max(0.0, abs(s) - BEND) * tilt


def _band(w, d0, d1, tilt=FAN):
    """Ring of a band across the hall between two bent lines."""
    line = [-w, -BEND, BEND, w]
    return [(s, d0 + bend(s, tilt)) for s in line] + [(s, d1 + bend(s, tilt)) for s in line[::-1]]


def _rect(s0, s1, d0, d1):
    return [(s0, d0), (s1, d0), (s1, d1), (s0, d1)]


def _turned(s, d, a, w, d0, d1):
    """A box `w` wide round (s, d), from `d0` to `d1` along the direction turned by `a`."""
    fs, fd = -math.sin(a), math.cos(a)
    rs, rd = fd, -fs
    return [
        (s + rs * i * w / 2 + fs * k, d + rd * i * w / 2 + fd * k)
        for i, k in ((-1, d0), (1, d0), (1, d1), (-1, d1))
    ]


def seat_places(w):
    """(row, s, d, turn, first of its block) of every seat: the middle block, then a side block on
    each side of an aisle, each row as many seats as fit."""
    out = []
    for k in range(ROWS):
        d = BACK_AISLE + (k + 0.42) * PITCH
        inner = aisle(d) - AISLE / 2
        n = int(2 * inner / SEAT)
        s0 = -(n - 1) * SEAT / 2
        out += [(k, s0 + i * SEAT, d, 0.0, i == 0) for i in range(n)]
        start = aisle(d) + AISLE / 2 + SEAT / 2
        turn = math.atan(FAN)
        n = int((w - 1.05 - start) / (SEAT * math.cos(turn))) + 1
        for side in (-1, 1):
            for i in range(n):
                s = start + i * SEAT * math.cos(turn)
                out.append((k, side * s, d + bend(s), side * turn, i == 0))
    return out


def _seats(w):
    out = []
    for k, s, d, a, first in seat_places(w):
        z = -k * DROP
        for part, wide, d0, d1, z0, z1, kind, colour in (
            ("seat", 0.48, 0.0, 0.42, 0.40, 0.48, "plastic", RED),
            ("seat_back", 0.48, -0.08, 0.0, 0.44, 0.88, "plastic", RED),
            ("seat_shell", 0.48, -0.11, -0.08, 0.30, 0.90, "wood", SHELL),
        ):
            ring = _turned(s, d, a, wide, d0, d1)
            out.append(
                dict(part=part, row=k, ring=ring, z0=z + z0, z1=z + z1, kind=kind, colour=colour)
            )
        c, t = math.cos(a), math.sin(a)
        for i in (-1, 1) if first else (1,) if s >= 0 or a == 0 else (-1,):
            ring = _turned(s + c * i * SEAT / 2, d + t * i * SEAT / 2, a, 0.05, -0.05, 0.40)
            out.append(
                dict(part="standard", ring=ring, z0=z, z1=z + 0.62, kind="wood", colour=SHELL)
            )
    return out


def _sides(w, depth):
    """Three slanted bays a side, dark, with blades of light in stepped groups."""
    out = []
    bays = ((0.0, 5.0), (5.0, 10.4), (10.8, depth - 2.2))
    for side in (-1, 1):
        for b, (d0, d1) in enumerate(bays):
            a, z = (w, d0), (w - 0.9, d1)
            ring = [a, z, (w, d1)]
            ring = [(side * s, d) for s, d in ring]
            out.append(
                dict(part="side_wall", ring=ring, z0=BOTTOM, z1=7.2, kind="wood", colour=DARK)
            )
            length = math.dist(a, z)
            us, ud = (z[0] - a[0]) / length, (z[1] - a[1]) / length
            n = int(length / 0.42)
            for i in range(1, n):
                step = (i * 3 + b * 2) % 7
                lo = 0.9 + 0.62 * step
                p = (a[0] + us * i * 0.42 - 0.03, a[1] + ud * i * 0.42)
                q = (p[0] + us * 0.2, p[1] + ud * 0.2)
                ring = [p, q, (q[0] + 0.05, q[1]), (p[0] + 0.05, p[1])]
                ring = [(side * s, d) for s, d in ring]
                part = dict(part="blade", ring=ring, z0=lo, z1=lo + 1.5, kind="paint", colour=GLOW)
                out.append(part)
    return out


def _back_wall(w, doors, window):
    """The pale wall behind the last row: a door gap at each end and the control room's window."""
    (g0, g1), half = doors, window
    out = []

    def wall(s0, s1, z0, z1, part="back_wall", kind="plaster", colour=PALE, d0=-0.2, d1=0.0):
        out.append(
            dict(part=part, ring=_rect(s0, s1, d0, d1), z0=z0, z1=z1, kind=kind, colour=colour)
        )

    for side in (-1, 1):
        wall(*sorted((side * half, side * g0)), 0.0, 2.15)
        wall(*sorted((side * g1, side * w)), 0.0, 2.15)
        wall(*sorted((side * half, side * w)), 2.15, 7.2)
    wall(-half, half, 0.0, 1.0)
    wall(-half, half, 2.3, 7.2)
    wall(-half, half, 1.0, 2.3, "control_glass", "glass", GLASS, -0.12, -0.10)
    for i in range(7):
        s = -half + i * half / 3
        wall(max(s - 0.03, -half), min(s + 0.03, half), 1.0, 2.3, "control_frame", "metal", STEEL)
    for s in (-2.6, 0.0, 2.6):  # the projection windows over it
        wall(s - 0.3, s + 0.3, 3.6, 4.3, "projection_window", "paint", BLACK, 0.0, 0.02)
    return out


def _stage(w, depth):
    floor = -ROWS * DROP
    tilt = 0.18
    front = [(s, STAGE + bend(s, tilt)) for s in (-w, -BEND, BEND, w)]
    ring = [*front, (w, depth), (-w, depth)]
    out = [
        dict(part="stage_body", ring=ring, z0=BOTTOM, z1=-0.03, kind="wood", colour=SHELL),
        dict(part="stage", ring=ring, z0=-0.03, z1=0.0, kind="wood", colour=OAK),
    ]
    rise = -floor / 3
    for side in (-1, 1):  # three risers up at each end
        for i in range(2):
            d1 = STAGE + bend(w - 1.4, tilt) - 0.02
            ring = _rect(
                *sorted((side * (w - 2.1), side * (w - 1.0))),
                d1 - 0.3 * (2 - i),
                d1 - 0.3 * (1 - i),
            )
            top = floor + rise * (i + 1)
            out.append(dict(part="step", ring=ring, z0=BOTTOM, z1=top, kind="wood", colour=OAK))
    wall = depth - 0.75  # the screen's wall before the hall's own end wall
    for s0, s1, z0, z1, off, part, kind, colour in (
        (-5.6, 5.6, 0.0, 7.2, 0.0, "screen_wall", "plaster", "#d9d6cf"),
        (-5.3, 5.3, 1.35, 6.75, 0.04, "masking", "paint", BLACK),
        (-4.2, 4.2, 1.75, 6.4, 0.06, "screen", "paint", WHITE),
    ):
        ring = _rect(s0, s1, wall - off, depth if off == 0 else wall)
        out.append(dict(part=part, ring=ring, z0=z0, z1=z1, kind=kind, colour=colour))
    return out


def _ceiling(w, depth):
    """Bands of wood across the hall with dark slots between them, a line of light in every other
    slot and small lamps in the bands."""
    lid = _rect(-w, w, 0.0, depth)
    out = [dict(part="plenum", ring=lid, z0=7.2, z1=7.24, kind="paint", colour=BLACK)]
    n, slot = 6, 0.34
    deep = depth / n
    for i in range(n):
        d0, z = i * deep + slot / 2, 5.7 + 0.85 * math.sin(math.pi * (i + 1) / (n + 1))
        ring = _rect(-w, w, d0, d0 + deep - slot)
        out.append(dict(part="ceiling", ring=ring, z0=z, z1=z + 0.08, kind="wood", colour=WOOD))
        if i % 2:
            ring = _rect(-w + 1.2, w - 1.2, d0 - slot * 0.65, d0 - slot * 0.35)
            out.append(
                dict(part="lamp", ring=ring, z0=z + 0.1, z1=z + 0.14, kind="paint", colour=WHITE)
            )
        for s in (-6.0, -3.6, -1.2, 1.2, 3.6, 6.0):
            ring = _rect(s - 0.08, s + 0.08, d0 + deep / 2 - 0.25, d0 + deep / 2 - 0.09)
            out.append(dict(part="lamp", ring=ring, z0=z - 0.02, z1=z, kind="paint", colour=WHITE))
    return out


def parts(spec):
    """Every part as {part, ring [(s, d)], z0, z1, kind, colour}, heights over the entrances."""
    w, depth = spec["half_width"], spec["depth"]
    ends = BACK_AISLE + ROWS * PITCH
    floor = dict(kind="rubber", colour=CARPET)
    out = []
    for k in range(ROWS):
        d0 = BACK_AISLE + k * PITCH
        ring = _band(w, d0, d0 + PITCH)
        out.append(dict(part="tier", ring=ring, z0=BOTTOM, z1=-k * DROP, **floor))
    ring = _rect(-w, w, 0.0, BACK_AISLE)[:2] + _band(w, 0.0, BACK_AISLE)[4:]
    out.insert(0, dict(part="back_aisle", ring=ring, z0=BOTTOM, z1=0.0, **floor))
    front = _band(w, ends, STAGE)[:4] + [(s, STAGE + bend(s, 0.18)) for s in (w, BEND, -BEND, -w)]
    out.append(dict(part="front_floor", ring=front, z0=BOTTOM, z1=-ROWS * DROP, **floor))
    out += _stage(w, depth) + _seats(w) + _sides(w, depth) + _ceiling(w, depth)
    out += _back_wall(w, spec.get("doors", (5.6, 6.6)), spec.get("window", 4.4))
    return out
