"""Ways in for cars: the paving before every garage and truck door reaches the door, and the sill
lies on it. One rule for all doors, the one Bloomfield's ground has (tools/town/strips.py, `sills`).
Pure; no numpy.

A door is {name, at, out, wide}: the middle of its foot, the way out of the building and its width.
The garage doors of plain houses are found by themselves; a building with a builder of its own has
its doors under `ways_in` in the plan of the ground before them, with `sill` where its height is
fixed by the building."""

import math

import plainhouse

REACH = 5.5  # metres before a door that a car needs to turn in (COURT in tools/town/strips.py)
RAYS = (-0.4, -0.2, 0.0, 0.2, 0.4)  # shares of the width at which the ground ahead is looked at
LAP = 0.3  # metres that the new paving goes on over the old
BACK = 0.4  # metres that it goes in, to a leaf that stands back in its opening
LEAST = 0.02  # metres: a narrower strip of grass is none
STEP = 0.1  # metres that a fixed sill may lie off the paving before it
HARD = ("asphalt", "concrete", "concrete_worn", "gravel", "brick", "pavers", "brick_pavers",
        "flagstone")  # fmt: skip


def doors(lay):
    """Every way in for cars of an area; `house`: the entry of the plain house's door."""
    out = [dict(w) for w in lay["ways_in"]]
    for b in lay["buildings"]:
        if b.get("style") != "plain_house":
            continue
        (x, y), (c, s) = b["frame"]["origin"], b["frame"]["toward"]
        far = math.hypot(c, s)
        c, s = c / far, s / far
        for d in b.get("doors", ()):
            if d.get("kind") != "garage":
                continue
            wall = plainhouse.Wall(plainhouse.blocks_of(b)[d.get("block", 0)], d["face"])
            (p, q), (v, w) = wall.spot(d["at"], 0), wall.spot(d["at"], 1)
            out.append(
                dict(
                    name=f"{b['name']} {d['face']} {d['at']}",
                    at=(x + c * p - s * q, y + s * p + c * q),
                    out=(c * (v - p) - s * (w - q), s * (v - p) + c * (w - q)),
                    wide=d.get("size", plainhouse.GARAGE)[0],
                    house=d,
                )
            )
    return out


def point(door, aside, far):
    """The point `aside` along the sill (a share of its width) and `far` metres before it."""
    (x, y), (a, b) = door["at"], door["out"]
    return x - b * aside * door["wide"] + a * far, y + a * aside * door["wide"] + b * far


def crossing(p, q, rings):
    """Where the line from p to q first meets a surface (its ring and its holes), as a share of the
    line; 0 where p lies on it, None where the line does not meet it."""
    (x, y), (u, v) = p, (q[0] - p[0], q[1] - p[1])
    first, odd = None, False
    for (a, b), (c, d) in ((r[i - 1][:2], r[i][:2]) for r in rings for i in range(len(r))):
        if (b > y) != (d > y) and x < (c - a) * (y - b) / (d - b) + a:
            odd = not odd
        e, f = c - a, d - b
        k = u * f - v * e
        if abs(k) < 1e-12:
            continue
        t, s = ((a - x) * f - (b - y) * e) / k, ((a - x) * v - (b - y) * u) / k
        if 0 <= t <= 1 and 0 <= s <= 1 and (first is None or t < first):
            first = t
    return 0.0 if odd else first


def ahead(door, paving, start=0.01):
    """[(metres from `start` to the paving, the surface)] on each of RAYS that meets some."""
    out = []
    for k in RAYS:
        p, q = point(door, k, start), point(door, k, REACH)
        hits = [
            (t, -i)
            for i, s in enumerate(paving)
            if (t := crossing(p, q, [s["ring"], *s.get("holes", ())])) is not None
        ]
        if hits:
            t, i = min(hits)
            out.append((t * (REACH - start), paving[-i]))
    return out


def pave(lay):
    """Lay the paving that is missing before the doors, in the kind of the drive that leads there.
    A door without a drive stops the build."""
    hard = [s for s in lay["surfaces"] if s["kind"] in HARD and not s.get("opening")]
    bare, new = [], []
    for door in doors(lay):
        # the leaf of a plain house stands before its wall, others may stand back in their opening
        met = ahead(door, hard, 0.01 if "house" in door else -BACK / 2)
        if 2 * len(met) <= len(RAYS):
            bare.append(door["name"])
            continue
        far = max(t for t, _ in met)
        if far < LEAST:
            continue
        drive = max(met, key=lambda m: m[0])[1]
        keep = {k: v for k, v in drive.items() if k not in ("holes", "evidence")}
        keep["unverified"] = "the last metres of the drive, drawn to the whole width of the door"
        ring = [point(door, *q) for q in ((-0.5, -BACK), (0.5, -BACK), (0.5, far + LAP),
                                          (-0.5, far + LAP))]  # fmt: skip
        new.append(dict(keep, name=f"{door['name']} sill", ring=ring, holes=[]))
    if bare:
        raise SystemExit(f"{lay['area']}: no drive reaches the door of {', '.join(bare)}")
    lay["surfaces"] += new


def set_sills(lay, height):
    """Put each garage door of a plain house on its drive (`height(x, y)`: the ground), at the lower
    end of its sill; a door whose plan gives the height is only checked."""
    off = []
    for door in doors(lay):
        z = min(height(*point(door, k, 0.05)) for k in RAYS)
        house = door.get("house")
        given = house.get("z") if house else door.get("sill")
        if given is None and house:
            house["z"] = round(z, 3)
        elif given is not None and abs(given - z) > STEP:
            off.append(f"{door['name']} {given - z:+.2f} m")
    if off:
        raise SystemExit(f"{lay['area']}: sills off the drive: {', '.join(off)}")
