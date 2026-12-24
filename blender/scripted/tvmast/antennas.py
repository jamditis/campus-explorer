"""What hangs on the TV tower: drum antennas, panel antennas on their mounts and whips. Each has
its place from a leg of the tower: so far out from the axis, so far to the left. Pure."""

import json
import math
from pathlib import Path

from . import mast
from .shapes import across, slab, spun

TOWER = json.loads((Path(__file__).parent / "mast.json").read_text())["buildings"][0]


def parts(p):
    solids, rods = {}, []
    for d in p["drums"]:
        _drum(solids, rods, d)
    for m in p["mounts"]:
        _mount(solids, rods, m)
    for w in p["whips"]:
        at = (*_place(w, w["z"][0]), w["z"][0])
        rods.append(("panel", w["radius"], at, (*at[:2], w["z"][1])))
        rods.append((mast.colour(TOWER, at[2]), 0.03, _leg(w, at[2] + 0.2), (*at[:2], at[2] + 0.2)))
    return [("", list(solids.items()), rods)]


def _leg(n, z):
    return mast.leg(TOWER, n["leg"], z)


def _outward(n, z):
    """The way from the axis out to the leg, in degrees."""
    leg, axis = _leg(n, z), TOWER["centre"]
    return math.degrees(math.atan2(leg[1] - axis[1], leg[0] - axis[0]))


def _place(n, z):
    """The point in plan beside a leg where an antenna hangs."""
    return across(_leg(n, z), _outward(n, z), n["out"], n["side"])


def _drum(solids, rods, d):
    """A dish behind a round cover: a short drum with a domed front, on two arms to the leg."""
    r, deep, z = d["wide"] / 2, d["deep"], d["z"]
    out, at = _outward(d, z), _place(d, z)
    profile = [(0.35 * r, -deep / 2), (r, -deep / 6), (r, deep / 6), (0.72 * r, deep * 0.38)]
    profile.append((0.25 * r, deep / 2))
    skin, ends = spun((*at, z), out, profile, d.get("sides", 12))
    solids.setdefault("round " + d["colour"], []).extend(skin)
    solids.setdefault(d["colour"], []).extend(ends)
    key = mast.colour(TOWER, z)
    for h in (-0.3 * r, 0.3 * r):
        rods.append((key, 0.045, _leg(d, z + 2 * h), (*at, z + h)))


def _mount(solids, rods, m):
    """A bar that stands off from a leg on two arms, with panel antennas along it."""
    middle = sum(m["z"]) / 2
    out = _outward(m, middle)
    leg, key = _leg(m, middle), mast.colour(TOWER, middle)
    sides = [a for a, _, _, _ in m["panels"]]
    ends = [across(leg, out, m["out"], a) for a in (min(sides) - 0.2, max(sides) + 0.2)]
    for h in (-0.5, 0.5):
        rods.append((key, 0.04, *((*e, middle + h) for e in ends)))
        rods.append(
            (key, 0.04, (*leg[:2], middle + h), (*across(leg, out, m["out"], 0), middle + h))
        )
    for a, wide, z0, z1 in m["panels"]:
        at = across(leg, out, m["out"] + 0.18, a)
        solids.setdefault("panel", []).extend(slab(at, out, wide, 0.24, (z0, z1)))
