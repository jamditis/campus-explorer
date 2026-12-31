"""A boat of the Morris Canal in the car that carried it up an inclined plane, whole or as a model
of itself. After photographs in the Historic American Engineering Record, HAER NJ-29: numbers 86 and
161 (the car: tall timber sides, a floor of planks, iron wheels), 44 and 117 (the boat, on plane 11
east in Bloomfield). The boat is shorter than the real ones (27 m). UNVERIFIED: every size and
colour, the cabin and what lies on the deck."""

import math

import looks

LONG, HALF, DEEP = 11.4, 1.5, 1.85  # metres: the boat's length, half its width, keel to deck
GAUGE = 1.85  # from the middle of the track to a rail
SEAT = 1.02  # from the top of the rails to the boat's bottom

STRAKES = ("#74463a", "#6e4338", "#7a4b3e", "#6b4035", "#754739", "#704538")
OAK, OAK2, DARK = (looks.paint(c, "wood") for c in ("#857866", "#776a59", "#463b31"))
IRON, WORN = looks.paint("#2f2d2b", "metal"), looks.paint("#8d8a85", "metal")
WHITE, GREEN = looks.paint("#d9d5c8", "wood"), looks.paint("#3f5a48", "wood")
COAL, GLASS = looks.paint("#1c1c1e", "gravel"), looks.paint("#23292b")
ROPE = looks.paint("#a48f68", "wood")


def half(y):
    """Half the boat's width so many metres from the stern: square behind, blunt before."""
    if y < 1.1:
        return HALF * (0.7 + 0.3 * math.sqrt(max(0.0, 1 - ((1.1 - y) / 1.1) ** 2)))
    if y > LONG - 2.0:
        return HALF * max(0.06, 1 - ((y - LONG + 2.0) / 2.0) ** 2.6) ** 0.5
    return HALF


def outline(z, grow=0.0):
    """The boat's edge at a height, anticlockwise."""
    k = 0.9 + 0.1 * min(1.0, z / 0.35)
    rake = 0.12 * z / DEEP  # the bow leans forward
    ys = [
        0,
        0.3,
        0.7,
        1.1,
        LONG / 2,
        *(LONG - 2.0 + 2.0 * t for t in (0, 0.3, 0.55, 0.75, 0.9, 0.98)),
    ]
    right = [
        (
            (half(y) + grow) * k,
            y * (1 + rake / LONG) + (grow if y > LONG - 0.5 else -grow if not y else 0),
            z,
        )
        for y in ys
    ]
    return [*right, *((-x, y, w) for x, y, w in reversed(right))]


def boat(s, detail=True):
    """In the frame `s`: x across, y from stern to bow, z from the keel."""
    levels = [0.0, 0.3, 0.6, 0.9, 1.2, 1.5]
    s.loft([outline(0.0), outline(0.3)], looks.paint(STRAKES[0], "wood"))
    for k, (a, b) in enumerate(zip(levels[1:], [*levels[2:], DEEP], strict=True)):
        # each strake stands a little out over the next one, so that its joint throws a shadow
        s.loft([outline(a + 0.012, 0.016), outline(b, 0.004)], looks.paint(STRAKES[k + 1], "wood"))
    for z, tall, mat in ((1.12, 0.12, OAK2), (DEEP - 0.12, 0.17, WHITE)):
        s.loft([outline(z, 0.055), outline(z + tall, 0.055)], mat)
    hold = (-1.0, 1.0, 3.9, 8.7)
    s.box((hold[0], hold[1]), (hold[2], hold[3]), (DEEP, DEEP + 0.12), DARK)
    for x, y in (
        ((-1.08, -1.0), hold[2:]),
        ((1.0, 1.08), hold[2:]),
        ((-1.08, 1.08), (3.82, 3.9)),
        ((-1.08, 1.08), (8.7, 8.78)),
    ):
        s.box(x, y, (DEEP, DEEP + 0.32), OAK)
    heap(s, hold)
    cabin(s, detail)
    for x in (-0.55, 0.55):  # the posts for the lines
        s.box((x - 0.09, x + 0.09), (9.75, 9.93), (DEEP, DEEP + 0.5), OAK2)
        s.box((x - 0.12, x + 0.12), (9.72, 9.96), (DEEP + 0.5, DEEP + 0.55), IRON)
    s.box((-0.7, 0.7), (9.8, 9.88), (DEEP + 0.24, DEEP + 0.34), OAK2)
    if not detail:
        return
    for k in range(4):  # a coiled line on the foredeck
        ring(s, (0.0, 10.35, DEEP + 0.07 + 0.05 * k), 0.26 - 0.015 * k, 0.03, ROPE)
    s.box((-0.03, 0.03), (LONG - 0.05, LONG + 0.18), (0.25, DEEP + 0.3), IRON)  # the stem
    s.box((-0.035, 0.035), (-0.75, -0.05), (0.12, 1.25), OAK2)  # rudder, its post and the tiller
    s.rod((0, -0.09, 0.1), (0, -0.09, DEEP + 0.75), 0.055, IRON)
    s.beam((0, -0.2, DEEP + 0.72), (0, 1.0, DEEP + 0.95), 0.07, 0.09, OAK)
    s.box((-0.02, 0.02), (3.98, 8.6), (DEEP + 0.86, DEEP + 0.9), OAK2)  # a pole over the hold
    for y in (4.0, 8.58):
        s.box((-0.04, 0.04), (y - 0.04, y + 0.04), (DEEP, DEEP + 0.86), OAK2)


def heap(s, hold):
    """Coal, uneven, higher in the middle."""
    x0, x1, y0, y1 = hold
    nx, ny = 8, 16
    z = [
        [
            DEEP
            + 0.14
            + 0.42 * math.sin(math.pi * i / nx) ** 0.7 * math.sin(math.pi * j / ny) ** 0.4
            + 0.09 * math.sin(7.3 * i + 3.1 * j) * math.sin(2.7 * i * j + 1)
            for j in range(ny + 1)
        ]
        for i in range(nx + 1)
    ]
    at = lambda i, j: (x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, z[i][j])  # noqa: E731
    for i in range(nx):
        for j in range(ny):
            a, b, c, d = at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)
            s.face(COAL, a, b, c)
            s.face(COAL, a, c, d)


def cabin(s, detail):
    x, y0, y1, z0, z1 = 1.02, 1.15, 3.35, DEEP, DEEP + 0.85
    s.box((-x, x), (y0, y1), (z0, z1), GREEN)
    arch = [
        (-x - 0.1, 0.0),
        *(
            (-x - 0.1 + (2 * x + 0.2) * k / 6, 0.07 + 0.12 * math.sin(math.pi * k / 6))
            for k in range(7)
        ),
        (x + 0.1, 0.0),
    ]
    s.bar(*([(p, y, z1 + q) for p, q in arch] for y in (y0 - 0.12, y1 + 0.12)), WHITE)
    for way in (-1, 1):
        for y in (1.75, 2.75):
            lo, hi = sorted((way * x, way * (x + 0.02)))
            s.box((lo, hi), (y - 0.27, y + 0.27), (z0 + 0.3, z0 + 0.7), WHITE)
            lo, hi = sorted((way * x, way * (x + 0.03)))
            s.box((lo, hi), (y - 0.21, y - 0.015), (z0 + 0.36, z0 + 0.64), GLASS)
            s.box((lo, hi), (y + 0.015, y + 0.21), (z0 + 0.36, z0 + 0.64), GLASS)
    s.box((-0.34, 0.34), (y0 - 0.03, y0), (z0 + 0.05, z1), OAK2)  # the door
    s.box((-0.36, 0.36), (y0 - 0.1, y0 + 0.75), (z1 + 0.16, z1 + 0.23), OAK2)
    s.rod((0.55, 2.7, z1), (0.55, 2.7, z1 + 0.75), 0.065, IRON)
    if detail:
        s.turned(
            (0.55, 2.7, z1 + 0.78), (0.55, 2.7, z1 + 1), [(0, 0), (0, 0.13), (0.09, 0)], IRON, 10
        )


def ring(s, c, r, thick, mat, n=16, axis=(0, 0, 1)):
    """A round line that closes, lying across `axis` (z or x)."""
    spot = lambda t: (  # noqa: E731
        (c[0] + r * math.cos(t), c[1] + r * math.sin(t), c[2])
        if axis[2]
        else (c[0], c[1] + r * math.cos(t), c[2] + r * math.sin(t))
    )
    for k in range(n):
        s.rod(spot(2 * math.pi * k / n), spot(2 * math.pi * (k + 1) / n), thick, mat, 5)


def car(s, detail=True):
    """In the frame `s`: x across, y uphill, z from the top of the rails. Two trucks, as the boats
    had a joint in their middle."""
    for y0, y1 in ((-0.3, 5.55), (5.85, LONG + 0.4)):
        truck(s, y0, y1, detail)
    for x in (-0.45, 0.45):  # the bars between the two
        s.box((x - 0.05, x + 0.05), (5.5, 5.9), (0.72, 0.8), IRON)


def truck(s, y0, y1, detail):
    top, n = 2.4, 4
    ys = [y0 + 0.14 + (y1 - y0 - 0.28) * k / n for k in range(n + 1)]
    for way in (-1, 1):
        lo, hi = GAUGE - 0.13, GAUGE + 0.13
        x = sorted((way * lo, way * hi))
        s.box(x, (y0, y1), (0.5, 0.82), OAK)
        lean = 0.1 * way  # the sides stand a little apart at the top
        foot, head = way * GAUGE, way * GAUGE + lean
        for y in ys:
            s.beam((foot, y, 0.8), (head, y, top), 0.2, 0.18, OAK2, (0, 1, 0))
        s.box(sorted((head - 0.12, head + 0.12)), (y0 - 0.05, y1 + 0.05), (top, top + 0.2), OAK)
        mid = (foot + head) / 2
        s.box(sorted((mid - 0.06, mid + 0.06)), (y0 + 0.05, y1 - 0.05), (1.6, 1.74), OAK2)
        for k, (a, b) in enumerate(zip(ys, ys[1:], strict=False)):  # braces rise to the middle
            up = k < n / 2
            p, q = (a + 0.08, b - 0.08) if up else (b - 0.08, a + 0.08)
            s.beam((foot, p, 0.86), (head, q, top - 0.02), 0.09, 0.15, OAK, (1, 0, 0))
        if detail:
            for y in ys:
                s.rod(
                    (foot + way * 0.13, y + 0.16, 0.45),
                    (head + way * 0.13, y + 0.16, top + 0.24),
                    0.016,
                    IRON,
                    6,
                )
                s.box(
                    sorted((head + way * 0.08, head + way * 0.18)),
                    (y + 0.09, y + 0.23),
                    (top + 0.2, top + 0.23),
                    IRON,
                )
        for y in (y0 + 0.95, y1 - 0.95):
            c = (way * GAUGE, y, 0.36)
            s.wheel(
                c, (1, 0, 0), 0.36, 0.13, IRON, 0.07, 0.1, 6 if detail else 0, 20 if detail else 12
            )
            for side in (-1, 1):  # flanges on both sides of the rail
                s.turned(
                    (c[0] + side * 0.065, y, 0.36),
                    (c[0] + side * 0.095, y, 0.36),
                    [(0, 0.3), (0, 0.42), (0.03, 0.4), (0.03, 0.3), (0, 0.3)],
                    WORN,
                    20 if detail else 12,
                )
    for y in (y0 + 0.95, y1 - 0.95):
        s.rod((-GAUGE - 0.24, y, 0.36), (GAUGE + 0.24, y, 0.36), 0.05, IRON, 8)
    for y in ys:
        s.box((-GAUGE - 0.3, GAUGE + 0.3), (y - 0.13, y + 0.13), (0.8, SEAT - 0.06), OAK2)
    k, wide = 0, 0.31
    while y0 + 0.04 + (k + 1) * wide < y1:  # the floor
        y = y0 + 0.04 + k * wide
        s.box(
            (-1.62, 1.62),
            (y, y + wide - 0.02),
            (SEAT - 0.06, SEAT - 0.004 * (k % 2)),
            (OAK, OAK2)[k % 3 == 1],
        )
        k += 1
