"""The three cupolas on the ridge of Cole Hall: a shingled foot, a wooden stage, an open belfry
with four arches and a copper dome. The middle one has a tall open storey between.

Pure. A cupola is drawn round its own axis from the measured numbers in towers.json and set in
place by towers.py. One side or corner is drawn at the south, `b` to the right as seen from
outside and `o` out from the axis, and turned; faces are rings of (s, u, z) that look out.
"""

import math

from facade import blocks, lowroof, patchwork
from facade.lines import Line

from .belvedere import box, square, turned

R2 = math.sqrt(2)
FLAT = ((0, -0.1), (1, -0.02), (1, 0.03), (0, 0.06))  # a strip on the tiles: (edge, height)


def octagon(half, corner):
    """A square whose corners are cut off: its flat sides are twice `corner` long."""
    h, c = half, corner
    return [(-c, -h), (c, -h), (h, -c), (h, c), (c, h), (-c, h), (-h, c), (-h, -c)]


def star(side, front, wide):
    """The outline of an eave that juts out over the belfry's corners, `front` from the axis."""
    x = side - wide * R2
    a, b = (front - wide) / R2, (front + wide) / R2
    quarter = [(-x, -side), (x, -side), (a, -b), (b, -a)]
    return [p[:2] for ring in turned([[(*p, 0) for p in quarter]]) for p in ring]


def solid(rows):
    """What stands between outlines at rising heights, [(outline, z), ...]."""
    return lowroof.tube([[(*p, z) for p in ring[::-1]] for ring, z in rows])


def _cove(tall, out):
    """The section of a moulding, a fillet over a cove, as (out, height under its top)."""
    lip, turn = 0.25 * tall, [math.radians(45 * i) for i in range(3)]
    cove = [
        (0.01 + (out - 0.01) * (1 - math.cos(t)), (tall - lip) * math.sin(t) - tall) for t in turn
    ]
    return [(-0.03, -tall), *cove, (out, 0), (-0.03, 0.004)]


def _outline(v, half=None):
    h = v["half"] if half is None else half
    return octagon(h, h - v["cut"]) if v.get("cut") else square(h)


def _panels(half, reach, z, panels, thick, d=0.018):
    """A board of width 2 `reach` on the south side with sunk panels [(b0, b1, z0, z1), ...]."""
    holes = [patchwork.box(*p) for p in panels]
    face = patchwork.around(patchwork.box(-reach, reach, *z), holes)
    pieces = [patchwork.Piece(r, 0, "red") for r in face]
    pieces += [patchwork.Piece(r, d, "red") for r in holes]
    return patchwork.skin(Line((0, -half), 0), pieces, thick, "red")["red"]


def _foot(v):
    """The flaring foot with its courses of shingles, the metal on its edges, the deck."""
    (h0, z0), (h1, z1), n = v["low"], v["high"], v["courses"]
    rows = []
    for i in range(n):
        for f, out in ((i, 0.012), (i + 1, 0.0)):
            h = h0 + (h1 - h0) * f / n + out
            rows.append((_outline(v, h), z0 + (z1 - z0) * f / n - (0 if out else 0.002)))
    made, metal = {"shingle": solid(rows)}, []
    for k in range(len(rows[0][0])):
        strip = []
        for h, z in ((h0, z0), (h1, z1)):
            ring = _outline(v, h)
            p, left, right = ring[k], ring[k - 1], ring[(k + 1) % len(ring)]
            e, f = (_toward(p, q) for q in (left, right))
            m = _toward((0, 0), p)
            w, near = v["edge"], []
            for d, o in (
                (e, 0.03),
                ((0, 0), 0.05),
                (f, 0.03),
                (f, -0.03),
                ((0, 0), -0.05),
                (e, -0.03),
            ):
                near.append((p[0] + d[0] * w + o * m[0], p[1] + d[1] * w + o * m[1], z))
            strip.append(near[::-1])
        metal += lowroof.tube(strip)
    ring = _outline(v, v["moulding"]["half"])
    made["red"] = blocks.loop(ring, [tuple(p) for p in v["moulding"]["profile"]])
    d = v["deck"]
    made["zinc"] = metal + solid([(_outline(v, d["half"]), z) for z in d["z"]])
    for side in v.get("flashing", []):
        made["zinc"] += _flashing(v, side)
    return made


def _toward(p, q):
    n = math.dist(p, q)
    return (q[0] - p[0]) / n, (q[1] - p[1]) / n


def _flashing(v, f):
    """The strip of metal that lies on the tiles along the foot's lower side and up both corners."""
    o, z, w, fall = f["o"], f["z"], f["wide"], f["fall"]
    ring = [(-0.05, z - 0.1), (w, z - w * fall), (w, z - w * fall + 0.03), (-0.05, z + 0.05)]
    b = o - v["cut"] + 0.06
    made = blocks.strip([(-b, -o), (b, -o)], ring)
    (h0, z0), (h1, z1) = v["low"], v["high"]

    def roof(u):
        return z + (u + o) * fall

    low, high = z0, z1  # where the corner's upper edge comes out of the roof
    for _ in range(30):
        mid = (low + high) / 2
        h = h0 + (h1 - h0) * (mid - z0) / (z1 - z0)
        low, high = (mid, high) if mid < roof(v["cut"] - h) else (low, mid)
    k = w / math.sqrt(2)
    rings = []
    for x, y in ((o - v["cut"], -o), (h, v["cut"] - h)):
        spots = [(x - 0.04, y + 0.04), (x + k, y - k)]
        rings.append([(*spots[i], roof(spots[i][1]) + t) for i, t in FLAT])
    corner = lowroof.tube(rings)
    made += corner + [[(-x, y, z) for x, y, z in reversed(r)] for r in corner]
    return turned(made, f["sides"])


def _finial(profile, at, z, key, sides=7):
    skin, ends = blocks.turned(at, [(r, z + h) for r, h in profile], sides)
    return {"round " + key: skin, key: ends}


def _merge(*groups):
    out = {}
    for group in groups:
        for key, faces in group.items():
            out.setdefault(key, []).extend(faces)
    return out


def _parapet(v):
    """The low panelled wall of a small cupola with a finial on each of its twelve posts."""
    h, c, (z0, z1), t = v["half"], v["half"] - v["cut"], v["z"], 0.14
    made = {"red": [], "zinc": []}
    e, m = 0.09, v["post"] / 2
    spans = [(-c + 2 * m, -m), (m, c - 2 * m)]
    low, high = z0 + v["plinth"], z1 - 0.1
    side = _panels(h, c, (z0, z1), [(a + e, b - e, low + 0.05, high) for a, b in spans], t)
    for b in (-c + m, 0, c - m):
        panel = [(-m + e, m - e, low + 0.05, high)]
        post = _panels(h + v["proud"], m, (z0 + 0.01, z1), panel, 0.1, 0.012)
        side += [[(x + b, y, z) for x, y, z in r] for r in post]
        p = h + v["proud"]
        side += box((b - m - 0.03, b + m + 0.03), (p - 0.05, p + 0.035), (z0 - 0.02, low))
        made["zinc"] += turned(
            box((b - m - 0.06, b + m + 0.06), (p - 0.2, p + 0.075), (z1 + 0.012, z1 + 0.09))
        )
    base = [
        (-0.03, z0 - 0.02),
        (0.035, z0 - 0.02),
        (0.035, low - 0.03),
        (0.0, low - 0.004),
        (-0.03, low),
    ]
    made["red"] += turned(side)
    wide = math.dist((c, -h), (h, -c)) / 2 - 0.03
    panel = [(-wide + 0.17, wide - 0.17, low + 0.05, high)]
    cut = _panels((h + c) / R2, wide, (z0, z1), panel, t)
    made["red"] += turned(_diagonal(cut)) + blocks.loop(octagon(h, c), base)
    cap = [(-0.2, z1 - 0.004), (0.06, z1 - 0.004), (0.06, z1 + 0.075), (-0.2, z1 + 0.075)]
    made["zinc"] += blocks.loop(octagon(h, c), cap)
    finials = []
    for b in (-c + m, 0, c - m):
        one = _finial(v["finial"], (b, -h + 0.05), z1 + 0.085, "red")
        finials.append({k: turned(f) for k, f in one.items()})
    return _merge(made, *finials)


def _diagonal(faces):
    """South faces turned an eighth, to the south-east corner."""
    return [[((x - y) / R2, (x + y) / R2, z) for x, y, z in ring] for ring in faces]


def _belfry(v):
    """Four arches between corner piers, the piers' capitals, the frieze and the eave."""
    h, c, p, (z0, z1) = v["half"], v["corner"], v["pier"], v["z"]
    a = v["arch"]
    r, spring, back = a["radius"], a["spring"], h - a["back"]
    line, reach, head = Line((0, -back), 0), p + 0.04, patchwork.arc((0, spring), r, 180, 0, 16)
    head[8] = (0.0, spring + r)
    left = [(-reach, z0), (-r, z0), *head[:9], (0.0, z1), (-reach, z1)]
    right = [(0.0, z1), *head[8:], (r, z0), (reach, z0), (reach, z1)]
    wall = patchwork.skin(
        line, [patchwork.Piece(q, 0, "red") for q in (left, right)], a["thick"], "red"
    )
    hood = _hood(line, spring, head, a["hood"])
    s = a["impost"]
    for x in (-1, 1):
        b = sorted((x * (r - 0.035), x * (r + s["wide"])))
        for (y0, y1), out in s["bands"]:
            hood += box(b, (back - a["thick"] - 0.02, back + out), (y0, y1))
    made = {k: turned(f) for k, f in _merge(wall, {"red": hood}).items()}
    t = v["thick"]
    pier = [(p, -h), (c, -h), (h, -c), (h, -p), (h - t, -p), (p, -(h - t))]
    posts = [pier]
    if "post" in v:
        q = v["post"]
        corners = [(-q["half"], -q["front"]), (q["half"], -q["front"])]
        corners += [(q["half"], -q["back"]), (-q["half"], -q["back"])]
        posts.append([((x - y) / R2, (x + y) / R2) for x, y in corners])
        panel = [(-q["half"] + 0.045, q["half"] - 0.045, z0 + 0.12, v["capital"][0][0] - 0.09)]
        front = _panels(q["front"] + 0.028, q["half"] - 0.002, (z0, z1 - 0.01), panel, 0.05, 0.015)
        made["red"] += turned(_diagonal(front))
    else:
        w = (h - c) / R2
        panel = [(-w + 0.08, w - 0.08, z0 + 0.9, v["capital"][0][0] - 0.1)]
        front = _panels((h + c) / R2 + 0.028, w - 0.002, (z0, z1 - 0.01), panel, 0.05, 0.015)
        made["red"] += turned(_diagonal(front))
    for ring in posts:
        made["red"] += turned(solid([(ring, z0), (ring, z1)]))
        for z, tall, out in v["capital"]:
            made["red"] += turned(blocks.loop(ring, [(o, z + y) for o, y in _cove(tall, out)]))
    f = v["frieze"]
    made["red"] += solid([(octagon(f["half"], f["half"] - f["cut"]), z) for z in f["z"]])
    for z, tall, out in f["bands"]:
        band = [(o, z + y) for o, y in _cove(tall, out)]
        made["red"] += blocks.loop(octagon(f["half"], f["half"] - f["cut"]), band)
    e = v["eave"]
    ring = star(e["side"], e["front"], e["wide"])
    made["red"] += blocks.loop(ring, [tuple(q) for q in e["profile"]])
    made["patina"] = blocks.loop(ring, [tuple(q) for q in e["deck"]])
    if "ceiling" in v:
        half, flat, low, high = v["ceiling"]
        made["red"] += solid([(octagon(half, flat), low), (octagon(half, flat), high)])
    return made


def _hood(line, spring, way, profile):
    """The moulding round an arch, its foot on the imposts; `profile` is a ring of
    (away from the arch, out)."""
    rows = []
    for x, z in way:
        n = math.hypot(x, z - spring)
        e = (x / n, (z - spring) / n)
        rows.append([(*line.at(x + e[0] * o, -out), z + e[1] * o) for o, out in profile])
    return lowroof.tube(rows)


def _dome(v):
    """The eight-sided copper dome, its ring, neck, cap, mast and the four balls round it."""
    sides, rows = octagon(1, math.tan(math.pi / 8)), v["profile"]
    body = solid([([(x * r, y * r) for x, y in sides], z) for r, z in rows])
    made = {"patina": body}
    for x, y in sides:
        seam = [(x * (r + 0.01), y * (r + 0.01), z) for r, z in rows]
        skin, ends = lowroof.pipe(seam, 0.018, 3)
        made["patina"] += skin + ends
    top = solid([([(x * r, y * r) for x, y in sides], z) for r, z in v["neck"]])
    made["patina"] += top
    b = v["balls"]
    q = b["at"] * R2
    half, (h0, h1), r = b["half"], b["box"], b["radius"]
    made["patina"] += turned(_diagonal(box((-half, half), (q - half, q + half), (h0, h1))))
    stand = [(0.9 * half, h1 - 0.01), (0.9 * half, h1 + 0.03), (0.3 * r, h1 + 0.09)]
    ball = [(r * math.sin(t), b["z"] - r * math.cos(t)) for t in _turns(5)]
    ball = [*stand, *ball[1:-1], (0.01, b["z"] + r)]
    skin, ends = blocks.turned((b["at"], -b["at"]), ball, 8)
    made = _merge(made, {"round patina": turned(skin), "patina": turned(ends)})
    skin, ends = blocks.turned((0, 0), v["mast"], 8)
    return _merge(made, {"round patina": skin, "patina": ends})


def _turns(n):
    return [math.pi * i / n for i in range(n + 1)]


def _hut(v):
    """The box with a hipped roof that stands inside, its sides louvred."""
    h, (z0, z1), top = v["half"], v["z"], v["top"]
    slats = []
    for i in range(6):
        for f, w in ((i, h - 0.06), (i + 1, h - 0.09)):
            slats.append((square(w), z0 + (z1 + 0.01 - z0) * f / 6 - (0 if f > i else 0.002)))
    roof = solid([(square(h), z1), (square(h), z1 + 0.05), (square(0.03), top)])
    return {"red": solid(slats), "zinc": roof}


def _horns(v):
    """The black loudspeakers on their arms, one at an arch of each side."""
    (w, t), (b, z), (o0, o1) = v["mouth"], v["at"], v["o"]
    rows = []
    for o, f in ((o0, 0.28), (o0 + 0.5 * (o1 - o0), 0.55), (o1, 1.0)):
        x, y = w / 2 * f, t / 2 * f
        rows.append([(b + i, -o, z + j) for i, j in ((-x, -y), (-x, y), (x, y), (x, -y))])
    mouth = lowroof.tube(rows)
    arm = box((b - 0.025, b + 0.025), (v["root"], o0 + 0.02), (z - 0.03, z + 0.02))
    return {"iron": turned(mouth + arm)}


def small(v):
    """({material key: faces}, rods) of the west or the east cupola."""
    groups = [_foot(v["foot"]), _parapet(v["parapet"]), _belfry(v["belfry"])]
    groups += [_dome(v["dome"]), _hut(v["hut"])]
    if v.get("horns"):
        groups.append(_horns(v["horns"]))
    return _merge(*groups), [("iron", 0.012, (0, 0, v["rod"][0]), (0, 0, v["rod"][1]))]


def _scroll(v):
    """The outline of a console at the foot of a post, a ring of (out, z): a cap, a neck that
    curves out, a roll on a true arc, and a block under it."""
    (o0, z0), (o1, z1), (cx, cz, r) = v["cap"], v["block"], v["roll"]
    neck = [(o0 - 0.03, z0 - 0.09), (o0 - 0.07, z0 - 0.13)]
    x, z = o0 - 0.07, cz + r
    n = 4
    for i in range(1, n):
        t = math.pi / 2 * i / n
        neck.append((x + (cx - x) * (1 - math.cos(t)), z0 - 0.13 - (z0 - 0.13 - z) * math.sin(t)))
    roll = [(cx + r * math.sin(t), cz + r * math.cos(t)) for t in _turns(6)]
    return [
        (-0.03, z1 - 0.27), (o1, z1 - 0.27), (o1, z1), *roll[::-1], *neck[::-1], (o0, z0 - 0.07),
        (o0, z0), (-0.03, z0),
    ]  # fmt: skip


def _stage(v):
    """The tall storey of the middle cupola: consoles, panelled wall, posts, lintel and eave."""
    made = {}
    wall, (b0, b1) = v["wall"], v["posts"]["b"]
    n, e = wall["panels"], 0.05
    step = 2 * b0 / n
    z0, z1 = wall["z"]
    rows = [(-b0 + i * step + e, -b0 + (i + 1) * step - e, z0 + 0.1, z1 - 0.12) for i in range(n)]
    side = _panels(wall["half"], b0 + 0.02, (z0, z1), rows, 0.12)
    cap = box((-b0 - 0.02, b0 + 0.02), (wall["half"] - 0.16, wall["half"] + 0.05), (z1, z1 + 0.05))
    p, k = v["posts"], v["console"]
    front, wide, mid = p["front"], b1 - b0, (b0 + b1) / 2
    line = Line((0, -wall["half"]), 0)
    urns = []
    for x in (-1, 1):
        b = x * mid
        m = wide / 2
        panel = [(-m + 0.1, m - 0.1, p["panel"][0], p["panel"][1])]
        post = _panels(front, m, p["z"], panel, 0.2)
        side += [[(s + b, u, z) for s, u, z in r] for r in post]
        side += lowroof.bracket(line, b, k["wide"], _scroll(k["profile"]))
        o = wall["half"] + k["profile"]["cap"][0]
        top = k["profile"]["cap"][1]
        half = k["wide"] / 2 + 0.05
        cap += box((b - half, b + half), (front - 0.02, o + 0.04), (top, top + 0.045))
        urns.append(_finial(k["urn"], (b, -k["urn_at"]), top + 0.04, "red"))
        c = v["bracket"]
        carved = [tuple(q) for q in c["profile"]]
        side += lowroof.bracket(Line((0, -front), 0), b, c["wide"], carved)
        t = v["knee"]
        knee = [(x * (p["opening"] + 0.01 - q), z) for q, z in t["ring"]]
        knee = knee if patchwork.area(knee) > 0 else knee[::-1]
        ring = patchwork.skin(Line((0, -t["o"]), 0), [patchwork.Piece(knee, 0, "red")], 0.12, "red")
        side += ring["red"]
    made = _merge({"red": side, "zinc": cap}, *urns)
    made = {key: turned(f) for key, f in made.items()}
    c, i, d = p["core"], p["opening"], p["core"] - p["jamb"]
    e, t = b1 - 0.01, b1 + p["fill"]  # a flat strip across the corner, between the two posts
    corner = [(i, -c), (e, -c), (e, -t), (t, -e), (c, -e), (c, -i), (d, -i), (d, -d), (i, -d)]
    made["red"] += turned(solid([(corner, p["z"][0]), (corner, p["z"][1])]))
    for ring in ((b0, b1, -front, -c), (c, front, -b1, -b0)):
        s0, s1, u0, u1 = ring
        ring = [(s0, u0), (s1, u0), (s1, u1), (s0, u1)]
        for z, tall, out in p["caps"]:
            cap = [(o, z + y) for o, y in _cove(tall, out)]
            made["red"] += turned(blocks.loop(ring, cap))
    q = v["lintel"]
    ring = [(-q["deep"], q["z"][0]), (0, q["z"][0]), (0, q["z"][1]), (-q["deep"], q["z"][1])]
    made["red"] += blocks.loop(square(q["half"]), ring)
    for z, tall, out in q["bands"]:
        band = [(o, z + y) for o, y in _cove(tall, out)]
        made["red"] += blocks.loop(square(q["half"]), band)
    c = v["eave"]
    made["red"] += solid([(square(c["half"]), c["z"][0]), (square(c["half"]), c["z"][1])])
    made["red"] += blocks.loop(square(c["half"]), [tuple(q) for q in c["profile"]])
    made["zinc"] += solid(
        [(square(c["deck"][0]), c["deck"][1]), (square(c["deck"][0]), c["deck"][2])]
    )
    return made


def _gallery(v):
    """The balustrade on the middle cupola's eave with its corner pedestals and finials."""
    h, (b0, b1), (z0, z1) = v["half"], v["pedestal"]["b"], v["z"]
    side, zinc, round_ = [], [], []
    for ring, key in v["rails"]:
        lo, hi, out = ring
        part = box((-b0 - 0.02, b0 + 0.02), (h - out, h + out), (lo, hi))
        (zinc if key == "zinc" else side).extend(part)
    n = v["count"]
    for i in range(n):
        b = -b0 + (i + 0.5) * 2 * b0 / n
        rows = [(r, v["foot"] - 0.01 + f * (v["head"] - v["foot"] + 0.02)) for r, f in v["profile"]]
        skin, ends = blocks.turned((b, -h), rows, 4)
        round_ += skin
        side += ends
    made = {k: turned(f) for k, f in {"red": side, "zinc": zinc, "round red": round_}.items()}
    p = v["pedestal"]
    o = p["front"]
    ring = [(b0, -o), (b1, -o), (b1, -b1), (o, -b1), (o, -b0), (b0, -b0)]
    made["red"] += turned(solid([(ring, z0), (ring, z1)]))
    lip = [(-0.1, z1 - 0.004), (0.045, z1 - 0.004), (0.045, z1 + 0.05), (-0.1, z1 + 0.05)]
    made["zinc"] += turned(blocks.loop(ring, lip) + solid([(ring, z1), (ring, z1 + 0.035)]))
    m = (b0 + b1) / 2
    for at in ((m, -o + 0.2), (o - 0.2, -m)):
        one = _finial(p["finial"], at, z1 + 0.03, "red")
        made = _merge(made, {k: turned(f) for k, f in one.items()})
    return made


def middle(v):
    """({material key: faces}, rods) of the middle cupola."""
    groups = [_foot(v["foot"]), _stage(v["stage"]), _gallery(v["gallery"]), _belfry(v["belfry"])]
    groups += [_dome(v["dome"]), _hut(v["hut"])]
    return _merge(*groups), [("iron", 0.012, (0, 0, v["rod"][0]), (0, 0, v["rod"][1]))]
