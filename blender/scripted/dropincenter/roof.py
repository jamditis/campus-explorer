"""The brown shingle roof of the Drop-In Center: one ridge, courses of shingles that step down to
red eave boards, red boards along the verges, and the small hood on the east side.

Pure; a part is (label, [(material key, faces), ...], rods).
"""

from facade.mass import extruded


def top(plan, u, east):
    """The roof's height over a place across the cottage."""
    (u0, z0), k = plan["ridge"], plan["slope"]
    return z0 - k * ((u - u0) if east else (u0 - u))


def courses(plan, eave, east):
    """The upper outline of one slope from the ridge to the eave, (u, z): each course of shingles
    lies on the next one and ends `butt` over it."""
    way, (u0, z0) = (1 if east else -1), plan["ridge"]
    long, step = abs(eave - u0), plan["course"] / (1 + plan["slope"] ** 2) ** 0.5
    n = round(long / step)
    out = [(u0, z0)]
    for i in range(1, n + 1):
        u = u0 + way * long * i / n
        z = top(plan, u, east)
        out.append((u, z))
        if i < n:
            out.append((u, z - plan["butt"]))
    return out


def slab(plan, half, s, east):
    """One slope as a closed solid: courses above, boards below, a level soffit to the wall."""
    eave, low = half["eave"], half["z"][0] + 0.012
    way = 1 if east else -1
    upper = courses(plan, eave, east)
    edge = upper[-1][1] - 0.045
    wall = plan["wall"][1 if east else 0]
    board = half["board"] - way * 0.02
    u0, z0 = plan["ridge"]
    deep = plan["thick"]
    ring = [*upper, (eave, edge), (board, edge), (board, low), (wall, low),
            (wall, top(plan, wall, east) - deep), (u0, z0 - deep)]  # fmt: skip
    if not east:
        sides, ends = extruded(ring, s)
    else:
        sides, ends = extruded(ring[::-1], s)
    n = len(ring)
    under = {(board, low), (wall, low), (wall, top(plan, wall, east) - deep), (board, edge)}
    out = {"shingle": [], "red": []}
    for face in sides:
        ends_ = {(p[1], p[2]) for p in face}
        out["red" if len(ends_ & under) == 2 else "shingle"].append(face)
    out["red" if east else "shingle"] += ends  # in the west the shingles reach over the board
    assert len(sides) == n
    return out


def bar(section, s):
    sides, ends = extruded(section, s)
    return [*sides, *ends]


def boards(plan):
    """The red boards at the eaves, and the one that closes the deep eave toward the chimney."""
    out, t = [], plan["board"]
    for half in plan["west"]:
        u, (z0, z1) = half["board"], half["z"]
        out += bar([(u, z0), (u + t, z0), (u + t, z1), (u, z1)], half["ends"])
        out += bar(
            [
                (u + t, z0 - 0.025),
                (u + t + 0.03, z0 - 0.025),
                (u + t + 0.03, z0 + 0.03),
                (u + t, z0 + 0.03),
            ],
            (half["ends"][0] + 0.05, half["ends"][1] - 0.02),
        )
    e = plan["east"]
    u, (z0, z1) = e["board"], e["z"]
    out += bar([(u - t, z0), (u, z0), (u, z1), (u - t, z1)], e["ends"])
    deep = plan["west"][1]
    for s in (deep["panel"], deep["s"][1] - 0.11):
        u, z = deep["board"] + t + 0.016, deep["z"]
        inner = 0.0
        roof = top(plan, inner, False) - 0.05
        low = z[0] - 0.04
        ring = [(u, low), (inner, low), (inner, roof), (u, top(plan, u, False) - 0.05)]
        out += bar(ring, (s, s + 0.03))
    return out


def patch(plan):
    """The darker shingles on the west slope before the north chimney."""
    v = plan["patch"]
    ring = [
        (u, top(plan, u, False) + z)
        for u, z in zip((*v["u"], *v["u"][::-1]), (-0.03, -0.03, v["out"], v["out"]), strict=True)
    ]
    return bar(ring, v["s"])


def verges(plan):
    """The boards along the four sloping edges of the gables."""
    v, out = plan["verge"], []
    u0, z0 = plan["ridge"]
    ends = [(v["west"], half["board"] + 0.036, False) for half in plan["west"]]
    ends += [(v["s"], plan["east"]["board"], True)] * 2
    for i, (places, end, east) in enumerate(ends):
        s = places[i % 2]
        span = (s - v["thick"], s + 0.017) if s < 0 else (s - 0.017, s + v["thick"])
        z = top(plan, end, east)
        ring = [
            (u0, z0 - 0.02),
            (end, z - 0.02),
            (end, z - 0.02 - v["high"]),
            (u0, z0 - 0.02 - v["high"]),
        ]
        out += bar(ring if not east else ring[::-1], span)
    return out


def hood(plan):
    """The gabled hood on the east side: two slopes, a white gable and red brackets."""
    v = plan["hood"]
    (s0, z0), k, h, (u0, u1), t = v["ridge"], v["slope"], v["half"], v["u"], v["thick"]

    def across(section, u):  # a ring of (s, z), anticlockwise as seen from the east
        near, far = ([(s, x, z) for s, z in section] for x in u)
        n = len(section)
        rim = [[near[i], near[i - 1], far[i - 1], far[i]] for i in range(n)]
        return [*rim, near, far[::-1]]

    low = z0 - k * h
    roof = [
        (s0 - h, low - t),
        (s0, z0 - t),
        (s0 + h, low - t),
        (s0 + h, low),
        (s0, z0),
        (s0 - h, low),
    ]
    g, lv = v["gable"], v["level"]
    w = (z0 - t - lv) / k + 0.03
    out = {
        "shingle": across(roof, (u0, u1)),
        "white": across([(s0 - w, lv), (s0 + w, lv), (s0, z0 - t + 0.02)], g),
    }
    out["red"] = []
    foot, reach, half = v["bracket"]
    for s in v["brackets"]:
        ring = [
            (7.47, foot),
            (7.55, foot),
            (7.55 + reach, lv - 0.08),
            (7.55 + reach, lv + 0.01),
            (7.47, lv + 0.01),
        ]
        out["red"] += bar(ring, (s - half / 2, s + half / 2))
    out["red"] += across(
        [
            (s0 - h + 0.1, lv - 0.12),
            (s0 + h - 0.1, lv - 0.12),
            (s0 + h - 0.1, lv + 0.02),
            (s0 - h + 0.1, lv + 0.02),
        ],
        (8.42, 8.54),
    )
    return out


def parts(plan):
    made = {"shingle": [], "red": [*boards(plan), *verges(plan)], "patch": patch(plan)}
    halves = [(h, h["s"], False) for h in plan["west"]] + [(plan["east"], plan["east"]["s"], True)]
    for half, s, east in halves:
        for key, faces in slab(plan, half, s, east).items():
            made[key] += faces
    return [("", list(made.items()), []), ("_east_hood_UNVERIFIED", list(hood(plan).items()), [])]
