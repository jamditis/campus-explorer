"""The doors a tile carries, one record per door, for room directions and walk mode (#119).

export_web.py calls `records` with the tile's objects: every DOOR_* leaf's `door` property
(blender/scripted/building.py door_leaves) and every `doorways` property (a JSON list) that a
main-model doorway cut left on the wall that carries its reveals (main session ws279's f279a.py).
build_web.sh commits the result as models/main/doors/<tile>.json; site.sh merges those files.
doors_glb.py writes the same file from a committed tile's DOOR_* node extras.

A record, in Blender world metres (x east, y north, z NAVD88):
  id         one per door; the leaves of a pair share it
  building   the building (plan folder or name)
  kind       "swing" | "slide" (leaves that move) | "opening" (a cut with no leaf)
  at         [x, y, z]: the middle of the opening on its sill
  facing     outward normal, compass degrees (0 north, 90 east)
  width      clear width, metres
  height     clear height, metres, or None
  level      the interior plan's level it enters, or None
  step_free  True | False | None (None: not measured)
  leaves     the DOOR_* node names that move (empty for an opening)
  entrance   {"plan": <interior plan folder, blender/scripted/<plan>/interior.json>} or None
Pure: no bpy, so it is tested on its own (tests/py/test_doors_index.py).
"""

import math

FIELDS = (
    "id",
    "building",
    "kind",
    "at",
    "facing",
    "width",
    "height",
    "level",
    "step_free",
    "leaves",
    "entrance",
)


def _bearing(nx, ny):
    return round(math.degrees(math.atan2(nx, ny)) % 360.0, 1)


def leaf_records(leaves):
    """Records from DOOR_* leaves: `leaves` is [(node name, door property dict)]. The leaves of one
    `id` make one door: its opening spans the extremes of their `span`s along the wall, at the
    lowest `sill`, facing the leaves' `facing`, entering the leaves' `plan`. Leaves built before
    `span` was recorded: a pair's hinges are the opening's ends and its facing follows from a
    leaf's `open` (massing.door_swing); a single leaf gives its hinge as `at` and no width. A leaf
    marked `inner` (a vestibule's second row) opens for the walker but is no entrance."""
    out = {}
    for name, d in sorted(leaves):
        if d.get("inner"):
            continue
        r = out.setdefault(
            d["id"],
            {"id": d["id"], "building": d.get("building"), "kind": d.get("kind", "swing"), "pts": [],
             "sill": [], "head": [], "facing": d.get("facing"), "leaves": [], "hinge": d.get("hinge"),
             "hinges": [], "plan": d.get("plan")},
        )  # fmt: skip
        r["leaves"].append(name)
        r["pts"] += [tuple(p[:2]) for p in d.get("span", [])]
        if d.get("hinge") and d.get("open"):
            r["hinges"].append((tuple(d["hinge"][:2]), d["open"]))
        if "sill" in d:
            r["sill"].append(d["sill"])
        if "head" in d:
            r["head"].append(d["head"])
    recs = []
    for r in out.values():
        if not r["pts"] and len(r["hinges"]) >= 2:
            r["pts"], r["facing"] = _from_hinges(r["hinges"])
        sill = min(r["sill"]) if r["sill"] else (r["hinge"][2] if r["hinge"] else None)
        at = [None, None, sill]
        width = None
        if r["pts"] and r["facing"] is not None:
            f = math.radians(r["facing"])
            t = (math.cos(f), -math.sin(f))  # along the wall: the facing turned 90 degrees
            s = [p[0] * t[0] + p[1] * t[1] for p in r["pts"]]
            lo, hi = r["pts"][s.index(min(s))], r["pts"][s.index(max(s))]
            at = [round((lo[0] + hi[0]) / 2, 3), round((lo[1] + hi[1]) / 2, 3), sill]
            width = round(max(s) - min(s), 3)
        elif r["hinge"]:
            at = [r["hinge"][0], r["hinge"][1], sill]
        height = round(max(r["head"]) - sill, 3) if r["head"] and sill is not None else None
        recs.append(
            {"id": r["id"], "building": r["building"], "kind": r["kind"], "at": at,
             "facing": r["facing"], "width": width, "height": height, "level": None,
             "step_free": None, "leaves": sorted(r["leaves"]),
             "entrance": {"plan": r["plan"]} if r["plan"] else None}
        )  # fmt: skip
    return recs


def _from_hinges(hinges):
    """A pair's opening ends and facing from its leaves' hinges, each hinged at its outer end: the
    first leaf's free end points at the farthest other hinge, and `open` turns that direction a
    quarter turn outward (positive: anticlockwise seen from above)."""
    (h, sign), others = hinges[0], [p for p, _ in hinges[1:]]
    f = max(others, key=lambda p: (p[0] - h[0]) ** 2 + (p[1] - h[1]) ** 2)
    dx, dy = f[0] - h[0], f[1] - h[1]
    nx, ny = (-dy, dx) if sign > 0 else (dy, -dx)
    return [h, f], _bearing(nx, ny)


def records(leaves, doorways):
    """All records of a tile: the leaves' (leaf_records) and the openings in `doorways` (lists of
    record dicts as the cut script wrote them), by id, each with every field of FIELDS."""
    out = {r["id"]: r for r in leaf_records(leaves)}
    for group in doorways:
        for r in group:
            out[r["id"]] = {k: r.get(k, [] if k == "leaves" else None) for k in FIELDS}
    return [out[k] for k in sorted(out)]


def facing_of(nx, ny):
    """Compass bearing of a horizontal outward normal (x east, y north)."""
    return _bearing(nx, ny)
