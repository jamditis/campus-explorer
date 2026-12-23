"""Corrections by hand (towers.json): towers the map has wrong, or does not have.

An entry finds its building by `id` (the start of the map's own id), or makes a new one with
`name` and `at` (longitude, latitude). Then, in this order:

- drop: the building goes (it is not built)
- cap: parts of the map that are higher than this go (metres over the ground)
- height: metres over the ground, its parts in proportion
- parts: these instead of the map's; add: these as well
- look: colour, glass (0 to 1), use (home, office, hotel, none), lit (0 to 1)
- tints: another colour and glass between two heights: above, below, colour, glass
- glow: light on it at night between two heights: above, below, colour, share (0 to 1)

A part lies in the tower's own frame, metres from its centre: right, and up the street. `turn` is
the bearing of up (29 degrees in Manhattan); the outline's own nearest side is used where there is
one, or true north with `north`. size: right and up; at: its middle; low, top: heights; to, shift:
size and middle at the top, where the walls lean; cut: corners cut off by so much; ring: corners in
place of size; under: metres the roof lies under the top at each corner, from the lower left; shape,
rise, toward (in the tower's frame), colour, material: as in the map; roof: the roof's colour;
shine: light at night on the sloping roof, or on all of a part that leans (a lit beam), colour and
share.

The entries under "looks" give a look, tints or glow to buildings (`ids`) whose shape is measured.

Every entry has a source, or says UNVERIFIED. Pure logic; no dependency.
"""

from __future__ import annotations

import math

import kinds
import prisms

USES = {"none": kinds.NONE, "home": kinds.HOME, "office": kinds.OFFICE, "hotel": kinds.HOTEL}


def frame(ring, turn: float) -> tuple:
    """Unit vectors to the right and up, along the outline's own side nearest to the bearing."""
    want = math.radians(turn)
    up = (math.sin(want), math.cos(want))
    if ring:
        u, _, _ = prisms.box(ring)
        ways = [u, (-u[1], u[0]), (-u[0], -u[1]), (u[1], -u[0])]
        near = max(ways, key=lambda v: v[0] * up[0] + v[1] * up[1])
        if near[0] * up[0] + near[1] * up[1] > 0.94:  # 20 degrees
            up = near
    return (up[1], -up[0]), up


def rectangle(size, at=(0, 0), cut=0.0) -> list:
    """Corners, anticlockwise, from the lower left."""
    w, d = size[0] / 2, size[1] / 2
    if cut:
        corners = [(-w + cut, -d), (w - cut, -d), (w, -d + cut), (w, d - cut)]
        corners += [(w - cut, d), (-w + cut, d), (-w, d - cut), (-w, -d + cut)]
    else:
        corners = [(-w, -d), (w, -d), (w, d), (-w, d)]
    return [(x + at[0], y + at[1]) for x, y in corners]


def part(p: dict, centre, right, up) -> dict:
    """A part of an entry in the model's frame."""

    def put(ring):
        return [
            (
                centre[0] + a * right[0] + b * up[0],
                centre[1] + a * right[1] + b * up[1],
            )
            for a, b in ring
        ]

    at, cut = p.get("at", (0, 0)), p.get("cut", 0.0)
    ring = p.get("ring") or rectangle(p["size"], at, cut)
    toward = p.get("toward")
    if toward is not None:
        toward += math.degrees(math.atan2(up[0], up[1]))
    out = {
        "ring": put(ring),
        "low": p.get("low", 0.0),
        "top": p["top"],
        "shape": p.get("shape", "flat"),
        "rise": p.get("rise", 0.0),
        "toward": toward,
        "colour": p.get("colour"),
        "material": p.get("material"),
        "roof": p.get("roof"),
        "under": p.get("under"),
        "shine": p.get("shine"),
        "made": True,
    }
    if "to" in p or "shift" in p or "upper" in p:
        size = p.get("to", p.get("size"))
        move = p.get("shift", (0, 0))
        upper = p.get("upper") or rectangle(size, (at[0] + move[0], at[1] + move[1]), cut)
        out["upper"] = put(upper)
    return out


def correct(towers: list[dict], entries: list[dict], to_model, ground) -> list[dict]:
    """The towers with the entries of towers.json worked in."""
    by_id: dict[str, dict] = {}
    for e in entries:
        if "id" in e:
            found = [t for t in towers if t["id"].startswith(e["id"])]
            if len(found) != 1:
                raise SystemExit(f"towers.json: {len(found)} buildings for {e['name']} ({e['id']})")
            by_id[found[0]["id"]] = e
    out = []
    for t in towers:
        e = by_id.get(t["id"])
        if e is None:
            out.append(t)
        elif not e.get("drop"):
            out.append(change(t, e))
    for e in entries:
        if "id" not in e:
            x, y = map(float, to_model(*e["at"]))
            blank = dict.fromkeys(("floors", "year", "lot", "use", "colour", "material"))
            floor = e.get("ground", float(ground(x, y)))
            new = {"id": e["name"], "name": e["name"], "x": x, "y": y, "ground": floor}
            out.append(change({**new, **blank, "mapped": True, "height": 1.0, "parts": []}, e))
    return out


def change(t: dict, e: dict) -> dict:
    t = {**t, "name": e["name"], "made": True, "parts": list(t["parts"])}
    if "ground" in e:
        t["ground"] = e["ground"]
    if "cap" in e:
        t["parts"] = [p for p in t["parts"] if p["top"] <= e["cap"]]
        t["height"] = max(p["top"] for p in t["parts"])
    if "height" in e and "parts" not in e:
        k = e["height"] / t["height"]
        for p in t["parts"]:
            p["low"], p["top"], p["rise"] = p["low"] * k, p["top"] * k, p["rise"] * k
        t["height"] = e["height"]
    outline = max((p["ring"] for p in t["parts"]), key=lambda r: abs(prisms.area(r)), default=None)
    if "parts" in e or "add" in e:
        right, up = frame(None, 0.0) if e.get("north") else frame(outline, e.get("turn", 29.0))
        centre = (t["x"], t["y"])
        if outline:
            u, along, left = prisms.box(outline)
            s, r = sum(along) / 2, sum(left) / 2
            centre = (s * u[0] - r * u[1], s * u[1] + r * u[0])
        if "move" in e:
            a, b = e["move"]
            centre = (
                centre[0] + a * right[0] + b * up[0],
                centre[1] + a * right[1] + b * up[1],
            )
        if "parts" in e:
            t["parts"] = []
        t["parts"] += [part(p, centre, right, up) for p in e.get("parts", []) + e.get("add", [])]
        t["height"] = max(p["top"] for p in t["parts"])
    return dress(t, e)


def looks(towers: list[dict], entries: list[dict]) -> None:
    """The looks of the buildings whose shape stays as it was measured."""
    for e in entries:
        for start in e["ids"]:
            found = [t for t in towers if t["id"].startswith(start)]
            if len(found) != 1:
                raise SystemExit(f"towers.json: {len(found)} buildings for {e['name']} ({start})")
            dress(found[0], e)


def dress(t: dict, e: dict) -> dict:
    """An entry's look and lights on a building."""
    if "look" in e:
        given = dict(e["look"])
        if "colour" in given:
            given["colour"] = kinds.rgb(given["colour"])
        if "use" in given:
            given["use"] = USES[given["use"]]
            given.setdefault("floor", kinds.FLOOR[given["use"]])
        t["look"] = given
    for key in ("tints", "glow"):
        if key in e:
            t[key] = [{**g, "colour": kinds.rgb(g["colour"])} for g in e[key]]
    return t
