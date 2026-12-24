"""What stands on the platforms: canopies, fences, signs, lamps and furniture, each put together
from the numbers of its plan entry. Pure; faces are rings of (s, u, z) that look out."""

import math
from itertools import pairwise

from facade import blocks, cells, lowroof, pickets
from facade.relief import merged
from msustation import platform
from msustation.gallery import level, turned_out


def canopy(n):
    """A flat plate that rises toward the track: a frame of steel with a lighter band round its top
    and a ribbed soffit within, beams under it and square posts."""
    (s0, s1), (u0, u1), (z0, z1) = n["s"], n["u"], n["z"]  # z: the top at u0 and at u1
    tilt, (band, deep), edge = (z1 - z0) / (u1 - u0), n["fascia"], n["edge"]
    x, y = (s0, s1), (u0, u1)
    inside = (s0 + edge, s1 - edge), (u0 + edge, u1 - edge)
    body = [
        (x, y, (-deep, -band), "steel"),
        (x, y, (-band, -0.02), "trim"),
        (x, y, (-0.02, 0.0), "roof"),
        (*inside, (-deep, -band), None),
        (*inside, (-band, -0.04), "soffit"),
    ]

    def place(s, u, z):
        return s, u, z0 + tilt * (u - u0) + z

    out = cells.body(body, place)

    def slanted(s, u, z):
        """A box that follows the plate's slope."""
        return cells.body([(s, u, z, "steel")], place)["steel"]

    count = round((inside[0][1] - inside[0][0]) / n["ribs"])
    for k in range(1, count):
        s = inside[0][0] + (inside[0][1] - inside[0][0]) * k / count
        if any(abs(s - post["s"]) < 0.1 for post in n["posts"]):
            continue
        ribs = slanted((s - 0.01, s + 0.01), inside[1], (-band - 0.018, -band + 0.004))
        out["steel"] += ribs
    for post in n["posts"]:
        s, u, w = post["s"], post["u"], n["post"] / 2
        top = place(s, u, 0)[2] - band - 0.03
        out["steel"] += slanted((s - 0.07, s + 0.07), inside[1], (-deep + 0.03, -band + 0.004))
        out["trim"] += blocks.box((s - w, s + w), (u - w, u + w), (n["foot"], top))
    return out


def board(n):
    """A sign or an advertisement between two posts on the line u, from `s[0]` to `s[1]`: its boards
    one over the other, each (what, z0, z1) and half its thickness where that is not 3 cm, and a
    rounded cap where it has one. Its `posters`, (from, to, design), show the fields of colour of
    that design, (what, left, right, foot, top) in shares, on both sides."""
    (s0, s1), u, w = n["s"], n["u"], n["post"]
    out = {"sign": []}
    top = max(b[2] for b in n["boards"])
    for s in (s0 + w / 2, s1 - w / 2):
        out["sign"] += blocks.box((s - w / 2, s + w / 2), (u - w / 2, u + w / 2), (n["foot"], top))
    for what, z0, z1, *thick in n["boards"]:
        half = thick[0] if thick else 0.03
        out.setdefault(what, []).extend(
            blocks.box((s0 + w, s1 - w), (u - half, u + half), (z0, z1))
        )
    z0, z1 = n["boards"][0][1] + 0.05, top - 0.05
    for a, b, design in n.get("posters", []):
        for way, (left, right) in ((-1, (a, b)), (1, (b, a))):  # as one reads it from that side
            across = sorted((u + way * 0.03, u + way * 0.046))
            for what, x0, x1, y0, y1 in n["designs"][design]:
                wide = sorted(left + (right - left) * x for x in (x0, x1))
                high = [z0 + (z1 - z0) * y for y in (y0, y1)]
                out.setdefault(what, []).extend(blocks.box(wide, across, high))
    if n.get("cap"):
        r, turn = w / 2 + 0.02, [math.pi * k / 8 for k in range(9)]
        ring = [(u + r * math.cos(t), top + 0.6 * r * math.sin(t)) for t in turn]
        ends = [[(s, v, z) for v, z in ring] for s in (s0 - 0.01, s1 + 0.01)]
        out["cap"] = [ends[0][::-1], ends[1]]
        out["cap"] += [[a[k], a[k - 8], b[k - 8], b[k]] for a, b in [ends] for k in range(9)]
        out["cap"] = turned_out(out["cap"])
    return out


def lamp(n):
    """A square pole with one flat box of light on its top, or two."""
    s, u, w, (foot, top) = n["s"], n["u"], n["pole"] / 2, n["z"]
    out = {"steel": blocks.box((s - w, s + w), (u - w, u + w), (foot, top - 0.03)), "bowl": []}
    for way in n["ways"]:
        a, b = sorted((u + way * 0.1, u + way * n["reach"]))
        out["steel"] += blocks.box((s - 0.16, s + 0.16), (a, b), (top - n["deep"], top))
        out["bowl"] += blocks.box(
            (s - 0.12, s + 0.12), (a + 0.08, b - 0.08), (top - n["deep"] - 0.015, top - 0.1)
        )
    arm = sorted((u - 0.1, u + 0.1) if len(n["ways"]) > 1 else (u, u + n["ways"][0] * 0.1))
    out["steel"] += blocks.box((s - 0.03, s + 0.03), arm, (top - 0.13, top - 0.05))
    return out


def along(p, q, profile):
    """A body of one cross-section, points (across, up), from p to q along the platform."""
    return turned_out(lowroof.tube([[(s, u + a, z + h) for a, h in profile] for s, u, z in (p, q)]))


def steps(line, step):
    """Places `step` apart along s on a line of points (s, u, z)."""
    count = math.floor((line[-1][0] - line[0][0]) / step)
    at = [line[0][0] + step * k for k in range(count + 1)]
    return [(s, *(level([(p[0], p[i]) for p in line], s) for i in (1, 2))) for s in at]


def mesh_fence(n):
    """A wire mesh fence along `line`, points (s, u, z of its top): the mesh between posts with
    round caps, and a pipe along its top."""
    foot, posts, out = -n["high"], steps(n["line"], n["step"]), {"mesh": [], "post": []}
    thin = [(-0.006, foot), (0.006, foot), (0.006, 0.02), (-0.006, 0.02)]
    for p, q in pairwise(posts):
        out["mesh"] += along(p, q, thin)
    for s, u, z in posts:
        ball = [(0.02, z + 0.02), (0.052, z + 0.06), (0.03, z + 0.105)]
        skin, ends = blocks.turned((s, u), ball, 6)
        out["post"] += [*skin, *ends]
    bars = [("post", 0.02, p, q) for p, q in pairwise(posts)]
    bars += [("post", 0.035, (s, u, z + foot - 0.3), (s, u, z + 0.03)) for s, u, z in posts]
    return out, bars


def guard_rail(n):
    """Thick boards along points (s, u, z of its top), and the short posts behind them."""
    (high, thick), out, posts = n["board"], [], []
    for p, q in pairwise(n["line"]):
        out += along(p, q, [(0, -high), (thick, -high), (thick, 0), (0, 0)])
    for s, u, z in steps(n["line"], n["step"]):
        posts += blocks.box((s + 0.05, s + 0.25), (u - 0.19, u + 0.005), (z - 1.15, z - 0.03))
    return out, posts


def bin_of(n):
    """A round litter bin with a domed lid."""
    r, z = n["radius"], n["z"]
    skin, ends = blocks.turned(
        (n["s"], n["u"]),
        [(r, z), (r, z + 0.72), (0.92 * r, z + 0.86), (0.6 * r, z + 0.96), (0.2 * r, z + 1.0)], 12,
    )  # fmt: skip
    return {"bar": [*skin, *ends]}


def parts(plan):
    made, bars = [], []
    made += [canopy(n) for n in plan.get("canopies", [])]
    made += [board(plan["make"] | plan["make"][n["like"]] | n) for n in plan.get("boards", [])]
    made += [lamp(plan["make"] | n) for n in plan.get("lamps", [])]
    made += [
        {"bar": pickets.rail([tuple(p) for p in line], plan["pickets"])}
        for line in plan.get("fences", [])
    ]
    for n in plan.get("mesh_fences", []):
        faces, rods = mesh_fence(n)
        made.append(faces)
        bars += rods
    rails = [guard_rail(n) for n in plan.get("guard_rails", [])]
    made += [{"timber": boards} for boards, _ in rails]
    made += [bin_of(n) for n in plan.get("bins", [])]
    made += [{what: blocks.box(s, u, z)} for what, s, u, z in plan.get("boxes", [])]
    if "benches" in plan:
        made.append({"bar": platform.furniture(plan | {"bins": [], "plate_boxes": []})["black"]})
    faces = merged(*made)
    out = [("", [(what, rings) for what, rings in faces.items() if rings], bars)]
    return out + [("_posts_UNVERIFIED", [("timber", posts)], []) for _, posts in rails]
