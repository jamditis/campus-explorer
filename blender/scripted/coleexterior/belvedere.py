"""One of the two square towers at the front of Cole Hall: its walls with a window in each storey,
and over them the open belvedere under a tiled roof.

Pure. One side is drawn as seen from outside, `b` to the right from its middle and `o` out from the
tower's axis, and turned four times; the walls lie 2.16 m from the axis. Faces are rings of
(s, u, z) that look out.
"""

from facade import blocks, lowroof, patchwork
from facade.lines import Line

from . import sashes, trim


def box(b, o, z):
    """A closed box on the front side."""
    return blocks.box(b, (-o[1], -o[0]), z)


def turned(faces, times=(0, 1, 2, 3)):
    """The same faces on each side."""
    out = []
    for k in times:
        c, d = ((1, 0), (0, 1), (-1, 0), (0, -1))[k]
        out += [[(x * c - y * d, x * d + y * c, z) for x, y, z in ring] for ring in faces]
    return out


def square(h):
    return [(-h, -h), (h, -h), (h, h), (-h, h)]


def _walls(t, k):
    """The block under the belvedere; its top is the belvedere's floor. Up to the roof beside it
    the block runs back into the hall's wall, `deep` behind the axis."""
    h, (z0, mid, z1), w = t["half"], t["body"], t["windows"]
    line, pieces, holes = Line((0, -h), 0), [], []
    a = -w["half"], w["half"]
    for v in w["storeys"]:
        holes.append(patchwork.box(*a, *v["z"]))
        pieces += sashes.window(a, v["z"], v["meet"], w["front"], w["sash"], False, v["blind"][k])
    face = patchwork.around(patchwork.box(-h, h, t["base"]["z"], mid), holes)
    pieces += [patchwork.Piece(r, 0, "wall") for r in face]
    low = [(-h, -h), (h, -h), (h, t["deep"]), (-h, t["deep"])]
    out = blocks.shell(low, t["base"]["z"], mid, {0: patchwork.skin(line, pieces)})
    high, foot = blocks.shell(square(h), mid, z1), _base(t, k, z0)
    out["wall"] += high["wall"] + out.pop("dark") + foot.pop("wall") + foot.pop("dark")
    out |= {key: out.get(key, []) + faces for key, faces in foot.items()}
    out["deck"] = high["dark"]
    way = [(-h, t["deep"] - 0.1), (-h, -h), (h, -h), (h, t["deep"] - 0.1)]
    for band in t["bands"]:
        out["wall"] += blocks.strip(way, [tuple(p) for p in band])
    return out


def _base(t, k, z0):
    """The walls under the plinth band, which stand out from those above, with their window."""
    b, w, v = t["base"], t["windows"], t["base"]["window"]
    h, a, top = t["half"] + b["out"], (-w["half"], w["half"]), b["z"] + b["in_band"]
    pieces = sashes.window(a, v["z"], v["meet"], w["front"], w["sash"], False, v["blind"][k])
    face = patchwork.around(patchwork.box(-h, h, z0, top), [patchwork.box(*a, *v["z"])])
    pieces += [patchwork.Piece(r, 0, "wall") for r in face]
    deep = t["deep"] - 0.05  # its back hides in the block above and in the hall's wall
    low = [(-h, -h), (h, -h), (h, deep), (-h, deep)]
    return blocks.shell(low, z0, top, {0: patchwork.skin(Line((0, -h), 0), pieces)})


def _stage(t):
    """What one side of the open storey has: white piers, balusters, posts, brackets."""
    h, (z0, z1), p = t["half"], t["piers"]["z"], t["piers"]
    inner, mid, deep = p["corner"], p["middle"], p["deep"]
    white = [*box((inner, h), (inner, h), (z0, z1)), *box((-mid, mid), (h - deep, h), (z0, z1))]
    s = t["sill"]
    ring = [(o, s["z"] + z) for o, z in trim.cornice(s["tall"], s["out"])]
    white += blocks.strip([(-s["half"], -h), (s["half"], -h)], ring)
    rail, top, b = t["rail"], t["rail"]["z"][1], t["balusters"]
    red = box((inner - 0.06, h - 0.02), (inner - 0.06, h - 0.02), (z1 - 0.02, top))
    red += box((-mid - 0.05, mid + 0.05), (h - deep - 0.05, h - 0.02), (z1 - 0.02, top))
    round_ = []
    for side in (-1, 1):
        a = sorted((side * mid, side * inner))
        o = (h - b["back"] - 0.045, h - b["back"] + 0.045)
        red += box(a, o, (z0 - 0.02, b["foot"]))
        step = (inner - mid) / b["count"]
        for i in range(b["count"]):
            at = (side * (mid + (i + 0.5) * step), -h + b["back"])
            tall = rail["z"][0] - b["foot"]
            rows = [(r, b["foot"] - 0.01 + f * (tall + 0.02)) for r, f in b["profile"]]
            skin, ends = blocks.turned(at, rows, 4)
            round_, red = round_ + skin, red + ends
    post = t["posts"]
    c = (post["corner"][0] + post["corner"][1]) / 2
    red += _post((c, -c), (post["corner"][1] - post["corner"][0]) / 2, post)
    red += _post((0, -c), post["middle"], post)
    v = t["brackets"]
    wall = Line((0, -t["lintel"]["half"]), 0)
    for b_ in v["at"]:
        red += lowroof.bracket(wall, b_, v["wide"], [tuple(q) for q in v["profile"]])
    for where, form in (("tails", "tail"), ("corner_tails", "corner_tail")):
        for b_ in v[where]:
            red += lowroof.bracket(wall, b_, 0.09, [tuple(q) for q in v[form]])
    return {"wall": white, "red": red, "round red": round_}


def _post(at, half, p):
    """A square post whose edges are cut off between its foot and its head."""
    (z0, z1), (y0, y1), k = p["z"], p["cut"]["z"], p["cut"]["wide"]
    rows = []
    for z, e in ((z0, 0.004), (y0, 0.004), (y0 + k, k), (y1 - k, k), (y1, 0.004), (z1, 0.004)):
        q = half - e
        ring = [(q, -half), (half, -q), (half, q), (q, half)]
        ring += [(-x, -y) for x, y in ring]
        rows.append([(at[0] + x, at[1] + y, z) for x, y in ring])
    return lowroof.tube([r[::-1] for r in rows])


def _rail(t):
    """The moulded rail round the tower, which steps out over the piers."""
    h, p, z = t["half"], t["piers"], t["rail"]["z"][0]
    back, a, b = h - t["rail"]["back"], p["middle"] + 0.06, p["corner"] - 0.07
    side = [(-h, -h), (-b, -h), (-b, -back), (-a, -back), (-a, -h), (a, -h), (a, -back), (b, -back)]
    side.append((b, -h))
    ring = [q[:2] for q in turned([[(*q, 0) for q in side]]) for q in q]
    skin = blocks.loop(ring, [(o, z + y) for o, y in t["rail"]["profile"]])
    beam = [(-0.3, z + 0.02), (0, z + 0.02), (0, t["rail"]["z"][1] - 0.02)]
    return skin + blocks.loop(square(back - 0.01), [*beam, (-0.3, t["rail"]["z"][1] - 0.02)])


def _roof(t):
    """The four tiled faces over a wooden soffit, the tile ends, the hips and the gutter."""
    r, slope, apex = t["roof"], t["roof"]["slope"], t["roof"]["apex"]
    e, inner, thick = r["edge"], t["lintel"]["half"] - 0.1, r["thick"]
    rows = [
        [(*p, z) for p in square(w)]
        for w, z in (
            (inner, apex - slope * inner - thick),
            (e - 0.06, apex - slope * (e - 0.06) - thick),
            (e, apex - slope * e - 0.01),
        )
    ]
    tiles = [
        [p, q, (0.0, 0.0, apex)] for p, q in zip(rows[2], rows[2][1:] + rows[2][:1], strict=True)
    ]
    under = [
        [a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]]
        for a, b in zip(rows, rows[1:], strict=False)
        for i in range(4)
    ]
    under.append(rows[0][::-1])
    tile, cap = r["tile"], r["cap"]
    eave, z = Line((0, -e), 0), rows[2][0][2]
    ends = lowroof.ends(eave, 0.08 - e, e - 0.08, 0.03, z, slope, tile, 0.4, tongues=True)
    hip = [(e + 0.02, -e - 0.02, rows[2][0][2]), (0.1, -0.1, apex - 0.1 * slope)]
    caps = lowroof.ridge(hip, cap["length"], cap["radius"], cap["high"], parts=cap["parts"])
    clay = turned([f for skin, _, _ in ends for f in skin])
    closing = turned([f for _, more, low in ends for f in (*more, low)])
    crest = turned([f for skin, _, _ in caps for f in skin])
    shut = turned([f for _, more, low in caps for f in (*more, low)])
    g = r["gutter"]
    under += blocks.loop(square(g["in"]), [tuple(q) for q in r["fascia"]])
    trough = blocks.loop(square(g["in"]), [tuple(q) for q in g["profile"]])
    z1, far = max(z for _, z in g["profile"]), g["in"] + 0.147
    straps = [
        f
        for b in g["straps"]
        for f in box((b - 0.012, b + 0.012), (far - 0.03, far), (z1 - 0.06, z1 + 0.018))
    ]
    return {
        "tile": tiles, "red": under, "round clay": clay, "clay": closing, "round cap": crest,
        "cap": shut, "gutter": trough, "copper": turned(straps),
    }  # fmt: skip


def _hood(t):
    """Round the front's windows: over the top one a moulded slab on two consoles, over the middle
    one the gable's label moulding, and a plain slab under it."""
    v, line = t["hood"], Line((0, -t["half"]), 0)
    out = blocks.strip(
        [(-v["half"], -t["half"]), (v["half"], -t["half"])], [tuple(q) for q in v["profile"]]
    )
    for s in (-1, 1):
        for wide, ring in v["console"]:
            out += lowroof.bracket(line, s * v["at"], wide, [tuple(q) for q in ring])
    more = t["window_trim"]
    return out + trim.labels(line, more) + trim.aprons(line, more)


def parts(t, k):
    """({material key: faces}, the same for the open storey's side toward the hall, rods) of the
    tower round its own axis; `k` is 0 for the west one, 1 for the east one, whose blinds differ.
    No photograph shows the side toward the hall: it is the front's, turned."""
    made = _walls(t, k)
    n = t["lintel"]
    red = blocks.loop(
        square(n["half"]), [(-0.36, n["z"][0]), (0, n["z"][0]), (0, n["z"][1]), (-0.36, n["z"][1])]
    )
    red += blocks.loop(square(n["half"]), [tuple(q) for q in n["moulding"]])
    red += blocks.loop(square(t["purlin"]["half"]), [tuple(q) for q in t["purlin"]["profile"]])
    one = _stage(t)
    stage = {k: turned(f, (0, 1, 3)) for k, f in one.items()}
    hall = {k: turned(f, (2,)) for k, f in one.items()}
    v = t["board"]
    hall["zinc"] = turned(box((-v["half"], v["half"]), v["o"], v["z"]), (2,))
    f = t["finial"]
    skin, (_, crown) = blocks.turned((0, 0), f["profile"], 12)
    foot = blocks.turned((0, 0), f["profile"], 12)[1][0]
    more = [stage, {"red": red, "round red": []}, {"red": _rail(t)}, {"wall": _hood(t)}, _roof(t)]
    more.append({"round cap": skin, "cap": [foot, crown]})
    for group in more:
        for key, faces in group.items():
            made.setdefault(key, []).extend(faces)
    top = f["profile"][-1][1]
    return made, hall, [("iron", 0.012, (0, 0, top - 0.05), (0, 0, f["rod"]))]
