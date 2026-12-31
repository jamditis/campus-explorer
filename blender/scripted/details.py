"""Small outdoor details of the campus core: handrails, planters, equipment boxes, covers, signs on
a post, fire hydrants, vent pipes, street lamps, garden chairs and shelters.

Every builder makes ONE object through `kit.Builder` and returns it; `at` is the point on the
ground, `angle` is degrees anticlockwise from east, the way the thing faces. A plan gives the place
and the size it could measure; the rest of each shape is a plain one of its kind, so the plan marks
the thing `unverified` where no photograph shows it.
"""

import math

import geom
import kit
import letters
import panelrail
import plants
from fixtures import _m, _name, _panel, _post, _resample, _sweep
from furniture import _box, _lathe

RAILS = ("rail_tubes", "rail_pickets", "rail_panels", "rail_beam")  # railings


def _paint(name, colour, rough=0.5, metal=0.3):
    return kit.mat("metal", f"{name}_{colour[1:]}", kit.srgb(colour), rough=rough, metal=metal)


def pipe(b, points, material, bend=0.05, radius=0.021):
    """A round pipe through `points` with rounded corners; a pipe out of one plane goes in parts."""
    pts = [points[0]]
    for a, p, c in zip(points, points[1:], points[2:], strict=False):
        da, dc = math.dist(a, p), math.dist(p, c)
        cut = min(bend, da / 2.2, dc / 2.2)
        q, r = ([p[k] + (e[k] - p[k]) * cut / d for k in range(3)] for e, d in ((a, da), (c, dc)))
        mid = [0.25 * q[k] + 0.5 * p[k] + 0.25 * r[k] for k in range(3)]
        pts += [q, mid, r]
    pts.append(points[-1])
    normal = _plane(pts)
    if normal is not None:
        _sweep(b, pts, radius, normal, material, sides=8)
        return
    for p, q in zip(pts, pts[1:], strict=False):
        b.tube(p, q, radius, material)


def _plane(pts):
    """The normal of the plane that holds the points, or None when there is none."""
    a = pts[0]
    best, size = None, 0
    for p in pts[1:]:
        for q in pts[1:]:
            u, v = ([x - y for x, y in zip(e, a, strict=True)] for e in (p, q))
            n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
            if math.hypot(*n) > size:
                best, size = n, math.hypot(*n)
    if size < 1e-6:
        d = [x - y for x, y in zip(pts[-1], a, strict=True)]
        return (-d[1], d[0], 0) if math.hypot(d[0], d[1]) > 1e-6 else (1, 0, 0)
    off = max(abs(sum(n * (x - y) for n, x, y in zip(best, p, a, strict=True))) / size for p in pts)
    return best if off < 0.004 else None


def bar(b, p, q, side, thick, material):
    """A square bar from `p` to `q` without end faces, which stand in the frame; `side` is the
    level direction across the rail."""
    d = [y - x for x, y in zip(p, q, strict=True)]
    n = math.hypot(*d)
    up = [(side[1] * d[2]) / n, (-side[0] * d[2]) / n, (side[0] * d[1] - side[1] * d[0]) / n]
    h = thick / 2
    corners = ((-h, -h), (h, -h), (h, h), (-h, h))
    v = [
        tuple(e[k] + (side[k] if k < 2 else 0) * i + up[k] * j for k in range(3))
        for e in (p, q)
        for i, j in corners
    ]
    b.faces(v, [(k, (k + 1) % 4, 4 + (k + 1) % 4, 4 + k) for k in range(4)], material)


def _panels(b, line, zs, height, material):
    """The bays of a panel rail between the posts of `line`, on a wall whose top is at `zs`."""
    for p, q, z0, z1 in zip(line, line[1:], zs, zs[1:], strict=False):
        n = math.dist(p, q)
        side = (q[1] - p[1]) / n, (p[0] - q[0]) / n
        for a, c, thick in panelrail.bay(p, q, z0, z1, height):
            if math.dist(a[:2], c[:2]) < 1e-6:
                _post(b, *a, c[2], thick, math.degrees(math.atan2(-side[0], side[1])), material)
            else:
                bar(b, a, c, side, thick, material)


def _loop(b, end, back, height, material, reach=0.3):
    """The end of a handrail: the pipe runs on level past its last post, turns down and comes back
    to it. `end` is the foot of that post, `back` the point the rail comes from."""
    x, y, z = end
    n = math.hypot(x - back[0], y - back[1])
    out = x + (x - back[0]) / n * reach, y + (y - back[1]) / n * reach
    hi, lo = z + height, z + height - reach
    pipe(b, [(x, y, hi), (*out, hi), (*out, lo), (x, y, lo)], material, bend=0.09)


# a road's guard rail, seen from its end: (out from the post's middle, under the upper edge), metres
BEAM = ((0.11, 0.0), (0.17, 0.05), (0.17, 0.09), (0.09, 0.13), (0.09, 0.18), (0.17, 0.22),
        (0.17, 0.26), (0.11, 0.31))  # fmt: skip


def _guard_rail(b, line, zs, height, material):
    """A road's guard rail: a pressed steel beam `BEAM` whose upper edge runs `height` over the
    ground, on the left of `line`, on posts that stand on it."""
    n, rows = len(line), []
    for i, ((x, y), z) in enumerate(zip(line, zs, strict=True)):
        p, q = line[max(i - 1, 0)], line[min(i + 1, n - 1)]
        d = math.dist(p, q)
        side = (p[1] - q[1]) / d, (q[0] - p[0]) / d
        rows += [(x + side[0] * o, y + side[1] * o, z + height - low) for o, low in BEAM]
        head = math.degrees(math.atan2(-side[0], side[1]))
        _post(b, x, y, z - 0.05, z + height - 0.03, 0.13, head, material)
    k = len(BEAM)
    out = [(i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j)
           for i in range(n - 1) for j in range(k - 1)]  # fmt: skip
    b.faces(rows, out, material)
    b.faces([(x, y, z) for x, y, z in rows], [f[::-1] for f in out], material)  # its back


def rail(name, path, height=1.0, *, ground=None, kind="rail_tubes", colour=None, foot=None,
         middle=True, loops=False, unverified=True):  # fmt: skip
    """A railing along a dense polyline [(x, y), ...], its top rail `height` above the ground under
    it, or above `foot` (NAVD88 metres: a number, or several spread along the path: the top of a
    wall, the slope of a stair). `rail_tubes`: a handrail of round tubes, top and middle rail (or
    without the `middle` one, and with `loops` where its ends turn down and back to the posts),
    grey steel; `rail_pickets`: square posts, two rails and upright pickets (one see-through panel
    per span), black; `rail_panels`: the Kasser Theater's, see panelrail.py, maroon; `rail_beam`: a
    road's guard rail of pressed steel, its beam on the left of the path."""
    g = ground or (lambda x, y: 0.0)
    pickets, panels = kind == "rail_pickets", kind == "rail_panels"
    hexc = colour or {"rail_pickets": "#1e1f21", "rail_panels": "#7a3c42"}.get(kind, "#b4b7ba")
    m = _paint("rail", hexc, rough=0.45, metal=0.5)
    pts = _resample(path, panelrail.SPAN if panels else 1.8)
    line = [(p.x, p.y) for p in pts]
    zs = [g(x, y) for x, y in line] if foot is None else geom.graded(line, foot)
    b = kit.Builder(_name(name, unverified))
    if kind == "rail_beam":
        _guard_rail(b, line, zs, height, m)
        return b.finish(weld=0, recalc=False)
    closed = len(line) > 2 and math.dist(line[0], line[-1]) < 1e-6
    for i, ((x, y), z) in enumerate(zip(line, zs, strict=True)):
        if closed and i == len(line) - 1:
            break  # the first post stands here
        if pickets or panels:
            j = min(i, len(line) - 2)
            head = math.atan2(line[j + 1][1] - line[j][1], line[j + 1][0] - line[j][0])
            size, top = (0.05, 0.03) if pickets else (panelrail.POST, -0.01)
            _post(b, x, y, z - 0.05, z + height + top, size, math.degrees(head), m)
        else:
            b.tube((x, y, z - 0.05), (x, y, z + height - 0.01), 0.021, m, sides=6)
    if panels:
        _panels(b, line, zs, height, m)
        return b.finish()
    if loops:
        for end, back, z in ((line[0], line[1], zs[0]), (line[-1], line[-2], zs[-1])):
            _loop(b, (*end, z), back, height, m)
    infill = None
    if pickets:
        infill = kit.mat(
            "metal", f"pickets_{hexc[1:]}", kit.srgb(hexc), rough=0.5, metal=0.4, alpha=0.4
        )
    for i in range(len(line) - 1):
        (x0, y0), (x1, y1), z0, z1 = line[i], line[i + 1], zs[i], zs[i + 1]
        levels = (height, 0.12) if pickets else (height, height / 2) if middle else (height,)
        for h in levels:
            p, q = (x0, y0, z0 + h), (x1, y1, z1 + h)
            if pickets:
                b.beam(p, q, 0.04, 0.03, m)
            else:
                b.tube(p, q, 0.021 if h == height else 0.016, m, sides=6, caps=False)
        if infill:
            _panel(b, pts[i], pts[i + 1], z0 + 0.12, z0 + height, z1 + 0.12, z1 + height, infill)
    return b.finish()


def pier(name, path, thickness, top, foot, *, colour="#e9e6de", cap="#d9d6ca", unverified=True):
    """A garden pier on the short line `path`, `thickness` wide, with its crown: a coping band 5 cm
    proud, a block of the pier's own size and a flat pyramid, whose middle height is `top` (photo of
    Cole Hall's south garden, 2026)."""
    (x0, y0), (x1, y1) = path[0], path[-1]
    at, long = ((x0 + x1) / 2, (y0 + y1) / 2, 0.0), math.hypot(x1 - x0, y1 - y0)
    angle = math.degrees(math.atan2(y1 - y0, x1 - x0))
    b, P = kit.Builder(_name(name, unverified)), kit.placer(at, angle)
    body = kit.mat("concrete", f"wall_{colour[1:]}", kit.srgb(colour), rough=0.85)
    stone = kit.mat("concrete", f"coping_{cap[1:]}", kit.srgb(cap), rough=0.85)
    s, u, block = long / 2, thickness / 2, top - 0.055
    _box(b, at, angle, (-s, s), (-u, u), (foot, block - 0.34), body)
    _box(
        b,
        at,
        angle,
        (-s - 0.05, s + 0.05),
        (-u - 0.05, u + 0.05),
        (block - 0.35, block - 0.15),
        stone,
    )
    _box(b, at, angle, (-s, s), (-u, u), (block - 0.151, block), stone)
    rim = [P(-s, -u, block), P(s, -u, block), P(s, u, block), P(-s, u, block)]
    b.faces([*rim, P(0, 0, block + 0.11)], [(i, (i + 1) % 4, 4) for i in range(4)], stone)
    return b.finish(weld=0, recalc=False)


def chain(name, path, height=0.8, *, ground=None, sag=0.16, colour=None, unverified=True):
    """A chain that hangs from post to post: `path` holds the posts' places (other parts of the plan
    stand there), `height` its height at each and `sag` how far it hangs between two."""
    g = ground or (lambda x, y: 0.0)
    hexc = colour or "#1b1c1e"
    m = _paint("chain", hexc, rough=0.5, metal=0.5)
    b, n = kit.Builder(_name(name, unverified)), 8
    for (x0, y0), (x1, y1) in zip(path, path[1:], strict=False):
        z0, z1 = g(x0, y0) + height, g(x1, y1) + height
        line = []
        for i in range(n + 1):
            t = i / n
            low = 4 * sag * t * (1 - t)
            line.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, z0 + (z1 - z0) * t - low))
        _sweep(b, line, 0.014, (y1 - y0, x0 - x1, 0), m, sides=5)
    return b.finish()


def equipment_box(name, at, angle, length=1.2, width=0.7, height=1.3, *, colour="#6d776c",
                  footing=0.1, unverified=True):  # fmt: skip
    """A cabinet or machine in the open (transformer, generator, cooling unit) on a concrete slab:
    `length` across the way it faces, `width` deep, `height` to its top, with two door seams and a
    band of louvres on its front. The slab goes `footing` metres into the ground: more on a slope,
    where it would hang in the air on the low side."""
    b, H = kit.Builder(_name(name, unverified)), height
    body, dark = _paint("box", colour, rough=0.6), _m("housing")
    d, half = width / 2, length / 2
    _box(b, at, angle, (-d - 0.1, d + 0.1), (-half - 0.1, half + 0.1), (-footing, 0.08),
         _m("footing"))  # fmt: skip
    _box(b, at, angle, (-d, d), (-half, half), (0.07, H - 0.03), body)
    _box(b, at, angle, (-d - 0.02, d + 0.02), (-half - 0.02, half + 0.02), (H - 0.04, H), body)
    n = max(1, round(length / 0.9))
    for k in range(1, n):  # door seams
        v = -half + length * k / n
        _box(b, at, angle, (d - 0.01, d + 0.004), (v - 0.008, v + 0.008), (0.14, H - 0.1), dark)
    rows = max(2, min(6, int(H / 0.25)))
    for k in range(rows):
        w = H - 0.16 - 0.07 * k
        _box(b, at, angle, (d - 0.01, d + 0.006), (-half + 0.12, half - 0.12), (w - 0.03, w), dark)
    return b.finish(weld=0, recalc=False)


def cover(name, at, angle, length=0.7, *, width=None, colour="#57504a", unverified=True):
    """A flat iron cover or grate, 12 mm over the ground: round, `length` across; or, with a
    `width`, a plate of that width."""
    b, m = kit.Builder(_name(name, unverified)), _paint("cover", colour, rough=0.75)
    if width is None:
        r = length / 2
        _lathe(b, at, ((r, -0.05), (r, 0.012), (0.0, 0.012)), m, sides=20, smooth=False)
    else:
        _box(b, at, angle, (-length / 2, length / 2), (-width / 2, width / 2), (-0.05, 0.012), m)
    return b.finish(weld=0, recalc=False)


def lettering(name, p, ground):
    """The plan point `p` of this kind: a line of `text` set flat in the paving, `height` metres
    high, a hair over the finished `ground` (letters.py)."""
    b = kit.Builder(_name(name, bool(p.get("unverified"))))
    colour = p.get("colour", "#33322f")
    m = kit.mat("paint", f"inlay_{colour[1:]}", kit.srgb(colour), rough=0.7)
    put = letters.placer(p["at"], p.get("angle", 0.0), p.get("radius"))
    for ring in letters.pieces(p["text"], p["height"], p.get("places")):
        flat = [put(x, y) for x, y in ring]
        b.faces([(x, y, ground(x, y) + 0.005) for x, y in flat], [(0, 1, 2, 3)], m)
    return b.finish(weld=0, recalc=False)


def post_sign(name, at, angle, width=0.3, board=0.45, height=2.3, *, colour="#f1f1ee", word=None,
              back=False, band=None, lines=None, ink=None, disc=None, unverified=True):  # fmt: skip
    """A small sign (a parking rule, a crossing) on one square grey post: the plate is `width` wide
    and `board` high, its top at `height`, and faces `angle`. Two bars stand for its lettering.
    With a `word` the plate has eight sides and the white word across it (a stop sign); with `back`
    its back is bare metal like the post, for a sign that people see from behind. `lines` of
    [text, height] stand on the plate instead of the bars, white or in the colour `ink`, spread over
    it under a `band` of another colour along its top. A `disc` of its own colour fills the plate
    behind two lines, with a white bar between them (no entry)."""
    b, H = kit.Builder(_name(name, unverified)), height
    plate = kit.mat("sign", f"plate_{colour[1:]}", kit.srgb(colour), rough=0.45)
    _box(b, at, angle, (-0.025, 0.025), (-0.025, 0.025), (-0.05, H - 0.04), _m("galv"))
    if word:
        P, white = kit.placer(at, angle), _m("xbuck")
        mid, turn = H - board / 2, [math.pi * (2 * i + 1) / 8 for i in range(8)]
        for x, r, m in ((0.024, 1.0, white), (0.0245, 0.94, plate)):  # a white rim round the red
            r *= board / 2 / math.cos(math.pi / 8)
            ring = [(r * math.cos(a), mid + r * math.sin(a)) for a in turn]
            v = [P(u, s, z) for u in (x, x + 0.004) for s, z in ring]
            sides = [(i, (i + 1) % 8, 8 + (i + 1) % 8, 8 + i) for i in range(8)]
            b.faces(v, [tuple(range(8, 16)), tuple(range(7, -1, -1)), *sides], m)
        if back:
            r = board / 2 / math.cos(math.pi / 8)
            v = [P(0.0235, r * math.cos(a), mid + r * math.sin(a)) for a in turn]
            b.faces(v, [tuple(range(7, -1, -1))], _m("galv"))
        high = board / 3
        for piece in letters.pieces(word, high):  # the reader in front has the word's start left
            v = [P(0.031, x * 0.72, mid - high / 2 + y) for x, y in piece]
            b.faces(v, [(0, 1, 2, 3)], white)
        return b.finish(weld=0, recalc=False)
    _box(b, at, angle, (0.022, 0.032), (-width / 2, width / 2), (H - board, H), plate)
    if band:
        strip = kit.mat("sign", f"plate_{band[1:]}", kit.srgb(band), rough=0.45)
        _box(b, at, angle, (0.021, 0.033), (-width / 2, width / 2), (H - 0.18 * board, H), strip)
    if lines:
        P, top = kit.placer(at, angle), H - (0.18 * board if band else 0)
        paint, front = _m("xbuck"), 0.0335
        if ink:
            paint = kit.mat("sign", f"ink_{ink[1:]}", kit.srgb(ink), rough=0.45)
        if disc:
            red, front, mid = kit.srgb(disc), 0.037, H - board / 2
            red = kit.mat("sign", f"plate_{disc[1:]}", red, rough=0.45)
            turn = [2 * math.pi * i / 24 for i in range(24)]
            ring = [
                P(0.034, 0.46 * width * math.cos(a), mid + 0.46 * width * math.sin(a)) for a in turn
            ]
            b.faces(ring, [tuple(range(24))], red)
            across = (-0.36 * width, 0.36 * width)
            _box(
                b,
                at,
                angle,
                (0.033, 0.0365),
                across,
                (mid - 0.06 * width, mid + 0.06 * width),
                paint,
            )
        gap = (top - (H - board) - sum(high for _, high in lines)) / (len(lines) + 1)
        for text, high in lines:  # the reader in front has the line's start left
            top -= gap + high
            rings = letters.pieces(text, high)
            fit = min(1.0, 0.44 * width / max(x for ring in rings for x, _ in ring))
            for ring in rings:
                b.faces([P(front, x * fit, top + y) for x, y in ring], [(0, 1, 2, 3)], paint)
        return b.finish(weld=0, recalc=False)
    for lo, hi, half in ((0.58, 0.76, 0.36), (0.26, 0.38, 0.3)):
        bar = (H - board + lo * board, H - board + hi * board)
        _box(b, at, angle, (0.03, 0.034), (-half * width, half * width), bar, _m("board"))
    return b.finish(weld=0, recalc=False)


def hall_sign(name, at, angle, width=0.85, board=0.85, clear=0.65, *, words=None, band="#7d2f36",
              colour="#cfd2d0", unverified=True):  # fmt: skip
    """The sign of a hall: a panel between two blue-grey posts, its lower edge `clear` above the
    ground, with a maroon band over its upper third; the face looks toward `angle`. White `words`
    stand on the band where a photo shows them, else one bar; grey bars stand for the lines under
    them."""
    b, P, top = kit.Builder(_name(name, unverified)), kit.placer(at, angle), clear + board
    post = kit.mat("metal", "sign_post", kit.srgb("#5d6b73"), rough=0.5, metal=0.3)
    panel = kit.mat("sign", f"plate_{colour[1:]}", kit.srgb(colour), rough=0.45)
    red = kit.mat("sign", f"plate_{band[1:]}", kit.srgb(band), rough=0.45)
    half, split = width / 2 - 0.06, top - 0.3 * board
    for s in (-1, 1):
        across = sorted((s * half, s * width / 2))
        _box(b, at, angle, (-0.03, 0.03), across, (-0.05, top + 0.03), post)
    _box(b, at, angle, (-0.018, 0.018), (-half, half), (clear, split), panel)
    _box(b, at, angle, (-0.021, 0.021), (-half, half), (split, top), red)
    mid, white = (split + top) / 2, _m("xbuck")
    if words:
        high = min(0.09, 0.26 * board)
        wide = max(x for piece in letters.pieces(words, high) for x, _ in piece)
        fit = min(1.0, (half - 0.03) / wide)
        for piece in letters.pieces(words, high):  # the reader in front has the word's start left
            v = [P(0.0225, x * fit, mid - high / 2 + y) for x, y in piece]
            b.faces(v, [(0, 1, 2, 3)], white)
    else:
        bar = (-half * 0.8, half * 0.5), (mid - 0.03, mid + 0.03)
        _box(b, at, angle, (0.02, 0.023), *bar, white)
    for k, end in enumerate((0.7, 0.45, 0.6)):
        z, dark = split - (0.2 + 0.25 * k) * (split - clear), _m("station")
        _box(b, at, angle, (0.017, 0.0195), (-half * 0.8, half * end), (z - 0.02, z + 0.02), dark)
    return b.finish(weld=0, recalc=False)


def planter(name, at, angle, width=0.9, height=0.7, *, colour="#8d8a84", square=False,
            unverified=True):  # fmt: skip
    """A pot with earth in it: round, `width` across its rim, or `square`. `make` sets a plant of
    the plan's `look`, `plant` metres high, on the earth."""
    b = kit.Builder(_name(name, unverified))
    m = kit.mat("concrete", f"planter_{colour[1:]}", kit.srgb(colour), rough=0.85)
    earth = kit.mat("mulch", "planter_earth", kit.srgb("#3a2c22"), rough=1.0)
    k = math.sqrt(2) if square else 1.0
    r, H, sides, turn = width / 2 * k, height, 4 if square else 18, angle + 45 if square else 0.0
    pot = (
        (0.76 * r, -0.05), (0.76 * r, 0.0), (0.94 * r, H - 0.09), (r, H - 0.09), (r, H),
        (0.88 * r, H), (0.88 * r, H - 0.07),
    )  # fmt: skip
    _lathe(b, at, pot, m, sides=sides, turn=turn, smooth=False)
    _lathe(b, at, ((0.885 * r, H - 0.06), (0.0, H - 0.05)), earth, sides=sides, turn=turn)
    return b.finish(weld=0, recalc=False)


def hydrant(name, at, angle, height=0.76, *, colour="#b3261e", unverified=True):
    """A fire hydrant: a flanged barrel with a domed bonnet, a nozzle to each side and the large one
    in front."""
    b, m = kit.Builder(_name(name, unverified)), _paint("hydrant", colour, rough=0.45, metal=0.2)
    k = height / 0.76
    barrel = (
        (0.15, -0.05), (0.15, 0.04), (0.09, 0.05), (0.09, 0.5), (0.13, 0.5), (0.13, 0.54),
        (0.1, 0.55), (0.085, 0.63), (0.04, 0.7), (0.03, 0.705), (0.03, 0.76), (0.0, 0.76),
    )  # fmt: skip
    _lathe(b, at, [(r, h * k) for r, h in barrel], m, sides=12, smooth=False)
    P = kit.placer(at, angle)
    b.tube(P(0, -0.17, 0.4 * k), P(0, 0.17, 0.4 * k), 0.045, m, sides=8)
    b.tube(P(0, 0, 0.36 * k), P(0.18, 0, 0.36 * k), 0.065, m, sides=8)
    return b.finish(weld=0, recalc=False)


def vent_pipe(name, at, angle, height=0.9, *, thick=0.1, bend=True, colour="#e3e4e2",
              unverified=True):  # fmt: skip
    """A pipe out of the ground, `thick` across: with a gooseneck that looks down on the side
    `angle` names, or straight with a cap (`bend` false: a marker post, a valve)."""
    b, m, r = kit.Builder(_name(name, unverified)), _paint("pipe", colour, rough=0.5), thick / 2
    if not bend:
        cap = ((r, -0.05), (r, height - 0.02), (0.8 * r, height), (0.0, height))
        _lathe(b, at, cap, m, sides=10)
        return b.finish(weld=0, recalc=False)
    P, R = kit.placer(at, angle), 1.6 * r
    top = height - R - r  # the bend's centre
    turn = [math.pi * i / 8 for i in range(9)]
    pts = [P(0, 0, -0.05), *(P(R - R * math.cos(a), 0, top + R * math.sin(a)) for a in turn)]
    pts.append(P(2 * R, 0, top - 0.6 * R))
    a = math.radians(angle)
    _sweep(b, pts, r, (-math.sin(a), math.cos(a), 0.0), m, sides=10)
    return b.finish(weld=0, recalc=False)


def street_lamp(name, at, angle, height=6.7, *, arm=2.5, colour="#9ca0a4", footing=0.0,
                unverified=True):  # fmt: skip
    """A street lamp: a round tapered pole with one arm toward `angle` and a flat head at its end,
    the glass on its under side. A `footing` is the height of the concrete foot it stands on."""
    b, P, H = kit.Builder(_name(name, unverified)), kit.placer(at, angle), height
    m = _paint("streetlamp", colour, rough=0.45, metal=0.6)
    b.tube(P(0, 0, -0.05), P(0, 0, H), 0.1, m, sides=10, radius1=0.055)
    if footing:
        k = math.sqrt(0.5)
        foot = ((0.5 * k, -0.1), (0.5 * k, 0.0), (0.38 * k, footing), (0.0, footing))
        _lathe(b, at, foot, _m("footing"), sides=4, turn=angle + 45, smooth=False)
    b.tube(P(0, 0, H - 0.35), P(arm, 0, H - 0.05), 0.035, m, sides=8, radius1=0.028)
    _box(b, at, angle, (arm - 0.12, arm + 0.5), (-0.13, 0.13), (H - 0.1, H), m)
    _box(b, at, angle, (arm, arm + 0.45), (-0.1, 0.1), (H - 0.115, H - 0.09), _m("lamp_lens"))
    return b.finish(weld=0, recalc=False)


def flood_pole(name, at, angle, height=7.8, *, colour="#4a4440", unverified=True):
    """A dark square pole with one flat flood at its head, tilted down toward `angle`, and two small
    ones on a short arm lower down (the lights round the amphitheatre)."""
    b, P, H = kit.Builder(_name(name, unverified)), kit.placer(at, angle), height
    m, lamp = _paint("flood_pole", colour, rough=0.6, metal=0.2), _paint("flood_head", "#1f2022")
    b.tube(P(0, 0, -0.1), P(0, 0, 0.12), 0.24, _m("footing"), sides=12)
    b.box(P(0, 0, H / 2), (0.14, 0.14, H), m, angle=angle)
    b.beam(P(0.02, 0, H + 0.3), P(0.62, 0, H + 0.02), 0.5, 0.08, lamp)
    b.beam(P(0.06, 0, H + 0.21), P(0.58, 0, H - 0.035), 0.42, 0.02, _m("lamp_lens"))
    b.beam(P(0, -0.35, 0.72 * H), P(0, 0.35, 0.72 * H), 0.06, 0.06, m)
    for v in (-0.35, 0.35):
        b.tube(P(-0.05, v, 0.72 * H + 0.08), P(0.22, v, 0.72 * H + 0.03), 0.1, lamp, sides=8)
    return b.finish(weld=0, recalc=False)


def garden_chair(name, at, angle, *, colour="#b5121b", unverified=True):
    """A low garden chair of boards (Adirondack): a sloping seat, a fanned high back, wide arms."""
    b, P = kit.Builder(_name(name, unverified)), kit.placer(at, angle)
    m = kit.mat("wood", f"chair_{colour[1:]}", kit.srgb(colour), rough=0.6)
    for v in (-0.27, 0.27):
        # the seat's rail, which runs down to be the back foot, and the front leg
        b.beam(P(0.38, v, 0.33), P(-0.52, v, 0.0), 0.025, 0.1, m)
        b.beam(P(0.36, 1.08 * v, 0.0), P(0.36, 1.08 * v, 0.55), 0.09, 0.025, m)
        _box(b, at, angle, (-0.42, 0.45), (1.16 * v - 0.065, 1.16 * v + 0.065), (0.55, 0.575), m)
    for i in range(5):
        u = 0.37 - 0.115 * i
        w = 0.385 - 0.37 * (0.37 - u)
        b.beam(P(u, -0.27, w), P(u, 0.27, w), 0.1, 0.02, m)
    for i in range(5):
        v, tall = (i - 2) * 0.105, 1.0 - 0.035 * (i - 2) ** 2
        b.beam(P(-0.14, 0.85 * v, 0.2), P(-0.14 - 0.42 * tall, 1.25 * v, tall), 0.095, 0.02, m)
    b.beam(P(-0.35, -0.31, 0.54), P(-0.35, 0.31, 0.54), 0.03, 0.06, m)
    return b.finish(weld=0, recalc=False)


def shelter(name, at, angle, length=3.6, width=1.5, height=2.5, *, colour="#2a2b2d",
            unverified=True):  # fmt: skip
    """A bus shelter open toward `angle`: dark posts, a flat roof, clear panes at its back and ends,
    a bench along the back."""
    b, H = kit.Builder(_name(name, unverified)), height
    m = _paint("shelter", colour, rough=0.5)
    # filed as metal with a low alpha, as fence fabric is: the viewer draws glass outside a real
    # interior as a solid pane
    pane = kit.mat("metal", "shelter_pane", kit.srgb("#a9bcc0"), rough=0.15, alpha=0.22)
    d, half, n = width / 2, length / 2, max(2, round(length / 1.3))
    for k in range(n + 1):
        v = -half + length * k / n
        _box(b, at, angle, (-d, -d + 0.06), (v - 0.03, v + 0.03), (-0.05, H - 0.1), m)
    for v in (-half, half):
        _box(b, at, angle, (d - 0.36, d - 0.3), (v - 0.03, v + 0.03), (-0.05, H - 0.1), m)
        ends = (min(v, v * 0.995), max(v, v * 0.995))
        _box(b, at, angle, (-d + 0.05, d - 0.35), ends, (0.2, H - 0.25), pane)
    _box(b, at, angle, (-d + 0.025, -d + 0.035), (-half, half), (0.2, H - 0.25), pane)
    _box(b, at, angle, (-d - 0.12, d + 0.12), (-half - 0.12, half + 0.12), (H - 0.12, H), m)
    _box(b, at, angle, (-d + 0.12, -d + 0.5), (-half + 0.4, half - 0.4), (0.42, 0.47), m)
    for v in (-half + 0.6, half - 0.6):
        _box(b, at, angle, (-d + 0.27, -d + 0.33), (v - 0.03, v + 0.03), (-0.05, 0.43), m)
    return b.finish(weld=0, recalc=False)


# point kind of a plan -> its builder and the plan fields it takes
KINDS = {
    "equipment_box": (equipment_box, ("length", "width", "height", "colour", "footing")),
    "cover": (cover, ("length", "width", "colour")),
    "post_sign": (
        post_sign,
        (
            *("width", "board", "height", "colour", "word", "back", "band"),
            *("lines", "ink", "disc"),
        ),
    ),
    "hall_sign": (hall_sign, ("width", "board", "clear", "words", "band", "colour")),
    "planter": (planter, ("width", "height", "colour", "square")),
    "hydrant": (hydrant, ("height", "colour")),
    "vent_pipe": (vent_pipe, ("height", "thick", "bend", "colour")),
    "street_lamp": (street_lamp, ("height", "arm", "colour", "footing")),
    "garden_chair": (garden_chair, ("colour",)),
    "flood_pole": (flood_pole, ("height", "colour")),
    "shelter": (shelter, ("length", "width", "height", "colour")),
}


def make(p, name, at, angle):
    """The objects of the plan point `p`: one, and a second for the plant in a planter."""
    build, fields = KINDS[p["kind"]]
    opt = {k: p[k] for k in fields if k in p}
    out = [build(name, at, angle, unverified=bool(p.get("unverified")), **opt)]
    if p["kind"] == "planter" and ("look" in p or "flower" in p):
        earth = (at[0], at[1], at[2] + p.get("height", 0.7) - 0.06)
        plant = p.get("look", "green"), p.get("plant", 0.6)
        out.append(plants.clump(f"{name}_plant", earth, angle, *plant, flower=p.get("flower")))
    return out
