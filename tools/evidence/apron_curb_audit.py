"""Report where mapped Valley Road apron approaches meet generated curb lines.

Run from the repository with python3 tools/evidence/apron_curb_audit.py.
This reads plan geometry only. A hit is not proof of a real-world curb cut
or of a step in the published mesh; establish both from site evidence.
"""

import json
import sys
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path.insert(0, str(SCRIPTED))

import geom  # noqa: E402
from network import Frame, digest  # noqa: E402


def cross(a, b):
    return a[0] * b[1] - a[1] * b[0]


def segment_hits(a, b, path, closed=False):
    """Fractions along a -> b at isolated intersections with the path."""
    ray = (b[0] - a[0], b[1] - a[1])
    edges = zip(path, [*path[1:], path[0]] if closed else path[1:], strict=closed)
    hits = set()
    for p, q in edges:
        edge = (q[0] - p[0], q[1] - p[1])
        denominator = cross(ray, edge)
        if abs(denominator) < 1e-10:
            continue
        start = (p[0] - a[0], p[1] - a[1])
        t = cross(start, edge) / denominator
        u = cross(start, ray) / denominator
        if -1e-9 <= t <= 1 + 1e-9 and -1e-9 <= u <= 1 + 1e-9:
            hits.add(round(t, 8))
    return sorted(hits)


def audit(spec, plan):
    walk = next(w for w in spec["walks"] if w["name"] == "valley_rd_E_walk")
    road = Frame(spec["frames"][walk["frame"]]["centre"])
    curbs = [
        (c["name"], geom.expand(c["path"], c.get("closed", False)), c.get("closed", False))
        for c in plan["curbs"]
    ]
    rows = []
    for apron in spec["areas"]:
        if not apron["name"].startswith("apron_"):
            continue
        ring = geom.expand(apron["ring"], True)
        stations = [road.st(*p)[0] for p in ring]
        s = (min(stations) + max(stations)) / 2
        # A transverse transect from the road centre to the far sidewalk edge,
        # at the midpoint of this existing mapped apron (not an invented driveway).
        outer = max(walk["t"])
        a, b = road.xy(s, 0), road.xy(s, outer)
        hits = sorted(
            (round(t * outer, 3), name)
            for name, path, closed in curbs
            for t in segment_hits(a, b, path, closed)
        )
        rows.append(
            {
                "apron": apron["name"],
                "station_m": round(s, 2),
                "walk_span_at_station": min(walk["s"]) <= s <= max(walk["s"]),
                "walk_offsets_m": walk["t"],
                "curb_hits": [
                    {
                        "curb": name,
                        "offset_m": t,
                        "model_xy_m": [round(v, 2) for v in road.xy(s, t)],
                    }
                    for t, name in hits
                ],
                "evidence": apron.get("evidence", spec["evidence"]),
            }
        )
    return rows


def main():
    area = SCRIPTED / "streets"
    spec = json.loads((area / "network.json").read_text())
    plan = json.loads((area / "sn_roads.json").read_text())
    if plan["made_from"] != digest(area / "network.json", SCRIPTED / "network.py"):
        raise SystemExit("Generated streets plan is stale; rerun network.py before auditing.")
    print(json.dumps(audit(spec, plan), indent=2))


if __name__ == "__main__":
    main()
