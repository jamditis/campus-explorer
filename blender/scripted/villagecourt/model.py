"""Parts that the ground round the Village halls has and no other builder makes: its flights of
steps, the guard rail behind the curb of the ring road, the basketball hoop, the round no-entry
signs, and the pool's water, loungers and umbrellas. The shapes are pure geometry
(tests/py/test_villagecourt.py). Sizes are the common ones (UNVERIFIED): the aerial photographs of
2017 show the things and their places, not their measures."""

import math

import court_steps
import geom

try:
    import kit
except ImportError:  # outside Blender: the tests use the pure part
    kit = None

# a W-beam seen from its end: (out from the posts, up from its middle), wound left when one looks
# along the rail, 0.31 m high and 0.08 m deep
W_BEAM = (
    (0.0, -0.155), (0.03, -0.155), (0.085, -0.115), (0.085, -0.055), (0.03, -0.012),
    (0.03, 0.012), (0.085, 0.055), (0.085, 0.115), (0.03, 0.155), (0.0, 0.155),
)  # fmt: skip
RAIL = 0.55  # height of the middle of the beam over the ground


def sweep(path, profile, side):
    """A closed solid: `profile` [(out, up)] carried along `path` [x, y, z], `out` to its right
    (`side` 1) or left (-1). Points and faces, wound outward."""
    n, k = len(path), len(profile)
    lines = [geom.offset([p[:2] for p in path], -side * out) for out, _ in profile]
    verts = [(*lines[j][i], path[i][2] + profile[j][1]) for i in range(n) for j in range(k)]
    faces = [
        (i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j)
        for i in range(n - 1)
        for j in range(k)
    ]
    faces += [tuple(range(k))[::-1], tuple(range((n - 1) * k, n * k))]
    return verts, faces if side < 0 else [f[::-1] for f in faces]


def rail_posts(path, every):
    """Where the posts stand: [x, y, z, angle], evenly, no farther apart than `every`."""
    walked = [0.0]
    for a, b in zip(path, path[1:], strict=False):
        walked.append(walked[-1] + math.dist(a[:2], b[:2]))
    count, out = max(1, math.ceil(walked[-1] / every)), []
    for i in range(count + 1):
        d = min(max(walked[-1] * i / count, 0.1), walked[-1] - 0.1)
        j = next(m for m in range(len(path) - 1) if walked[m + 1] >= d)
        a, b = path[j], path[j + 1]
        t = (d - walked[j]) / (walked[j + 1] - walked[j])
        turn = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        out.append((*(a[c] + (b[c] - a[c]) * t for c in range(3)), turn))
    return out


def lounger():
    """A pool lounger, u from its foot to its head and v across, z from the deck: the lying
    surface as (u, z) from the foot to the top of its raised back, its width and its legs
    (u0, u1, v0, v1, z0, z1)."""
    line = [(-0.95, 0.3), (0.35, 0.33), (0.95, 0.72)]
    legs = [
        (u - 0.02, u + 0.02, v - 0.02, v + 0.02, 0.0, 0.3)
        for u in (-0.75, 0.4)
        for v in (-0.28, 0.28)
    ]
    return line, 0.62, legs


def canopy(radius=1.25, rim=2.05, top=2.6, sides=8):
    """The cloth of an open umbrella: the points of its rim, the tip, and its faces from above."""
    pts = [
        (radius * math.cos(math.tau * i / sides), radius * math.sin(math.tau * i / sides), rim)
        for i in range(sides)
    ]
    return [*pts, (0.0, 0.0, top)], [(i, (i + 1) % sides, sides) for i in range(sides)]


def hoop():
    """A basketball goal on a bent post, u from the post toward the court: the post's middle line
    (u, z), the board (u0, u1, v0, v1, z0, z1) and the rim's middle, radius and height."""
    post = [(0.0, -0.1), (0.0, 2.1), (0.25, 2.75), (0.7, 3.15), (1.15, 3.3)]
    return post, (1.15, 1.2, -0.9, 0.9, 2.9, 3.97), (1.58, 0.23, 3.05)


def curb(line, back, wide=0.15, high=0.15):
    """A curb along `line`, [x, y, z] with z the road's own level, its body on the left of it and
    its hidden foot at the heights `back`: corners and faces, closed at both ends."""
    behind = geom.offset([p[:2] for p in line], wide, False)
    verts = []
    for (x, y, z), (u, v), foot in zip(line, behind, back, strict=True):
        verts += [(x, y, foot), (x, y, z + high), (u, v, z + high), (u, v, foot)]
    faces = [(0, 1, 2, 3)]
    for a in range(0, len(verts) - 4, 4):
        d = a + 4
        faces += [(a + i, d + i, d + i + 1, a + i + 1) for i in range(3)]
    n = len(verts)
    return verts, [*faces, (n - 1, n - 2, n - 3, n - 4)]


def build_flight(plan, name):
    """A flight of concrete steps (court_steps.faces) between two levels, each given by three points
    [x, y, z] of the ground at its edge. The faces keep the way they are wound: Blender's own guess
    turned two of these flights inside out."""
    upper, lower = court_steps.Field(plan["upper"]), court_steps.Field(plan["lower"])
    verts, quads, ends = court_steps.faces(plan, upper, lower)
    concrete = kit.mat("concrete", f"steps_{plan['colour'][1:]}", kit.srgb(plan["colour"]), 0.85)
    b = kit.Builder(name)
    b.faces(verts, [*quads, *ends], concrete)
    return [b.finish(weld=0.0, recalc=False)]


def build_guard_rail(plan, name):
    """`path` holds [x, y, z] with z the ground; the beam stands off the posts to the side the
    plan names (`beam`: "left" or "right" of the path)."""
    zinc = kit.mat("metal", "guard_rail", kit.srgb("#a7abad"), 0.45, 0.6)
    side = 1 if plan.get("beam", "right") == "right" else -1
    b = kit.Builder(name)
    b.faces(*sweep([(x, y, z + RAIL) for x, y, z in plan["path"]], W_BEAM, side), zinc)
    for x, y, z, turn in rail_posts(plan["path"], plan["every"]):
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        at = (x - side * 0.08 * s, y + side * 0.08 * c, z + 0.3)  # behind the beam
        b.box(at, (0.1, 0.15, 0.8), zinc, angle=turn)
    return [b.finish(weld=0.0, recalc=False)]


def build_court_things(plan, name):
    """`loungers` [x, y, z, angle of the head], `umbrellas` [x, y, z, "#rrggbb"], `posts` [x, y, z],
    `hoops` [x, y, z, angle toward the court], a `curb` (see there: ground.curbs sets one on the
    smoothed scan, which stands up to 0.25 m over this area's road) and `no_entry` signs [x, y, z,
    angle they face] of one plan part, and `pool`, a sheet of clear water: its `ring`, its `level`
    and the white `edges` of the steps in it. Each is an object of its own."""
    grey = kit.mat("metal", "lounger_frame", kit.srgb("#3a3d40"), 0.5, 0.4)
    white = kit.mat("paint", "goal_white", kit.srgb("#e6e6e2"), 0.5)
    out = []
    if plan.get("pool"):
        # not the build's "water", which is a pond's: dark, with nothing to see through it
        b = kit.Builder(name)
        ring, z = plan["pool"]["ring"], plan["pool"]["level"]
        aqua = kit.mat("paint", "pool_water", kit.srgb("#7fd0d4"), 0.12)
        face = list(range(len(ring)))
        area = geom.area(ring)
        b.faces([(x, y, z) for x, y in ring], [face if area > 0 else face[::-1]], aqua)
        # the white edges of the steps, seen through the water in the photographs: strips on it
        for strip in plan["pool"].get("edges", ()):
            strip = strip if geom.area(strip) > 0 else strip[::-1]
            b.faces([(x, y, z + 0.006) for x, y in strip], [list(range(len(strip)))], white)
        out.append(b.finish(weld=0.0, recalc=False))
    if plan.get("curb"):
        b = kit.Builder(name)
        concrete = kit.mat("concrete", "curb_concrete", (0.40, 0.39, 0.37), 0.8)
        b.faces(*curb(**plan["curb"]), concrete)
        out.append(b.finish(weld=0.0, recalc=False))
    if plan.get("posts"):
        # plain painted pipes that keep cars off; furniture.bollard is a lit one
        b = kit.Builder(name)
        paint = kit.mat("paint", "guard_post", kit.srgb(plan.get("colour", "#4f6b4a")), 0.6)
        for x, y, z in plan["posts"]:
            b.tube((x, y, z - 0.1), (x, y, z + 1.0), 0.07, paint, sides=10)
        out.append(b.finish(weld=0.0))
    if plan.get("loungers"):
        b = kit.Builder(name)
        cloth = kit.mat("paint", "lounger_cloth", kit.srgb("#6c7276"), 0.8)
        line, wide, legs = lounger()
        for x, y, z, turn in plan["loungers"]:
            place = kit.placer((x, y, z), turn)
            for (u0, z0), (u1, z1) in zip(line, line[1:], strict=False):
                b.beam(place(u0, 0, z0), place(u1, 0, z1), wide, 0.04, cloth)
            for u0, u1, v0, v1, z0, z1 in legs:
                mid = place((u0 + u1) / 2, (v0 + v1) / 2, (z0 + z1) / 2)
                b.box(mid, (u1 - u0, v1 - v0, z1 - z0), grey, angle=turn)
        out.append(b.finish(weld=0.0))
    if plan.get("umbrellas"):
        b = kit.Builder(name)
        verts, faces = canopy()
        for x, y, z, colour in plan["umbrellas"]:
            cloth = kit.mat("paint", f"canopy_{colour[1:]}", kit.srgb(colour), 0.85)
            b.beam((x, y, z), (x, y, z + 2.58), 0.045, 0.045, grey)
            b.beam((x, y, z), (x, y, z + 0.08), 0.5, 0.5, grey)
            b.faces([(x + p[0], y + p[1], z + p[2]) for p in verts], faces, cloth)
            under = [(x + p[0], y + p[1], z + p[2] - 0.012) for p in verts]
            b.faces(under, [f[::-1] for f in faces], cloth)
        out.append(b.finish(weld=0.0, recalc=False))
    if plan.get("no_entry"):
        # red with a white bar, 0.76 m across, its middle 2 m over the ground
        b = kit.Builder(name)
        red = kit.mat("paint", "no_entry_red", kit.srgb("#b8222e"), 0.5)
        for x, y, z, turn in plan["no_entry"]:
            place = kit.placer((x, y, z), turn)
            b.box(place(0, 0, 1.15), (0.05, 0.05, 2.4), grey, angle=turn)
            b.tube(place(0.026, 0, 2.0), place(0.034, 0, 2.0), 0.38, red, sides=24)
            b.box(place(0.036, 0, 2.0), (0.006, 0.56, 0.13), white, angle=turn)
        out.append(b.finish(weld=0.0))
    if plan.get("hoops"):
        b = kit.Builder(name)
        red = kit.mat("paint", "goal_rim", kit.srgb("#c0432a"), 0.5)
        post, board, (rim_u, rim_r, rim_z) = hoop()
        for x, y, z, turn in plan["hoops"]:
            place = kit.placer((x, y, z), turn)
            for (u0, z0), (u1, z1) in zip(post, post[1:], strict=False):
                b.beam(place(u0, 0, z0), place(u1, 0, z1), 0.16, 0.16, white)
            u0, u1, v0, v1, z0, z1 = board
            mid = place((u0 + u1) / 2, 0, (z0 + z1) / 2)
            b.box(mid, (u1 - u0, v1 - v0, z1 - z0), white, angle=turn)
            ring = [
                place(
                    rim_u + rim_r * math.cos(math.tau * i / 12),
                    rim_r * math.sin(math.tau * i / 12),
                    rim_z,
                )
                for i in range(12)
            ]
            for p, q in zip(ring, ring[1:] + ring[:1], strict=True):
                b.beam(p, q, 0.025, 0.025, red)
            b.beam(place(1.2, 0, rim_z), place(rim_u - rim_r, 0, rim_z), 0.1, 0.04, red)
        out.append(b.finish(weld=0.0))
    return out
