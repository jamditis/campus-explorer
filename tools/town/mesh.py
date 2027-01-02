"""Triangles by material and place, and a glTF binary of them. Pure: no numpy, no shapely.

Model metres: x east, y north, z up (NAVD88). The file is y up, with z = -y, as every tile of the
viewer. A material is (category, name, colour): the category (`cat` in the extras) tells the
viewer which texture to draw (viewer/surfaces.js), so the file holds no pictures and no texture
coordinates. Materials whose name starts with a kind of SHARED are one material in the file, with
the colour on the points: a city of a hundred wall colours is then a few draws for each cell. The
street is one of them: its lines and crossings are paint in the asphalt itself (AGENTS.md rule 7).
"""

import json
import math
import struct
from contextlib import contextmanager


def _hex(c):
    """sRGB '#rrggbb' as linear RGB."""
    v = [int(c[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v]


ROUGH = {"glass": 0.1, "metal": 0.5, "stone": 0.8}


# `kind_...` in a material's name -> its name in the file; `_painted_`: viewer/tone.js hasOwnPaint
SHARED = {
    "wall": "wall_{}",
    "trim": "trim_{}",
    "roof": "roof_{}",
    "house": "house_{}",
    "painted": "SW_{}_painted_{}",
    "letter": "letter_{}",  # words on signs: the site build draws them flat (flat_words.mjs)
    "church": "church_{}",  # leaded panes, which look.js lights from within after dark
}
# the street's colours: asphalt as the viewer draws it everywhere (tone.js ASPHALT.low), and paint
ROAD = {"road": "#5b5d61", "lot": "#5c5d5e", "white": "#d9d9d4", "yellow": "#c99a2e"}


NEAR = ("near", "{}")  # what only a near eye can see: the parts of a file of its own (Mesh.nearby)


class Mesh:
    """Faces in cells of `cell` metres, so that the viewer can leave out what is not in view."""

    def __init__(self, cell=200.0, place="town", mark="TOWN"):
        self.cell, self.parts, self.own, self.guess = cell, {}, None, None
        self.zones = None  # (cuts, colours of each piece, whether a source has them): parted()
        self.ways = {}  # {part: a number for each of its points}: a walk's joints, paint's wear
        self.gates = []  # (middle, the way out, width) of each way in for cars
        self.houses = []  # the houses drawn into it (houses.py), for their doors and porches
        self.words = []  # boards.Word of each word that letters.py wrote
        self.props = None  # props.Props of the place, for the plants of its beds
        self.place, self.mark = place, mark  # in the names of shared materials and of nodes

    def named(self, name, extras=None):
        """What is added next is a node of its own with this name (None: no longer)."""
        self.own = name and (name, json.dumps(extras or {}, sort_keys=True))

    @contextmanager
    def nearby(self):
        """What is added inside is so small that only a near eye sees it: it goes in the square's
        second file, which a phone never loads (square, build.py)."""
        old, self.own = self.own, NEAR
        try:
            yield
        finally:
            self.own = old

    @contextmanager
    def inferred(self, which=lambda mat: True):
        """What is added inside is a guess, or only what `which` says of its material: it goes in
        nodes of its own, with UNVERIFIED in their names."""
        old, self.guess = self.guess, lambda mat: which(mat) or bool(old and old(mat))
        try:
            yield
        finally:
            self.guess = old

    @contextmanager
    def parted(self, way, cuts, swaps, sure=True):
        """What is added inside is cut by upright planes, `cuts` metres along the unit vector `way`;
        in the piece k between them the materials of `swaps[k]` {mat: mat} change. Colours that no
        source has (`sure` false) are marked as guesses."""
        old, self.zones = self.zones, (way, [-math.inf, *cuts, math.inf], swaps, sure)
        try:
            yield
        finally:
            self.zones = old

    def _part(self, mat, x, y, sure=True):
        return self.parts.setdefault(self._key(mat, x, y, sure), ([], [], []))

    def _key(self, mat, x, y, sure=True):
        guess = bool(self.guess and self.guess(mat)) or not sure
        return mat, math.floor(x / self.cell), math.floor(y / self.cell), self.own, guess

    def poly(self, pts, mat):
        """A flat face, anticlockwise from outside."""
        if self.zones and any(mat in swap for swap in self.zones[2]):
            way, cuts, swaps, sure = self.zones
            for a, b, swap in zip(cuts, cuts[1:], swaps, strict=False):
                piece = between(pts, way, a, b)
                if len(piece) > 2:
                    self._face(piece, swap.get(mat, mat), sure or mat not in swap)
            return
        self._face(pts, mat)

    def _face(self, pts, mat, sure=True):
        n = normal(pts)
        if n is None:
            return
        pos, nrm, idx = self._part(mat, pts[0][0], pts[0][1], sure)
        k = len(pos)
        pos.extend(pts)
        nrm.extend([n] * len(pts))
        for three in triangles(pts, n):
            idx.extend(k + i for i in three)

    def tris(self, pts, faces, mat, normals=None, at=None, way=None):
        """Triangles that share points, with a normal for each point (up when none is given);
        `at`: a point in the cell they belong to, their own first one when not given; `way`: a
        number that the viewer's shader reads for them."""
        if not faces:
            return
        at = at or pts[faces[0][0]]
        pos, nrm, idx = self._part(mat, at[0], at[1])
        k = len(pos)
        if way is not None:
            row = self.ways.setdefault(self._key(mat, at[0], at[1]), [])
            row.extend([0.0] * (k - len(row)) + [way] * len(pts))
        pos.extend(pts)
        nrm.extend(normals or [(0.0, 0.0, 1.0)] * len(pts))
        for f in faces:
            idx.extend(k + i for i in f)

    def box(self, c, ux, half, z0, z1, mat, bottom=False, top=True):
        """An upright box round `c`, its length along the unit vector `ux`; `half`: half its
        length and half its width."""
        vx = (-ux[1], ux[0])
        ring = [
            (
                c[0] + ux[0] * half[0] * s + vx[0] * half[1] * t,
                c[1] + ux[1] * half[0] * s + vx[1] * half[1] * t,
            )
            for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))
        ]
        self.prism(ring, z0, z1, mat, bottom=bottom, top=top)

    def prism(self, ring, z0, z1, mat, bottom=False, top=True):
        """Walls, top and bottom of a ring, all of them looking outside."""
        n = len(ring)
        if sum(ring[i - 1][0] * ring[i][1] - ring[i][0] * ring[i - 1][1] for i in range(n)) < 0:
            ring = ring[::-1]
        for i in range(n):
            a, b = ring[i], ring[(i + 1) % n]
            self.poly([(*a, z0), (*b, z0), (*b, z1), (*a, z1)], mat)
        if top:
            self.poly([(*p, z1) for p in ring], mat)
        if bottom:
            self.poly([(*p, z0) for p in reversed(ring)], mat)

    def square(self, i, j, origin, near=None):
        """The part of cell (i, j) as a mesh, moved by `origin`: a square of the map. With
        None, all of it. `near`: True for only what a near eye sees (nearby), False without it."""
        out = Mesh(self.cell, self.place, self.mark)
        x, y = origin
        for key, (pos, nrm, idx) in self.parts.items():
            if (i is None or key[1:3] == (i, j)) and near in (None, key[3] == NEAR):
                moved = [(p[0] + x, p[1] + y, p[2]) for p in pos]
                out.parts[key] = (moved, nrm, idx)
                if key in self.ways:
                    out.ways[key] = self.ways[key]
        return out

    def triangles(self):
        return sum(len(p[2]) for p in self.parts.values()) // 3


def between(pts, way, low, high):
    """The piece of a convex face that lies from `low` to `high` metres along `way`."""
    for limit, sign in ((low, 1), (high, -1)):
        if math.isinf(limit) or not pts:
            continue
        d = [sign * (p[0] * way[0] + p[1] * way[1] - limit) for p in pts]
        out = []
        for p, q, a, b in zip(pts, [*pts[1:], pts[0]], d, [*d[1:], d[0]], strict=True):
            if a >= 0:
                out.append(p)
            if a * b < 0:
                out.append(tuple(i + (j - i) * a / (a - b) for i, j in zip(p, q, strict=True)))
        pts = out
    return pts


def normal(pts):
    """The unit normal of a flat face (Newell), None for one without area."""
    x = y = z = 0.0
    for (ax, ay, az), (bx, by, bz) in zip(pts, [*pts[1:], pts[0]], strict=True):
        x += (ay - by) * (az + bz)
        y += (az - bz) * (ax + bx)
        z += (ax - bx) * (ay + by)
    length = math.sqrt(x * x + y * y + z * z)
    return None if length < 1e-9 else (x / length, y / length, z / length)


def triangles(pts, n):
    """A flat face with the normal `n` as triangles, the numbers of their corners: a fan, or, when a
    corner turns inward, one ear after the other."""

    def turn(i, j, k):  # twice the area of three corners, below nothing when they turn inward
        (ax, ay, az), (bx, by, bz), (cx, cy, cz) = pts[i], pts[j], pts[k]
        ux, uy, uz, vx, vy, vz = bx - ax, by - ay, bz - az, cx - bx, cy - by, cz - bz
        x, y, z = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        return x * n[0] + y * n[1] + z * n[2]

    fan = [(0, i, i + 1) for i in range(1, len(pts) - 1)]
    if len(pts) == 3 or all(turn(i - 2, i - 1, i) > -1e-4 for i in range(len(pts))):
        return fan
    left, out = list(range(len(pts))), []
    while len(left) > 3:
        for at in range(len(left)):
            i, j, k = left[at - 1], left[at], left[(at + 1) % len(left)]
            if turn(i, j, k) > 1e-9 and not any(
                pts[q] not in (pts[i], pts[j], pts[k])
                and min(turn(i, j, q), turn(j, k, q), turn(k, i, q)) >= 0
                for q in left
            ):
                break
        else:
            sides = [(left[a - 1], left[a], left[(a + 1) % len(left)]) for a in range(len(left))]
            flat = [a for a, side in enumerate(sides) if abs(turn(*side)) <= 1e-9]
            if not flat:
                return fan  # its sides cross
            left.pop(flat[0])
            continue
        out.append((i, j, k))
        left.pop(at)
    return [*out, tuple(left)]


def gather(m, least=6.0):
    """Puts the parts of a kind of wall, trim or roof with less than `least` square metres in a
    square in that square's painted stone, when its box holds them: one draw less, in their own
    colour. Returns how many draws that saves."""
    groups, boxes = {}, {}
    for key, (_, _, idx) in m.parts.items():
        cat, kind = key[0][0], key[0][1].split("_")[0]
        if idx and cat not in ("", "grass", "leaf") and kind in ("wall", "trim", "roof"):
            groups.setdefault((cat, kind, *key[1:]), []).append(key)
    for group, keys in groups.items():
        points = [p for key in keys for p in m.parts[key][0]]
        boxes[group] = [(min(v), max(v)) for v in zip(*points, strict=True)]
    saved = 0
    for group, keys in groups.items():
        home = ("concrete", "trim", *group[2:])
        if group == home or home not in groups:
            continue
        if any(
            a < c - 1 or b > d + 1
            for (a, b), (c, d) in zip(boxes[group], boxes[home], strict=False)
        ):
            continue
        if any(key in m.ways for key in keys) or surface(m, keys, least) >= least:
            continue
        for key in keys:
            pos, nrm, idx = m.parts.pop(key)
            colour = key[0][2]
            to = m.parts.setdefault(
                (("concrete", f"trim_{colour[1:]}", colour), *key[1:]), ([], [], [])
            )
            idx = [len(to[0]) + k for k in idx]
            for row, more in zip(to, (pos, nrm, idx), strict=True):
                row.extend(more)
        saved += 1
    return saved


def surface(m, keys, enough):
    """The square metres of some parts; the count ends at `enough`."""
    area = 0.0
    for key in keys:
        pos, _, idx = m.parts[key]
        for k in range(0, len(idx), 3):
            a, b, c = (pos[q] for q in idx[k : k + 3])
            u, v = (
                [q - r for q, r in zip(b, a, strict=True)],
                [q - r for q, r in zip(c, a, strict=True)],
            )
            area += math.hypot(u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2],
                               u[0] * v[1] - u[1] * v[0]) / 2  # fmt: skip
            if area >= enough:
                return area
    return area


def even(colour, step=24):
    """A colour (#rrggbb) on a coarse scale: roofs that are hardly apart get one material."""
    return "#" + "".join(
        f"{min(255, round(int(colour[k : k + 2], 16) / step) * step):02x}" for k in (1, 3, 5)
    )


def write_glb(mesh, path, scene_extras=None, about="", plain=False):
    """One mesh for each material and cell; positions as floats (the packing step makes them
    small). `plain`: each colour is a material of its own and no point has a colour, as in the
    campus's tiles, so that the viewer draws the two together (viewer/parts.js)."""
    mats, mat_i, meshes, nodes, acc, views, blob = [], {}, [], [], [], [], bytearray()

    def put(data, target, count, kind, comp, lo=None, hi=None):
        while len(blob) % 4:
            blob.append(0)
        views.append(
            {"buffer": 0, "byteOffset": len(blob), "byteLength": len(data), "target": target}
        )
        blob.extend(data)
        a = {"bufferView": len(views) - 1, "componentType": comp, "count": count, "type": kind}
        if lo:
            a |= {"min": lo, "max": hi}
        acc.append(a)
        return len(acc) - 1

    joined = {}
    for part, (pos, nrm, idx) in sorted(
        mesh.parts.items(), key=lambda e: (e[0][:3], e[0][3] or (), e[0][4])
    ):
        (cat, name, colour), i, j, own, guess = part
        kind = name.split("_")[0]
        shared = kind in SHARED and SHARED[kind].format(cat, mesh.place)
        key = (cat, shared, None) if shared else (cat, name, colour)
        if shared and plain:
            key = (cat, shared, even(colour) if kind == "roof" else colour)
        if own and own != NEAR:
            i = j = 0
        row = joined.setdefault((key, i, j, own, guess), ([], [], [], [], []))
        ps, ns, cs, ix, ws = row
        way = mesh.ways.get(part)
        if way and kind not in SHARED:
            ws.extend([0.0] * (len(ps) - len(ws)) + way)
        ix.extend(k + len(ps) for k in idx)
        ps.extend(pos)
        ns.extend(nrm)
        if kind in SHARED and not plain:
            rgb = [round(65535 * v) for v in _hex(colour)]
            way = [*(way or []), *[0.0] * (len(pos) - len(way or []))]
            cs.extend((*rgb, round(65535 * (1 - v))) for v in way)  # worn paint: less than full
    for (mat, i, j, own, guess), (pos, nrm, cols, idx, ways) in joined.items():
        cat, name, colour = mat
        if mat not in mat_i:
            mat_i[mat] = len(mats)
            extras = {"cat": cat} | ({"glass": True} if cat == "glass" else {})
            base = [round(v, 4) for v in _hex(colour)] if colour else [1, 1, 1]
            pbr = {"baseColorFactor": [*base, 1], "metallicFactor": 0}
            pbr["roughnessFactor"] = ROUGH.get(cat, 0.9)
            mats.append({"name": name, "extras": extras, "pbrMetallicRoughness": pbr})
        p = [(x, z, -y) for x, y, z in pos]
        lo, hi = [min(v[k] for v in p) for k in range(3)], [max(v[k] for v in p) for k in range(3)]
        flat = [v for q in p for v in q]
        n = [v for x, y, z in nrm for v in (x, z, -y)]
        f32 = [struct.unpack("<f", struct.pack("<f", v))[0] for v in (*lo, *hi)]
        at = {
            "POSITION": put(struct.pack(f"<{len(flat)}f", *flat), 34962, len(p), "VEC3", 5126,
                            f32[:3], f32[3:]),
            "NORMAL": put(struct.pack(f"<{len(n)}f", *n), 34962, len(p), "VEC3", 5126),
        }  # fmt: skip
        if cols:
            c = [v for q in cols for v in q]
            at["COLOR_0"] = put(struct.pack(f"<{len(c)}H", *c), 34962, len(p), "VEC4", 5123)
            acc[at["COLOR_0"]]["normalized"] = True
        if ways:
            c = [round(65535 * v) for v in (*ways, *[0.0] * (len(p) - len(ways)))]
            at["_WAY"] = put(
                b"".join(struct.pack("<Hxx", v) for v in c), 34962, len(p), "SCALAR", 5123
            )
            acc[at["_WAY"]]["normalized"] = True
            views[-1]["byteStride"] = 4
        index = put(struct.pack(f"<{len(idx)}I", *idx), 34963, len(idx), "SCALAR", 5125)
        meshes.append({"primitives": [{"attributes": at, "indices": index,
                                       "material": mat_i[mat]}]})  # fmt: skip
        label = f"{name}_near" if own == NEAR else name
        label = f"{label}_UNVERIFIED" if guess else label
        said = f"{mesh.mark}_{label}_{i}_{j}"
        if own and own != NEAR:
            said = f"{own[0]}_UNVERIFIED" if guess else own[0]
        node = {"mesh": len(meshes) - 1, "name": said}
        if own and own[1] != "{}":
            node["extras"] = json.loads(own[1])
        nodes.append(node)
    scene = {"nodes": list(range(len(nodes)))} | ({"extras": scene_extras} if scene_extras else {})
    gltf = {
        "asset": {"version": "2.0", "generator": about},
        "scene": 0,
        "scenes": [scene],
        "nodes": nodes,
        "meshes": meshes,
        "materials": mats,
        "accessors": acc,
        "bufferViews": views,
        "buffers": [{"byteLength": len(blob)}],
    }
    head = json.dumps(gltf, separators=(",", ":")).encode()
    head += b" " * (-len(head) % 4)
    blob.extend(b"\0" * (-len(blob) % 4))
    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(head) + len(blob)))
        f.write(struct.pack("<I4s", len(head), b"JSON") + head)
        f.write(struct.pack("<I4s", len(blob), b"BIN\0") + blob)
