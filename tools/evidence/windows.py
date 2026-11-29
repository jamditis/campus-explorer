"""The windows of a rough interior's shell, from the published tiles, into its plan.

    node tools/evidence/dump_tiles.mjs DUMP X0 Y0 X1 Y1 models/main    (the outline's box)
    python3 tools/evidence/windows.py blender/scripted/<area>/interior.json NAME DUMP [DATE]

Takes the clear glass of the other models (the viewer's rule: a material named glass or glazing
that is not frosted, dark, opal or a screen; `viewer/cat.js` isClearGlass), standing upright within
REACH of the plan's outline, and lays each pane on the nearest side of the outline: its stretch
along that side and its height. Panes on one side that touch along it and in height are one window.
The plan's rough entry gets `windows` ([{at, to, z0, z1}], model metres, NAVD88) and
`windows_evidence`; `rough.py` cuts each into the lining on every level it reaches, so a window
shows the room behind it. A plan with no `wall` (outline to the lining) gets one BEHIND past the
deepest upright surface of the shell within REACH of the outline (recessed bays, frames, panes),
so the lining does not stand in or before the facade; a plan's own `wall` stays, and the evidence
names the depth either way.
"""

from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

import numpy as np

GLASS = re.compile(r"(?i)glass|glaz")
NOT_CLEAR = re.compile(
    r"(?i)screen|monitor|lens|frost|opal|dark|fibreglass|fiberglass|mirror|led\b|_tv_|tvm|lamp"
)
REACH = 1.5  # metres: glass this near the outline is the shell's
UPRIGHT = 0.3  # |normal z| under this: an upright pane
JOIN = 0.2  # metres: panes this near along the side and in height are one window
BEHIND = 0.2  # metres: the lining stands this far behind the shell's deepest facade surface
MIN = 0.3  # metres: narrower or lower windows are left out


def _side(ring, x, y):
    """(side index, distance along it, distance off it) of the side of `ring` nearest (x, y)."""
    best = None
    for k, (a, b) in enumerate(zip(ring, ring[1:] + ring[:1], strict=True)):
        vx, vy = b[0] - a[0], b[1] - a[1]
        n = math.hypot(vx, vy)
        t = max(0.0, min(n, ((x - a[0]) * vx + (y - a[1]) * vy) / n))
        d = math.hypot(x - a[0] - vx * t / n, y - a[1] - vy * t / n)
        if best is None or d < best[2]:
            best = (k, t, d)
    return best


def panes(dump: Path, ring):
    """(side, s0, s1, z0, z1) of every upright clear-glass triangle within REACH of `ring`."""
    meta = json.loads((dump / "tiles.json").read_text())["entries"]
    raw = np.fromfile(dump / "tiles.bin", np.float32).reshape(-1, 3, 3)
    out = []
    for e in meta:
        if e["tile"].startswith("sw_in_"):  # the interiors themselves
            continue
        if not GLASS.search(e["material"]) or NOT_CLEAR.search(e["material"]):
            continue
        for tri in raw[e["offset"] : e["offset"] + e["tris"]]:
            nrm = np.cross(tri[1] - tri[0], tri[2] - tri[0])
            size = np.linalg.norm(nrm)
            if size < 1e-6 or abs(nrm[2]) / size > UPRIGHT:
                continue
            cx, cy = tri[:, 0].mean(), tri[:, 1].mean()
            k, _s, d = _side(ring, cx, cy)
            if d > REACH:
                continue
            a, b = ring[k], ring[(k + 1) % len(ring)]
            n = math.dist(a, b)
            along = [
                ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / n for p in tri
            ]
            s0, s1 = float(max(0.0, min(along))), float(min(n, max(along)))
            out.append((k, s0, s1, float(tri[:, 2].min()), float(tri[:, 2].max())))
    return out


def depth(dump: Path, ring, z0, z1):
    """How far inside `ring` the shell's upright surfaces reach, within REACH of it, between the
    heights z0 and z1 (metres): the facade's deepest recess, frame or pane."""
    meta = json.loads((dump / "tiles.json").read_text())["entries"]
    raw = np.fromfile(dump / "tiles.bin", np.float32).reshape(-1, 3, 3)
    deepest = 0.0
    for e in meta:
        # the scripted build (its interiors and ground) and instanced window units, whose little
        # rooms stand in for the rooms behind them
        if e["tile"].startswith("sw_") or e["instanced"]:
            continue
        for tri in raw[e["offset"] : e["offset"] + e["tris"]]:
            nrm = np.cross(tri[1] - tri[0], tri[2] - tri[0])
            size = np.linalg.norm(nrm)
            cx, cy, cz = (float(v) for v in tri.mean(axis=0))
            if size < 1e-6 or abs(nrm[2]) / size > UPRIGHT or not z0 <= cz <= z1:
                continue
            if not _inside(ring, cx, cy):
                continue
            d = _side(ring, cx, cy)[2]
            if d < REACH:
                deepest = max(deepest, d)
    return deepest


def _inside(ring, x, y):
    hit = False
    for (ax, ay), (bx, by) in zip(ring, ring[1:] + ring[:1], strict=True):
        if (ay > y) != (by > y) and x < ax + (y - ay) * (bx - ax) / (by - ay):
            hit = not hit
    return hit


def windows(ring, found):
    """Panes joined into windows on each side: [{at, to, z0, z1}], in ring order."""
    out = []
    for k in sorted({p[0] for p in found}):
        boxes = sorted([list(p[1:]) for p in found if p[0] == k])
        merged = True
        while merged:  # join until no two boxes touch
            merged = False
            for i in range(len(boxes)):
                for j in range(i + 1, len(boxes)):
                    a, b = boxes[i], boxes[j]
                    if (
                        a[0] <= b[1] + JOIN
                        and b[0] <= a[1] + JOIN
                        and a[2] <= b[3] + JOIN
                        and b[2] <= a[3] + JOIN
                    ):
                        boxes[i] = [
                            min(a[0], b[0]),
                            max(a[1], b[1]),
                            min(a[2], b[2]),
                            max(a[3], b[3]),
                        ]
                        del boxes[j]
                        merged = True
                        break
                if merged:
                    break
        a, b = ring[k], ring[(k + 1) % len(ring)]
        n = math.dist(a, b)
        u = ((b[0] - a[0]) / n, (b[1] - a[1]) / n)
        for s0, s1, z0, z1 in sorted(boxes):
            if s1 - s0 < MIN or z1 - z0 < MIN:
                continue
            out.append(
                {
                    "at": [round(a[0] + u[0] * s0, 2), round(a[1] + u[1] * s0, 2)],
                    "to": [round(a[0] + u[0] * s1, 2), round(a[1] + u[1] * s1, 2)],
                    "z0": round(z0, 2),
                    "z1": round(z1, 2),
                }
            )
    return out


def main(argv):
    plan_file, name, dump = Path(argv[0]), argv[1], Path(argv[2])
    date = argv[3] if len(argv) > 3 else "the published tiles"
    plan = json.loads(plan_file.read_text())
    (r,) = [r for r in plan["rough"] if r["name"] == name]
    ring = [tuple(p[:2]) for p in r["outline"]]
    r["windows"] = windows(ring, panes(dump, ring))
    levels = [lv["floor"] for lv in r["levels"]]
    deep = depth(dump, ring, levels[0], r["roof"])
    r.setdefault("wall", round(deep + BEHIND, 2))
    r["windows_evidence"] = (
        f"tools/evidence/windows.py on {date}: the clear glass of the shell within {REACH} m "
        f"of the outline, panes within {JOIN} m joined; the facade reaches {deep:.2f} m inside the "
        f"outline (a plan with no wall of its own gets {BEHIND} m more)"
    )
    plan_file.write_text(json.dumps(plan, indent=1, ensure_ascii=False) + "\n")
    print(f"{plan_file}: {name}: {len(r['windows'])} windows")


if __name__ == "__main__":
    main(sys.argv[1:])
