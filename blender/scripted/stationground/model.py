"""Parts that the ground round the station's deck has and no other builder makes: solid strips
(curbs whose reveal runs out at a crossing, gabion walls), the glazed bus shelter with its rising
roof, the black fence with arched panels beside the track, the screened corner for the bins, and
the stone rings of the basin's outlet. The shapes are pure geometry
(tests/py/test_stationground.py)."""

import math

try:
    import kit
except ImportError:  # outside Blender: the tests use the pure part
    kit = None


def strip(rows, closed=False):
    """A solid along a line: each row is [x, y, z, x, y, z, foot], the top edge of its front, the
    top edge of its back, and the level of its foot, where it is open. Corners and faces, wound
    outward whichever side of the line the back lies on."""
    verts = []
    for ax, ay, az, bx, by, bz, foot in rows:
        verts += [(ax, ay, foot), (ax, ay, az), (bx, by, bz), (bx, by, foot)]
    n = len(rows)
    faces = [
        (4 * i + k, 4 * ((i + 1) % n) + k, 4 * ((i + 1) % n) + k + 1, 4 * i + k + 1)
        for i in range(n if closed else n - 1)
        for k in range(3)
    ]
    if not closed:
        faces += [(0, 1, 2, 3), (4 * n - 1, 4 * n - 2, 4 * n - 3, 4 * n - 4)]
    (ax, ay, _, bx, by, _, _), after = rows[0], rows[1]
    left = (after[0] - ax) * (by - ay) - (after[1] - ay) * (bx - ax) > 0
    return verts, faces if left else [f[::-1] for f in faces]


def arches(length, panel=2.4, high=1.05, rise=0.3, gap=0.115):
    """A run of fence panels, u along it and z up: posts [u], the arc of each panel's top rail
    [(u, z)] and the pickets [(u, top)], which end at the arc."""
    count = max(1, round(length / panel))
    wide, posts, rails, pickets = length / count, [], [], []
    for i in range(count + 1):
        posts.append(i * wide)
    for i in range(count):

        def top(u, i=i):
            return high + rise * math.sin(math.pi * (u / wide - i))

        rails.append([(i * wide + wide * k / 8, top(i * wide + wide * k / 8)) for k in range(9)])
        n = round(wide / gap)
        pickets += [(i * wide + wide * k / n, top(i * wide + wide * k / n)) for k in range(1, n)]
    return posts, rails, pickets


def shelter(length, depth, low, high):
    """The bus shelter in its own frame: u along its back from the middle, v from the back (0) to
    the open front, z from its floor. Its three walls (the back and both ends) and the roof's four
    corners, the eave over the back `low` and the front `high`. A wall has its ends `at`, the
    mullions of its lower and upper windows [distance], and its head [(distance, arch, roof)]: the
    upper windows end at the arch, the white gable at the roof."""
    half, slope = length / 2, (high - low) / (depth + 0.6)

    def roof(v):
        return low + slope * (v + 0.3)

    n, sixth = 12, length / 6
    head = []
    for k in range(n + 1):
        t = length * k / n
        head.append((t, 2.45 + 0.55 * math.sin(math.pi * k / n), roof(0.0) - 0.05))
    lower, upper = [sixth * k for k in range(1, 6)], [sixth * k for k in (1, 2, 4, 5)]
    walls = [{"at": ((-half, 0.0), (half, 0.0)), "lower": lower, "upper": upper, "head": head}]
    rise = roof(depth) - 0.3 - 2.45
    side = []
    for k in range(n + 1):
        q = math.pi / 2 * k / n
        v = depth * (1 - math.cos(q))
        side.append((v, 2.45 + rise * math.sin(q), roof(v) - 0.05))
    for u in (-half, half):
        walls.append(
            {"at": ((u, 0.0), (u, depth)), "lower": [depth / 2], "upper": [], "head": side}
        )
    corners = ((-half - 0.35, -0.3), (half + 0.35, -0.3), (half + 0.35, depth + 0.3))
    top = [(u, v, roof(v)) for u, v in (*corners, (-half - 0.35, depth + 0.3))]
    return walls, top


def sheet(rows, thick):
    """A flat upright piece of a wall: rows [(distance, foot, top), ...] along it. Corners
    (distance, offset to the left, z) and faces, wound outward."""
    verts, h, faces = [], thick / 2, []
    for t, z0, z1 in rows:
        verts += [(t, -h, z0), (t, -h, z1), (t, h, z1), (t, h, z0)]
    for i in range(0, 4 * len(rows) - 4, 4):
        faces += [(i + k, i + 4 + k, i + 4 + (k + 1) % 4, i + (k + 1) % 4) for k in range(4)]
    n = len(verts)
    return verts, [*faces, (0, 1, 2, 3), (n - 1, n - 2, n - 3, n - 4)]


def _paint(name, hexed, rough=0.5, metal=0.0):
    return kit.mat("metal", name, kit.srgb(hexed), rough, metal)


def build_strip(plan, name):
    """`rows` and `closed` of `strip`; `material` "curb", or "stone" in the plan's `colour`."""
    if plan.get("material") == "stone":
        m = kit.mat("stone", f"wall_{plan['colour'][1:]}", kit.srgb(plan["colour"]), 0.95)
    elif plan.get("colour"):
        m = kit.mat("concrete", f"strip_{plan['colour'][1:]}", kit.srgb(plan["colour"]), 0.85)
    else:
        m = kit.mat("concrete", "curb_concrete", (0.40, 0.39, 0.37), 0.8)
    b = kit.Builder(name)
    b.faces(*strip(plan["rows"], plan.get("closed", False)), m)
    return [b.finish(weld=0.0, recalc=False)]


def build_arch_fence(plan, name):
    """`path` holds [x, y, z] of the ground; the panels run from point to point."""
    black = _paint("arch_fence", "#17181a", 0.5, 0.4)
    b = kit.Builder(name)
    for p, q in zip(plan["path"], plan["path"][1:], strict=False):
        run = math.dist(p[:2], q[:2])
        turn = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
        place = kit.placer((p[0], p[1], 0.0), turn)

        def at(u, z, place=place, p=p, q=q, run=run):
            return place(u, 0.0, p[2] + (q[2] - p[2]) * u / run + z)

        posts, rails, pickets = arches(run)
        for u in posts:
            b.beam(at(u, -0.3), at(u, 1.2), 0.06, 0.06, black)
        for rail in rails:
            for (u0, z0), (u1, z1) in zip(rail, rail[1:], strict=False):
                b.beam(at(u0, z0), at(u1, z1), 0.035, 0.03, black)
        for u0, u1 in zip(posts, posts[1:], strict=False):
            b.beam(at(u0, 0.14), at(u1, 0.14), 0.035, 0.03, black)
            b.beam(at(u0, 0.98), at(u1, 0.98), 0.035, 0.03, black)
        for u, top in pickets:
            b.beam(at(u, 0.08), at(u, top), 0.016, 0.016, black)
    return [b.finish(weld=0.0)]


def build_shelter(plan, name):
    """`at` [x, y, z] is the middle of its back, `angle` the way along it, `size` [length, depth];
    its front looks to the left of that way."""
    walls, top = shelter(*plan["size"], *plan["roof"])
    place, (length, depth) = kit.placer(plan["at"], plan["angle"]), plan["size"]
    white, red = _paint("shelter_white", "#d9dad6"), _paint("shelter_roof", plan["colour"], 0.45)
    brown, grey = _paint("shelter_fascia", "#6e3a2c", 0.6), _paint("shelter_lamp", "#8b8d8c", 0.4)
    glass = kit.mat("glass", "shelter_glass", (0.55, 0.66, 0.66), 0.08, alpha=0.28)
    b = kit.Builder(name)
    for wall in walls:
        (u0, v0), (u1, v1) = wall["at"]
        run = math.hypot(u1 - u0, v1 - v0)
        cu, cv = (u1 - u0) / run, (v1 - v0) / run

        def put(rows, thick, material, at=(u0, v0), way=(cu, cv)):
            verts, faces = sheet(rows, thick)
            spots = [
                place(at[0] + way[0] * t - way[1] * w, at[1] + way[1] * t + way[0] * w, z)
                for t, w, z in verts
            ]
            b.faces(spots, faces, material)

        put([(0, -0.1, 0.55), (run, -0.1, 0.55)], 0.1, white)
        put([(0, 1.85, 2.25), (run, 1.85, 2.25)], 0.1, white)
        put([(t, arch, roof) for t, arch, roof in wall["head"]], 0.1, white)
        put([(0, 0.55, 1.85), (run, 0.55, 1.85)], 0.02, glass)
        put([(t, 2.25, arch) for t, arch, _ in wall["head"]], 0.02, glass)
        arc = [(t, arch) for t, arch, _ in wall["head"]]
        for t in (0.04, *wall["lower"], run - 0.04):
            put([(t - 0.035, 0.55, 1.85), (t + 0.035, 0.55, 1.85)], 0.08, white)
        for t in wall["upper"]:
            z = max(arch for d, arch in arc if abs(d - t) < 0.3) + 0.01
            put([(t - 0.035, 2.25, z), (t + 0.035, 2.25, z)], 0.08, white)
    half, slope = length / 2, (top[2][2] - top[1][2]) / (depth + 0.6)

    def roof(v):
        return top[0][2] + slope * (v + 0.3)

    for u in (-half, half):
        for v in (0.0, depth):
            b.beam(place(u, v, -0.2), place(u, v, roof(v) - 0.06), 0.13, 0.13, white)
    for i in range(5):  # the joists under the roof, along the shelter
        v = depth * (i + 0.5) / 5
        b.beam(place(-half, v, roof(v) - 0.13), place(half, v, roof(v) - 0.13), 0.07, 0.14, white)
    for u in (-half / 3, half / 3):  # two dome lamps
        v = depth * 0.6
        b.tube(place(u, v, roof(v) - 0.2), place(u, v, roof(v) - 0.4), 0.03, grey, 8)
        b.tube(place(u, v, roof(v) - 0.58), place(u, v, roof(v) - 0.4), 0.17, grey, 16, 0.07)
    under = [place(u, v, z - 0.05) for u, v, z in top]
    over = [place(u, v, z + 0.03) for u, v, z in top]
    b.faces(over, [(0, 1, 2, 3)], red)
    b.faces(under, [(3, 2, 1, 0)], white)
    low = [place(u, v, z - 0.36) for u, v, z in top]
    b.faces(
        [*low, *over],
        [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)],
        brown,
    )
    # the standing seams of the sheet, every 0.45 m from eave to eave
    (u0, v0, z0), (_, v1, z1) = top[0], top[3]
    n = round((top[1][0] - u0) / 0.45)
    for i in range(n + 1):
        u = u0 + (top[1][0] - u0) * i / n
        b.beam(place(u, v0, z0 + 0.045), place(u, v1, z1 + 0.045), 0.025, 0.03, red)
    return [b.finish(weld=0.0, recalc=False)]


def build_screens(plan, name):
    """Tall dark screens round the bins: `walls` [[x, y], [x, y], foot, top] of panels between
    posts."""
    skin, post = _paint("bin_screen", plan["colour"], 0.75), _paint("bin_posts", "#1d1e1f", 0.6)
    b = kit.Builder(name)
    for p, q, foot, top in plan["walls"]:
        b.beam((*p, (foot + top) / 2), (*q, (foot + top) / 2), 0.05, top - foot, skin)
        n = max(1, round(math.dist(p, q) / 2.4))
        for i in range(n + 1):
            x, y = (p[k] + (q[k] - p[k]) * i / n for k in (0, 1))
            b.beam((x, y, foot - 0.3), (x, y, top + 0.05), 0.09, 0.09, post)
    return [b.finish(weld=0.0)]


def build_station_things(plan, name):
    """Of one plan part: `rings`, the round steps of the basin's outlet [x, y, foot, [[radius,
    top], ...]]; `posts`, yellow steel posts [x, y, z]."""
    out = []
    if plan.get("rings"):
        b, stone = kit.Builder(name), kit.mat("stone", "outlet", kit.srgb("#b4b1a8"), 0.95)
        dark = kit.mat("stone", "outlet_dark", kit.srgb("#77746d"), 0.95)
        for x, y, foot, steps in plan["rings"]:
            for i, (r, top) in enumerate(steps):
                b.tube((x, y, foot), (x, y, top), r, dark if i % 2 else stone, 20)
        out.append(b.finish(weld=0.0))
    if plan.get("posts"):
        b, paint = kit.Builder(name), kit.mat("paint", "yellow_post", kit.srgb("#e0b21f"), 0.55)
        for x, y, z in plan["posts"]:
            b.tube((x, y, z - 0.2), (x, y, z + 1.0), 0.075, paint, 12)
            b.tube((x, y, z + 1.0), (x, y, z + 1.04), 0.075, paint, 12, 0.03)
        out.append(b.finish(weld=0.0))
    return out
