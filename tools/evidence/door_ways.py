"""Doors that a visitor cannot reach on paving, in the published tiles.

usage: python3 tools/evidence/door_ways.py DUMP_DIR [--json OUT.json]

DUMP_DIR is a triangle dump of the published tiles (tools/evidence/dump_tiles.mjs with
--no-instances). A door is an upright panel of 1.8 to 3.6 m whose material carries the word door
(doors()). Two things are asked of each:

  foot   on a 5 cm grid, the first 0.94 m before the door is paving, a step or a landing; the
         grass or the hole nearest to the door is reported when it is deeper than SLIT
  way    that paving belongs to the walk network: one can go from cell to cell of paving with
         steps of at most RISER, over an area of at least NETWORK m2

known_door_ways.json beside this file lists the doors that end in soft ground for a reason, by
place. Exits 1 when any other door has a fault, and when a known one has none any more. Needs numpy
and scipy.
"""

import argparse
import json
import re
import sys
from pathlib import Path

import ground_check
import numpy as np
from scipy import ndimage, sparse
from scipy.sparse.csgraph import connected_components

KNOWN = Path(__file__).with_name("known_door_ways.json")
CELL, FINE = 0.25, 0.05
RISER = 0.42  # two risers may fall between two cells
NETWORK = 400.0  # m2: the yard of a house is smaller, every part of the campus is larger
SLIT = 0.16  # a joint at the sill of 0.1 m is no fault
GAP = f"[s-]{{{round(SLIT / 0.08)},}}"
PAVED = {"asphalt", "concrete", "pavers", "brick", "gravel"}
SOFT_WORDS = re.compile("lawn|grass|terrain|river")
HARD_WORDS = re.compile("asphalt|walk|paver|concrete|apron|carriage|platform|brick|road")
NOT_A_FLOOR = re.compile(
    "skirt|crown|tree|leaf|shrub|plant|foliage|flower|grass|hedge|far_|bark|glass|roof|terrain|ortho"
)
# door leaves, by name; some buildings paint them in the metal of their trim
OPENING = re.compile(
    "door|kasser_maroon|chapin_white_metal|russ_frame|drop_in_red|partridge_dark_red"
    "|speech_white_metal"
)
INSIDE = re.compile("interior|roof|knob|pull")


def load(dump):
    meta = json.loads((dump / "tiles.json").read_text())
    raw = np.fromfile(dump / "tiles.bin", np.float32).reshape(-1, 3, 3)
    return meta["entries"], raw, meta["box"]


def triangles(raw, entries):
    parts = [raw[e["offset"] : e["offset"] + e["tris"]] for e in entries]
    return np.concatenate(parts) if parts else np.zeros((0, 3, 3), np.float32)


def words(entry):
    return f"{entry['mesh']} {entry['material']}".lower()


def is_paved(entry):
    """Whether a ground mesh is paving: the scripted areas say so, elsewhere its name does."""
    if ground_check.SCRIPTED.match(entry["mesh"]) and entry.get("cat"):
        return entry["cat"] in PAVED and "river" not in entry["material"]
    return bool(HARD_WORDS.search(words(entry)) and not SOFT_WORDS.search(words(entry)))


def level(t, slope=0.8):
    """The triangles one can stand on."""
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    size = np.linalg.norm(n, axis=1)
    return t[(size > 1e-6) & (np.abs(n[:, 2]) > slope * np.maximum(size, 1e-9))]


def sort_out(entries, raw):
    """Paving, soft ground, and the floors of everything else (steps, landings, porches)."""
    ground = [e for e in entries if ground_check.is_ground(e)]
    other = [
        e
        for e in entries
        if not e["instanced"] and not ground_check.is_ground(e) and not NOT_A_FLOOR.search(words(e))
    ]
    return dict(
        paved=triangles(raw, [e for e in ground if is_paved(e)]),
        soft=triangles(raw, [e for e in ground if not is_paved(e)]),
        hard=level(triangles(raw, other)),
    )


def within(t, x0, y0, x1, y1):
    lo, hi = t.min(1), t.max(1)
    return t[(hi[:, 0] > x0) & (lo[:, 0] < x1) & (hi[:, 1] > y0) & (lo[:, 1] < y1)]


class Bins:
    """Triangles by the 8 m squares they touch, to ask for those round one place."""

    SIDE = 8.0

    def __init__(self, t):
        self.t = t
        lo = np.floor(t.min(1)[:, :2] / self.SIDE).astype(int)
        hi = np.floor(t.max(1)[:, :2] / self.SIDE).astype(int)
        self.wide = np.nonzero((hi - lo).max(1) > 1)[0]
        keys, rows = [], []
        for di in (0, 1):
            for dj in (0, 1):
                ok = ((hi - lo).max(1) <= 1) & (lo[:, 0] + di <= hi[:, 0])
                ok &= lo[:, 1] + dj <= hi[:, 1]
                keys.append((lo[ok] + (di, dj)) @ (100_003, 1))
                rows.append(np.nonzero(ok)[0])
        keys, rows = np.concatenate(keys), np.concatenate(rows)
        order = np.argsort(keys, kind="stable")
        self.keys, self.rows = keys[order], rows[order]

    def near(self, x0, y0, x1, y1):
        got = [self.wide]
        for i in range(int(np.floor(x0 / self.SIDE)), int(np.floor(x1 / self.SIDE)) + 1):
            for j in range(int(np.floor(y0 / self.SIDE)), int(np.floor(y1 / self.SIDE)) + 1):
                a, b = np.searchsorted(self.keys, [i * 100_003 + j, i * 100_003 + j + 1])
                got.append(self.rows[a:b])
        return within(self.t[np.unique(np.concatenate(got))], x0, y0, x1, y1)


class Floor:
    """What a visitor stands on, on a grid of CELL: its height, whether it is hard, and the area
    of the connected paving it belongs to."""

    def __init__(self, parts, box):
        self.x0, self.y0, self.x1, self.y1 = box
        self.nx = round((self.x1 - self.x0) / CELL)
        self.ny = round((self.y1 - self.y0) / CELL)
        paved, soft = self.top(parts["paved"]), self.top(parts["soft"])
        ground = np.maximum(paved, soft)
        near = ndimage.maximum_filter(ground, 9)
        mid = parts["hard"].mean(1)
        i = np.clip(((mid[:, 0] - self.x0) / CELL).astype(int), 0, self.nx - 1)
        j = np.clip(((self.y1 - mid[:, 1]) / CELL).astype(int), 0, self.ny - 1)
        hard = self.top(parts["hard"][mid[:, 2] < near[j, i] + 2.0])
        over = (hard > ground + 0.02) & (hard < near + 2.0)
        self.z = np.where(over, hard, ground)
        self.walk = over | ((paved >= soft - 0.005) & (paved > -900))
        self.area = self.patches()

    def top(self, t):
        t = within(t, self.x0, self.y0, self.x1, self.y1)
        z = ground_check.top_surface(t, self.x0, self.y0, self.nx, self.ny, CELL)
        return np.nan_to_num(z, nan=-1e3)

    def patches(self):
        cell = np.arange(self.nx * self.ny).reshape(self.ny, self.nx)
        a, b = [], []
        for p, q in (
            (np.s_[:, :-1], np.s_[:, 1:]),
            (np.s_[:-1, :], np.s_[1:, :]),
        ):
            ok = self.walk[p] & self.walk[q] & (np.abs(self.z[p] - self.z[q]) < RISER)
            a.append(cell[p][ok])
            b.append(cell[q][ok])
        a, b = np.concatenate(a), np.concatenate(b)
        links = sparse.coo_matrix((np.ones(len(a), bool), (a, b)), shape=(cell.size,) * 2)
        patch = connected_components(links, False)[1].reshape(cell.shape)
        size = np.bincount(patch[self.walk], minlength=patch.max() + 1) * CELL * CELL
        return size[patch] * self.walk

    def at(self, grid, x, y):
        i, j = int((x - self.x0) / CELL), int((self.y1 - y) / CELL)
        return grid[j, i] if 0 <= i < self.nx and 0 <= j < self.ny else None


def panels(entries, raw):
    """Upright flat pieces the size of a door leaf, welded from the triangles of one mesh:
    x, y of the middle, sill, the direction it faces, width, tile and material."""
    out = []
    for e in entries:
        name = e["material"].lower()
        if e["instanced"] or not e["tris"] or not OPENING.search(name) or INSIDE.search(name):
            continue
        t = raw[e["offset"] : e["offset"] + e["tris"]]
        at, v = np.unique(np.round(t.reshape(-1, 3) * 50).astype(int), axis=0, return_inverse=True)
        v = v.reshape(-1, 3)
        ends = np.r_[v[:, 0], v[:, 1]], np.r_[v[:, 1], v[:, 2]]
        links = sparse.coo_matrix((np.ones(2 * len(v), bool), ends), shape=(len(at),) * 2)
        piece = connected_components(links, False)[1]
        for k in range(piece.max() + 1):
            p = at[piece == k] / 50.0
            sill, high = p[:, 2].min(), np.ptp(p[:, 2])
            if not 1.8 < high < 3.6 or len(p) < 4:
                continue
            axes = np.linalg.eigh(np.cov(p[:, :2].T))[1]
            d = p[:, :2] @ axes
            thin, wide = np.ptp(d, axis=0)
            if thin > 0.35 or not 0.45 < wide < 4:
                continue
            x, y = axes @ ((d.min(0) + d.max(0)) / 2)
            out.append((x, y, sill, axes[:, 0], wide, e["tile"][:-4], e["material"]))
    return out


def doors(entries, raw, floor, roofs):
    """One record per door at ground level, facing out; leaves side by side are one door."""
    found = []
    for x, y, sill, axis, wide, tile, material in panels(entries, raw):
        sides = []
        for n in (axis, -axis):
            z = floor.at(floor.z, x + n[0] * 0.75, y + n[1] * 0.75)
            if z is None or z < -900 or not -0.35 < sill - z < 0.6:
                continue
            under = sum(
                bool(floor.at(roofs, x + n[0] * d, y + n[1] * d)) for d in (1.5, 2.5, 3.5, 5)
            )
            sides.append((under, n))
        if not sides or min(s[0] for s in sides) == 4:
            continue  # over the ground, or indoors
        n = min(sides, key=lambda s: s[0])[1]
        face = float(np.degrees(np.arctan2(n[0], n[1])) % 360)
        for d in found:
            if (
                np.hypot(d["x"] - x, d["y"] - y) < 1.6
                and abs(d["z"] - sill) < 0.6
                and abs((d["face"] - face + 180) % 360 - 180) < 30
            ):
                break
        else:
            found.append(
                dict(x=round(float(x), 2), y=round(float(y), 2), z=round(float(sill), 2),
                     face=round(face, 1), wide=round(float(wide), 2), tile=tile, material=material)
            )  # fmt: skip
    return found


def foot(parts, door):
    """What lies before the door, every 0.08 m out from the leaf: P paving, H a step or landing,
    s soft ground, - nothing."""
    a, n = np.radians(door["face"]), 64
    out = np.array([np.sin(a), np.cos(a)])
    x0, y0, z = door["x"] - 1.6, door["y"] - 1.6, {}
    for kind, bins in parts.items():
        t = bins.near(x0, y0, x0 + 3.2, y0 + 3.2)
        t = t[(t[:, :, 2].min(1) < door["z"] + 0.35) & (t[:, :, 2].max(1) > door["z"] - 3)]
        if kind == "hard":
            t = t[t[:, :, 2].max(1) < door["z"] + 0.3]
        top = ground_check.top_surface(t, x0, y0, n, n, FINE)
        z[kind] = np.nan_to_num(top, nan=-1e3)
    row = ""
    for deep in np.arange(0.06, 0.94, 0.08):
        seen = []
        for w in np.linspace(-0.4, 0.4, 7) * door["wide"]:
            x, y = door["x"] + out[0] * deep - out[1] * w, door["y"] + out[1] * deep + out[0] * w
            i, j = int((x - x0) / FINE), int((y0 + n * FINE - y) / FINE)
            if not (0 <= i < n and 0 <= j < n):
                continue
            ground = max(z["paved"][j, i], z["soft"][j, i])
            if z["hard"][j, i] > max(ground - 0.005, -900):
                seen.append("H")
            elif ground < -900:
                seen.append("-")
            else:
                seen.append("P" if z["paved"][j, i] >= z["soft"][j, i] - 0.003 else "s")
        row += max(sorted(set(seen)), key=seen.count) if seen else "-"
    return row


def fault(door, floor, parts):
    """What is wrong at a door, or None."""
    row = door["foot"] = foot(parts, door)
    if gap := re.search(GAP, row):
        return f"{'soft ground' if 's' in gap[0] else 'nothing'} {gap.start() * 0.08:.2f} m out"
    a, area = np.radians(door["face"]), 0.0
    for deep in (0.4, 0.65, 0.9):
        x, y = door["x"] + np.sin(a) * deep, door["y"] + np.cos(a) * deep
        area = max(area, float(floor.at(floor.area, x, y) or 0))
    door["area"] = round(area, 1)
    return None if area >= NETWORK else f"paving of {area:.0f} m2 that leads nowhere"


def check(dump):
    entries, raw, box = load(dump)
    parts = sort_out(entries, raw)
    floor = Floor(parts, box)
    every = triangles(raw, [e for e in entries if not e["instanced"]])
    roofs = floor.top(level(every, 0.3)) > floor.z + 2.2
    found = doors(entries, raw, floor, roofs)
    parts = {kind: Bins(t) for kind, t in parts.items()}
    for d in found:
        d["fault"] = fault(d, floor, parts)
    return found


def judge(found, known):
    """The faults no known place explains, and the known places without a fault."""
    bad = [d for d in found if d["fault"]]

    def near(d, k):
        return np.hypot(d["x"] - k["at"][0], d["y"] - k["at"][1]) < 1.0

    new = [d for d in bad if not any(near(d, k) for k in known)]
    done = [k for k in known if not any(near(d, k) for d in bad)]
    return new, done


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("dump", type=Path)
    ap.add_argument("--json", type=Path)
    a = ap.parse_args(argv)
    found = check(a.dump)
    known = json.loads(KNOWN.read_text())["known"] if KNOWN.exists() else []
    new, done = judge(found, known)
    for d in new:
        print(f"{d['tile']} ({d['x']}, {d['y']}) face {d['face']:.0f}: {d['fault']}; {d['foot']}")
    for k in done:
        print(f"known place {k['at']} has no fault any more: take it off {KNOWN.name}")
    print(f"door ways: {len(found)} doors, {len(new)} without a way, {len(known)} known")
    if a.json:
        a.json.write_text(json.dumps(found, indent=1))
    return 1 if new or done else 0


if __name__ == "__main__":
    sys.exit(main())
