"""The windows of a rough interior's shell, from the published tiles, into its plan.

    node tools/evidence/dump_tiles.mjs DUMP X0 Y0 X1 Y1 models/main    (the outline's box)
    python3 tools/evidence/windows.py blender/scripted/<area>/interior.json NAME DUMP [DATE]

Takes the clear glass of the other models (the viewer's rule: a material named glass or glazing
that is not frosted, dark, opal or a screen; `viewer/cat.js` isClearGlass), standing upright within
REACH of the plan's outline, and lays each pane on the nearest side of the outline: its stretch
along that side and its height. Panes on one side that touch along it and in height are one window.
The plan's rough entry gets `windows` ([{at, to, z0, z1}], model metres, NAVD88) and
`windows_evidence`; `rough.py` cuts each into the lining on every level it reaches, so a window
shows the room behind it. It also gets `walls` ([{at, to, wall}], one per side of the outline)
and `walls_evidence`: how far in the shell's facade stands along each side, so the lining
stands BEHIND past it there (rough.py `side_walls`). A side's facade is the median depth of the
facade a level probe meets going in square to the side (the deepest upright surface within
SKIN past the first), every STEP metres along
it at PROBE heights over every level (a recessed door, one deep bay or a level 1 below grade
does not move the whole side); sides that turn less than STRAIGHT degrees from each other are one
facade and share one wall,
and never less than the median depth of the side's window glass.
A side whose facade lies deeper than rough.WALL_CAP is capped there and named: its outline does
not follow the shell, and the plan's outline should. A side the probe never meets keeps the
entry's `wall`.
"""

from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender" / "scripted"))
import rough  # noqa: E402

GLASS = re.compile(r"(?i)glass|glaz")
NOT_CLEAR = re.compile(
    r"(?i)screen|monitor|lens|frost|opal|dark|fibreglass|fiberglass|mirror|led\b|_tv_|tvm|lamp"
)
REACH = 1.5  # metres: glass this near the outline is the shell's
UPRIGHT = 0.3  # |normal z| under this: an upright pane
JOIN = 0.2  # metres: panes this near along the side and in height are one window
BEHIND = 0.2  # metres: the lining stands this far behind the shell's facade
STEP = 0.5  # metres between probes along a side
PROBE = (0.8, 2.0)  # metres over each level's floor at which the probes run
OUT = 1.0  # metres outside the outline where a probe starts (a facade may stand proud of it)
SKIN = 0.6  # metres behind a probe's first hit that still belong to the facade (its thickness,
# reveals, frames, glass): the probe reads the deepest surface within it
CAP = rough.WALL_CAP  # metres: a side's wall is never deeper than this
SEEN = 2 * CAP  # metres: probes see this far in, so a facade past the cap is capped and named
STRAIGHT = 3.0  # degrees: sides that turn less than this from each other are one facade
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
    """(side, s0, s1, z0, z1, depth) of every upright clear-glass triangle within REACH outside
    `ring` or CAP inside it; depth is how far inside the side it stands (0 outside)."""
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
            if d > (CAP if _inside(ring, cx, cy) else REACH):
                continue
            a, b = ring[k], ring[(k + 1) % len(ring)]
            n = math.dist(a, b)
            along = [
                ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / n for p in tri
            ]
            s0, s1 = float(max(0.0, min(along))), float(min(n, max(along)))
            inner = d if _inside(ring, cx, cy) else 0.0
            out.append((k, s0, s1, float(tri[:, 2].min()), float(tri[:, 2].max()), inner))
    return out


def shell(dump: Path):
    """The other models' upright triangles (n x 3 x 3), window units included (a probe reads their
    glass and frame, and SKIN keeps it out of the little rooms behind them); not the scripted
    build (its interiors and ground)."""
    meta = json.loads((dump / "tiles.json").read_text())["entries"]
    raw = np.fromfile(dump / "tiles.bin", np.float32).reshape(-1, 3, 3)
    parts = [
        raw[e["offset"] : e["offset"] + e["tris"]] for e in meta if not e["tile"].startswith("sw_")
    ]
    tri = np.concatenate(parts) if parts else np.zeros((0, 3, 3), np.float32)
    nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    size = np.linalg.norm(nrm, axis=1)
    keep = (size > 1e-6) & (np.abs(nrm[:, 2]) < UPRIGHT * np.maximum(size, 1e-12))
    return tri[keep].astype(np.float64)


def side_depths(tri, ring, z):
    """For each side of `ring` (anticlockwise or not), the median depth inside it of the facade
    (_ray) met by level probes square to the side, every STEP metres along it at the
    heights and stretches `z[k]` of side k (probe_heights); None where no probe meets one
    within SEEN. Probes start OUT metres outside. Sides of one facade (facades()) pool their
    probes and share one depth."""
    ccw = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1], strict=True)) > 0
    out = []
    for k, (a, b) in enumerate(zip(ring, ring[1:] + ring[:1], strict=True)):
        n = math.dist(a, b)
        u = ((b[0] - a[0]) / n, (b[1] - a[1]) / n)
        inward = (-u[1], u[0]) if ccw else (u[1], -u[0])
        lo = np.minimum.reduce([np.array(a) - SEEN - OUT, np.array(b) - SEEN - OUT])
        hi = np.maximum.reduce([np.array(a) + SEEN + OUT, np.array(b) + SEEN + OUT])
        tmin, tmax = tri[:, :, :2].min(1), tri[:, :, :2].max(1)
        near = tri[np.all(tmax >= lo, 1) & np.all(tmin <= hi, 1)]
        hits = []
        for s in np.arange(STEP / 2, n, STEP):
            for h, lo, hi in z[k]:
                if not lo <= s <= hi:
                    continue
                o = np.array(
                    [a[0] + u[0] * s - inward[0] * OUT, a[1] + u[1] * s - inward[1] * OUT, h]
                )
                t = _ray(near, o, np.array([inward[0], inward[1], 0.0]))
                if t is not None and t <= SEEN + OUT:
                    hits.append(t - OUT)
        out.append(hits)
    # sides of one facade (OSM splits a straight front with a slight kink) share one depth
    group = facades(ring)
    pooled = {}
    for k, hits in enumerate(out):
        pooled.setdefault(group[k], []).extend(hits)
    return [
        float(np.median(pooled[group[k]])) if pooled[group[k]] else None for k in range(len(ring))
    ]


def facades(ring):
    """A facade number for each side of `ring`: consecutive sides that turn less than STRAIGHT
    degrees from each other are one facade."""
    n = len(ring)
    turns = []
    for k in range(n):
        a, b, c = ring[k - 1], ring[k], ring[(k + 1) % n]
        h1 = math.atan2(b[1] - a[1], b[0] - a[0])
        h2 = math.atan2(c[1] - b[1], c[0] - b[0])
        turns.append(abs((h2 - h1 + math.pi) % (2 * math.pi) - math.pi) < math.radians(STRAIGHT))
    if all(turns):
        return [0] * n
    start = turns.index(False)  # a real corner: number the facades from there
    out, g = [0] * n, -1
    for i in range(n):
        k = (start + i) % n
        if not turns[k]:  # side k starts at a real corner
            g += 1
        out[k] = g
    return out


def probe_heights(r, ring):
    """For each side of `ring` (the outline), where its probes run: [(height, s0, s1), ...],
    PROBE over the floor of each level, along the stretch s0..s1 of the side (metres from its
    start) that the level's own outline has on it (a block set back from the side says nothing
    about that side's facade)."""
    out = []
    for a, b in zip(ring, ring[1:] + ring[:1], strict=True):
        n = math.dist(a, b)
        u = ((b[0] - a[0]) / n, (b[1] - a[1]) / n)
        runs = []
        for lv in r["levels"]:
            own = [tuple(p[:2]) for p in lv.get("outline", ring)]
            for p, q in zip(own, own[1:] + own[:1], strict=True):
                if rough.lies_along((p, q), (a, b)) or rough.lies_along((a, b), (p, q)):
                    t = sorted((v[0] - a[0]) * u[0] + (v[1] - a[1]) * u[1] for v in (p, q))
                    for h in PROBE:
                        if lv["floor"] + h < r["roof"]:
                            runs.append((lv["floor"] + h, max(0.0, t[0]), min(n, t[1])))
        out.append(runs)
    return out


def _ray(tri, o, d):
    """Distance along the ray o + t d to the facade it meets: the deepest triangle of `tri` it
    meets within SKIN past the nearest (t > 0), or None (Moller-Trumbore, all at once)."""
    if not len(tri):
        return None
    e1, e2 = tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    p = np.cross(d, e2)
    det = (e1 * p).sum(1)
    ok = np.abs(det) > 1e-12
    inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
    s = o - tri[:, 0]
    uu = (s * p).sum(1) * inv
    q = np.cross(s, e1)
    vv = (q * d).sum(1) * inv
    t = (q * e2).sum(1) * inv
    hit = ok & (uu >= 0) & (vv >= 0) & (uu + vv <= 1) & (t > 1e-6)
    if not hit.any():
        return None
    ts = t[hit]
    return float(ts[ts <= ts.min() + SKIN].max())


def walls(ring, depths, found, kept):
    """[{at, to, wall}] per side of `ring`, and the sides capped at CAP: each side's facade depth
    (`depths`, or the median depth of the glass of its windows (`kept`, from windows()) when
    that lies deeper) plus BEHIND."""
    by_side = {}
    for p in found:  # the glass of the windows kept (a door's glass in a recess is not one)
        if any(
            w[0] == p[0] and p[1] < w[2] and p[2] > w[1] and p[3] < w[4] and p[4] > w[3]
            for w in kept
        ):
            by_side.setdefault(p[0], []).append(p[5])
    # the median, not the deepest: the lining opens behind every window, so one recessed window
    # still shows (its recess reads as a deeper reveal), while the glass of a block set back from
    # the side (CCIS's east face, levels 2 to 4) must not move the whole side
    group, pooled = facades(ring), {}
    for k, v in by_side.items():
        pooled.setdefault(group[k], []).extend(v)
    glass = {k: float(np.median(pooled[group[k]])) for k in range(len(ring)) if group[k] in pooled}
    out, capped = [], []
    for k, (a, b) in enumerate(zip(ring, ring[1:] + ring[:1], strict=True)):
        if depths[k] is None and k not in glass:
            continue
        w = max(depths[k] or 0.0, glass.get(k, 0.0), 0.0) + BEHIND
        if w > CAP:
            w = CAP
            capped.append(k)
        out.append(
            {
                "at": [round(a[0], 2), round(a[1], 2)],
                "to": [round(b[0], 2), round(b[1], 2)],
                "wall": round(w, 2),
            }
        )
    return out, capped


def _inside(ring, x, y):
    hit = False
    for (ax, ay), (bx, by) in zip(ring, ring[1:] + ring[:1], strict=True):
        if (ay > y) != (by > y) and x < ax + (y - ay) * (bx - ax) / (by - ay):
            hit = not hit
    return hit


def windows(ring, found, kept=None):
    """Panes joined into windows on each side: [{at, to, z0, z1}], in ring order. `kept`, when
    given, gets each window as (side, s0, s1, z0, z1)."""
    out = []
    for k in sorted({p[0] for p in found}):
        boxes = sorted([list(p[1:5]) for p in found if p[0] == k])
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
            if kept is not None:
                kept.append((k, s0, s1, z0, z1))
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
    found = panes(dump, ring)
    kept = []
    r["windows"] = windows(ring, found, kept)
    depths = side_depths(shell(dump), ring, probe_heights(r, ring))
    r["walls"], capped = walls(ring, depths, found, kept)
    r["windows_evidence"] = (
        f"tools/evidence/windows.py on {date}: the clear glass of the shell within {REACH} m "
        f"outside the outline or {CAP} m inside it, panes within {JOIN} m joined"
    )
    r["walls_evidence"] = (
        f"tools/evidence/windows.py on {date}: per side, the median depth of the shell's facade "
        f"(the deepest upright surface within {SKIN} m past the first) met by level probes "
        f"every {STEP} m at {PROBE} m over each level, or the median depth of the side's "
        f"window glass when deeper, plus {BEHIND} m"
        + (
            f"; sides {capped} capped at {CAP} m (the outline does not follow the shell)"
            if capped
            else ""
        )
    )
    for k in capped:
        print(
            f"{plan_file}: {name}: side {k} {ring[k]}-{ring[(k + 1) % len(ring)]} capped at {CAP} m"
        )
    plan_file.write_text(json.dumps(plan, indent=1, ensure_ascii=False) + "\n")
    print(f"{plan_file}: {name}: {len(r['windows'])} windows, {len(r['walls'])} side walls")


if __name__ == "__main__":
    main(sys.argv[1:])
