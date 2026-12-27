"""For the tests of interiors: the plans of the College of Communication and Media and of what joins
it, in its own axes, everything solid on their floors, and a walker from point to point."""

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "places"))

import build_indoor  # noqa: E402  (puts blender/scripted on the path)
import geom  # noqa: E402
import rooms  # noqa: E402

AREAS = ROOT / "blender" / "scripted"
TURN = math.radians(13.66)  # the College's own axes: u along its south wall, v along its west wall


def xy(u, v):
    c, s = math.cos(TURN), math.sin(TURN)
    return c * u + s * v, c * v - s * u


def uv(p):
    c, s = math.cos(TURN), math.sin(TURN)
    return c * p[0] - s * p[1], s * p[0] + c * p[1]


def floors(area):
    plan = json.loads((AREAS / area / "interior.json").read_text())
    return sorted(build_indoor.rough.expand(plan), key=lambda f: f["level"])


def bodies(fs):
    """Everything solid on the floors as (name, ring, z0, z1)."""
    out = []
    for f in fs:
        for i in f.get("items", []):
            out += [(i["name"], *c) for c in rooms.copies(i)]
        out += [(s["name"], s["ring"], s["z0"], s["z1"]) for s in f["slabs"]]
        keep = [k["ring"] for k in f["keep_out"]]
        for w in f["walls"]:
            for p in rooms.run_pieces(w, f["floor"], f["ceiling"], keep, f["inside"]):
                c = rooms.box(p)
                out.append((w["name"], [q[:2] for q in c[:4]], p["z0"], p["z1"]))
    return out


def over(ring, x, y):
    """On the ring, or in a joint of 2 cm beside it."""
    return geom.inside(ring, x, y) or (
        min(build_indoor._seg_dist(x, y, *e) for e in rooms._edges(ring)) < 0.02
    )


def walk(bodies, z, *points, body=0.25, tall=1.75, step=0.25):
    """Walk from point to point, starting at height `z`: the height at the end. Fails where
    there is no floor, a step is too high, or something stands in the way."""
    for (u0, v0), (u1, v1) in zip(points, points[1:], strict=False):
        low, high = (
            [f(a, b) for a, b in zip(xy(u0, v0), xy(u1, v1), strict=True)] for f in (min, max)
        )
        here = [
            b
            for b in bodies
            if all(
                min(p[k] for p in b[1]) < high[k] + body and max(p[k] for p in b[1]) > low[k] - body
                for k in (0, 1)
            )
        ]
        n = math.ceil(math.dist((u0, v0), (u1, v1)) / 0.05)
        for k in range(n + 1):
            u, v = u0 + (u1 - u0) * k / n, v0 + (v1 - v0) * k / n
            x, y = xy(u, v)
            near = [
                b
                for b in here
                if geom.inside(b[1], x, y)
                or min(build_indoor._seg_dist(x, y, *e) for e in rooms._edges(b[1])) < body
            ]
            under = [b for b in near if over(b[1], x, y)]
            tops = [b[3] for b in under if b[3] <= z + step]
            assert tops, f"no floor at {u:.2f}, {v:.2f} under {z:.2f}"
            assert max(tops) > z - step, f"a drop at {u:.2f}, {v:.2f}"
            z = max(tops)
            for name, _ring, z0, z1 in near:
                inway = z0 < z + tall and z1 > z + 0.45
                assert not inway, f"{name} at {u:.2f}, {v:.2f}, {z:.2f}"
    return z
