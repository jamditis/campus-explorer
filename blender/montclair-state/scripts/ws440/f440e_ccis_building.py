# ccis_building.py (hlo-ceccis): the Center for Computing and Information Science, rebuilt whole from its photos.
# Removes every older CCIS shell part (walls, skins, window sheets, patches, roof pieces; not the Schmitt link) and
# builds one clean shell: four fronts, hip roof with the five raised bay roofs, canopies, downpipes, brackets,
# the north entrance and the one-storey annex on the west side.
# Plan: long axis and walls from the LiDAR wall outline (east, north and south planes), 46.5 x 20.4 m.
# Heights and window layout: read from the photos (ce-refs campus-refs/ccis), set to the 154 m eave and 156.8 m roof.
import math

import bmesh
import bpy
from mathutils import Vector

LINK_KEEP = "link"           # WS32x_*link* objects belong to the bridge to Schmitt Hall
EXTRA = ["QF_qe_cover_wall_windows_kept_red_UNVERIFIED", "QL_ccis_cover_wall_window_column_UNVERIFIED",
         "WS323_CCIS_SW_corner_wall_patch_above_link_UNVERIFIED"]
LINK_PEAKS = ["WS321_Schmitt_CCIS_link_upper_end_walls_UNVERIFIED", "WS327_link_E_face_white_punched_wall_PH09"]
NEED = ["Center for Computing and Information Science walls", "Center for Computing and Information Science roof (LiDAR)",
        "QF_CCIS_stucco_skin_recessed_openings_photo", "QF_CCIS_windows_red_frames_spandrels_brackets_photo",
        "QF_CCIS_entrance_lettering_photo_location_UNVERIFIED", "WS374_CCIS_high_block_E_N_walls_LIDAR_UNVERIFIED"] + EXTRA + LINK_PEAKS
for n in NEED:
    if n not in bpy.data.objects:
        raise SystemExit("ccis_building: object missing: " + n)

MATS = {"W": "Wall_stucco_mission", "R": "QF_CCIS_red_frame_photo", "P": "QF_CCIS_red_spandrel_photo",
        "D": "WS365_CCIS_deck_membrane_light_ORTHO"}
for k, n in MATS.items():
    if n not in bpy.data.materials:
        raise SystemExit("ccis_building: material missing: " + n)
    MATS[k] = bpy.data.materials[n]
# plain colours read from the photos: stone base, trim a shade under the white wall, eaves, dark blue glass
for k, n, c, r in (("B", "CCIS_base_stone_plain", (0.512, 0.423, 0.282), 0.85), ("C", "CCIS_trim_plain", (0.82, 0.80, 0.74), 0.8),
                   ("E", "CCIS_eave_red_plain", (0.36, 0.045, 0.038), 0.5), ("G", "CCIS_glass_dark_blue", (0.05, 0.085, 0.125), 0.06),
                   ("T", "MSU_roof_tile_plain_red", (0.41, 0.13, 0.068), 0.8)):     # the shared tile, shared/fronts.py roof_tile()
    m = bpy.data.materials.get(n)
    if m:
        MATS[k] = m
        continue
    m = bpy.data.materials.new(n)
    m.use_nodes = True
    bs = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
    bs.inputs['Base Color'].default_value = (*c, 1)
    bs.inputs['Roughness'].default_value = r
    m.diffuse_color = (*c, 1)
    MATS[k] = m
KEYS = list(MATS)

coll = bpy.data.objects[NEED[0]].users_collection[0]
text = bpy.data.objects["QF_CCIS_entrance_lettering_photo_location_UNVERIFIED"].data
old = [o for o in bpy.data.objects if o.type in ('MESH', 'FONT') and (o.name in EXTRA or (
       LINK_KEEP not in o.name.lower() and ('CCIS' in o.name or 'Center for Computing' in o.name)))]
n_old = len(old)
for o in old:
    bpy.data.objects.remove(o)
# two wall slivers of the link rose above its flat roof, to the old CCIS wall
for n in LINK_PEAKS:
    lob = bpy.data.objects[n]
    bm = bmesh.new()
    bm.from_mesh(lob.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if any((lob.matrix_world @ v.co).z > 146.5 for v in f.verts)], context='FACES')
    bm.to_mesh(lob.data)
    bm.free()

# ---- plan -------------------------------------------------------------------------------------------------------
Z0 = 138.2
L, DP = 46.5, 20.4                            # length (south to north), depth
A = math.atan2(39.9, 17.3)                    # long axis
U = Vector((math.cos(A), math.sin(A)))        # along the east front, south to north
V = Vector((U.y, -U.x))                       # out of the east front
O = Vector((24.4, 193.3))                     # south-east corner


def corner(u, v):
    return O + U * u + V * v


FR = {"E": (corner(0, 0), U, V), "N": (corner(L, 0), -V, U), "W": (corner(L, -DP), -U, -V), "S": (corner(0, -DP), V, -U)}

verts, faces, fmat, fuv = [], [], [], []


def face(fr, m, pts, hint, uv=None):
    """pts: (s, d, z) in a front's frame; hint: the outward direction in the same frame."""
    o, a, n = FR[fr]
    w = [Vector((*(o + a * s + n * d), Z0 + z)) for s, d, z in pts]
    h = Vector((*(a * hint[0] + n * hint[1]), hint[2]))
    nn = Vector((0, 0, 0))
    for i, p in enumerate(w):
        q = w[(i + 1) % len(w)]
        nn += Vector(((p.y - q.y) * (p.z + q.z), (p.z - q.z) * (p.x + q.x), (p.x - q.x) * (p.y + q.y)))
    if nn.dot(h) < 0:
        w.reverse()
        uv = uv[::-1] if uv else None
    i = len(verts)
    verts.extend(w)
    faces.append(tuple(range(i, i + len(w))))
    fmat.append(KEYS.index(m))
    fuv.append(uv or [(0, 0)] * len(w))


OUT = (0, 1, 0)


def rect(fr, m, s0, s1, z0, z1, d=0.0):
    if s1 - s0 > 1e-4 and z1 - z0 > 1e-4:
        face(fr, m, [(s0, d, z0), (s1, d, z0), (s1, d, z1), (s0, d, z1)], OUT)


def box(fr, m, s0, s1, d0, d1, z0, z1, sides="lrtb"):
    """A block on a wall: front at d1, back (open) at d0."""
    rect(fr, m, s0, s1, z0, z1, d1)
    if "l" in sides:
        face(fr, m, [(s0, d0, z0), (s0, d1, z0), (s0, d1, z1), (s0, d0, z1)], (-1, 0, 0))
    if "r" in sides:
        face(fr, m, [(s1, d0, z0), (s1, d1, z0), (s1, d1, z1), (s1, d0, z1)], (1, 0, 0))
    if "t" in sides:
        face(fr, m, [(s0, d0, z1), (s1, d0, z1), (s1, d1, z1), (s0, d1, z1)], (0, 0, 1))
    if "b" in sides:
        face(fr, m, [(s0, d0, z0), (s1, d0, z0), (s1, d1, z0), (s0, d1, z0)], (0, 0, -1))


class Arch:
    """The head of an opening a..b: a circular arc that springs at zs and rises by rise (0 = flat)."""

    def __init__(self, a, b, zs, rise, n=16):
        self.a, self.b, self.zs, self.rise, self.n = a, b, zs, rise, n
        self.c, self.h = (a + b) / 2, (b - a) / 2
        self.R = (self.h ** 2 + rise ** 2) / (2 * rise) if rise else 0

    def top(self, s):
        if not self.rise:
            return self.zs
        x = min(abs(s - self.c), self.h)
        return self.zs + self.rise - self.R + math.sqrt(max(self.R ** 2 - x * x, 0))

    def pts(self, s0=None, s1=None):
        s0, s1 = self.a if s0 is None else s0, self.b if s1 is None else s1
        if not self.rise:
            return [(s0, self.zs), (s1, self.zs)]
        half = math.asin(min(self.h / self.R, 1)) if self.rise <= self.h else math.pi - math.asin(self.h / self.R)
        xs = [self.c + self.R * math.sin(-half + 2 * half * i / self.n) for i in range(self.n + 1)]
        xs = [s0] + [x for x in xs if s0 + 1e-3 < x < s1 - 1e-3] + [s1]
        return [(x, self.top(x)) for x in xs]


def opening(fr, c0, c1, z0, z1, zb, ar, dep, d=0.0, m="W"):
    """A wall cell c0..c1 x z0..z1 at depth d with one opening (sill zb, head ar) and its reveals dep deep."""
    rect(fr, m, c0, ar.a, z0, z1, d)
    rect(fr, m, ar.b, c1, z0, z1, d)
    rect(fr, m, ar.a, ar.b, z0, zb, d)
    p = ar.pts()
    for (sa, za), (sb, zc) in zip(p, p[1:]):
        face(fr, m, [(sa, d, za), (sb, d, zc), (sb, d, z1), (sa, d, z1)], OUT)
        mid = (sa + sb) / 2 - ar.c
        face(fr, m, [(sa, d, za), (sb, d, zc), (sb, d - dep, zc), (sa, d - dep, za)], (-mid, 0, -1 - abs(mid)))
    for s, h in ((ar.a, 1), (ar.b, -1)):
        zt = ar.top(s)
        face(fr, m, [(s, d, zb), (s, d - dep, zb), (s, d - dep, zt), (s, d, zt)], (h, 0, 0))
    face(fr, m, [(ar.a, d, zb), (ar.b, d, zb), (ar.b, d - dep, zb), (ar.a, d - dep, zb)], (0, 0, 1))


def bar_h(fr, s0, s1, z, w, d, t, m="R"):
    rect(fr, m, s0, s1, z - w / 2, z + w / 2, d + t)
    face(fr, m, [(s0, d, z + w / 2), (s1, d, z + w / 2), (s1, d + t, z + w / 2), (s0, d + t, z + w / 2)], (0, 0, 1))
    face(fr, m, [(s0, d, z - w / 2), (s1, d, z - w / 2), (s1, d + t, z - w / 2), (s0, d + t, z - w / 2)], (0, 0, -1))


def bar_v(fr, s, z0, z1, w, d, t, m="R"):
    box(fr, m, s - w / 2, s + w / 2, d, d + t, z0, z1, "lr")


FW, MW, FT = 0.11, 0.065, 0.06    # frame width, glazing bar width, how far the frame stands off the glass


def window(fr, s0, s1, z0, head, cols, rows, d):
    """Glass, frame and bars of one window; head: an Arch (it may run past the window) or a flat height; rows: bar heights."""
    ar = head if isinstance(head, Arch) else Arch(s0, s1, head, 0)
    p = ar.pts(s0, s1)
    face(fr, "G", [(s0, d, z0), (s1, d, z0)] + [(s, d, z) for s, z in reversed(p)], OUT)
    bar_v(fr, s0 + FW / 2, z0, ar.top(s0 + FW), FW, d, FT)
    bar_v(fr, s1 - FW / 2, z0, ar.top(s1 - FW), FW, d, FT)
    bar_h(fr, s0, s1, z0 + FW / 2, FW, d, FT)
    if not ar.rise:
        bar_h(fr, s0, s1, ar.zs - FW / 2, FW, d, FT)
    else:
        for (sa, za), (sb, zc) in zip(p, p[1:]):
            def lo(s, z):
                x = s - ar.c
                zc0 = ar.zs + ar.rise - ar.R
                r = math.hypot(x, z - zc0)
                return s - x / r * FW, z - (z - zc0) / r * FW
            (ia, ja), (ib, jb) = lo(sa, za), lo(sb, zc)
            face(fr, "R", [(sa, d + FT, za), (sb, d + FT, zc), (ib, d + FT, jb), (ia, d + FT, ja)], OUT)
            face(fr, "R", [(ia, d + FT, ja), (ib, d + FT, jb), (ib, d, jb), (ia, d, ja)], (0, 0, -1))
    for i in range(1, cols):
        s = s0 + (s1 - s0) * i / cols
        bar_v(fr, s, z0, ar.top(s), MW, d, FT * 0.7)
    for z in rows:
        x0, x1 = s0, s1
        if ar.rise and z > ar.zs:
            zc0 = ar.zs + ar.rise - ar.R
            x = math.sqrt(max(ar.R ** 2 - (z - zc0) ** 2, 0))
            x0, x1 = max(s0, ar.c - x), min(s1, ar.c + x)
        bar_h(fr, x0, x1, z, MW, d, FT * 0.7)


# ---- heights above 138.2 m ------------------------------------------------------------------------------------------
BASE = 1.0                       # top of the stone base
CORN = (11.75, 12.1)              # moulding under the top storey
SOF, FAS = 15.2, 15.65            # main eave: soffit and roof edge
SOF2, FAS2 = 16.45, 16.9          # raised eaves over the tall bays
OV = 1.9                          # eave overhang
PITCH = 0.42
REC = 0.42                        # arched recess depth
BAY = 0.55                        # how far the tall bays stand forward
CAN = (3.75, 4.35)                # canopy band under a tall bay
BOT = -1.6                        # walls go below the ground


def moulding(fr, s0, s1, d=0.0, l="", r=""):
    """The two-step band under the top storey. l/r 'x': wrap past a building corner."""
    for z0, z1, p in ((CORN[0] + 0.12, CORN[1], 0.22), (CORN[0] - 0.12, CORN[0] + 0.12, 0.1)):
        a = s0 - (p if l == "x" else 0)
        b = s1 + (p if r == "x" else 0)
        box(fr, "C", a, b, d, d + p, z0, z1, "tb" + ("l" if l == "e" else "") + ("r" if r == "e" else ""))


def plinth(fr, s0, s1, d=0.0, l="", r=""):
    """Stone base and the white band on it; same end marks as moulding, 'e' = a free end."""
    for m, z0, z1, p in (("B", BOT, BASE, 0.10), ("C", BASE, BASE + 0.32, 0.07)):
        a, b = s0 - (p if l == "x" else 0), s1 + (p if r == "x" else 0)
        box(fr, m, a, b, d, d + p, z0, z1, "t" + ("l" if l == "e" else "") + ("r" if r == "e" else ""))


def pair_bay(fr, c, w, c0, c1):
    """Three storeys of paired windows in one arched recess, two square windows above the moulding."""
    a, b, mid = c - w / 2, c + w / 2, 0.22
    ar = Arch(a, b, 8.85, 2.25)
    opening(fr, c0, c1, BOT, CORN[0], BASE, ar, REC)
    g = -REC - 0.12
    box(fr, "W", c - mid, c + mid, g, -REC + 0.04, BASE, ar.top(c), "lr")          # the white pier between the windows
    for z0, z1 in ((3.35, 3.85), (7.35, 7.85)):                                      # white bands between the storeys
        for x0, x1 in ((a, c - mid), (c + mid, b)):
            box(fr, "W", x0, x1, g, -REC + 0.04, z0, z1, "tb")
    for x0, x1 in ((a, c - mid), (c + mid, b)):
        window(fr, x0, x1, BASE, 3.35, 2, [2.45], g)
        window(fr, x0, x1, 3.85, 7.35, 2, [5.6], g)
        window(fr, x0, x1, 7.85, ar, 2, [9.45], g)
    ww = w * 0.44
    top = [(c - 0.24 - ww, c - 0.24), (c + 0.24, c + 0.24 + ww)]
    opening(fr, c0, c, CORN[0], SOF, 12.35, Arch(*top[0], 14.65, 0), 0.25)
    opening(fr, c, c1, CORN[0], SOF, 12.35, Arch(*top[1], 14.65, 0), 0.25)
    for x0, x1 in top:
        window(fr, x0, x1, 12.35, 14.65, 2, [13.4], -0.25)


def bracket(fr, s, z, reach=1.15, drop=1.15, w=0.26, d=0.0):
    """A curved red timber bracket under an eave or a canopy; z: its top."""
    prof = [(0, 0), (reach, 0), (reach, -0.2 * drop), (0.72 * reach, -0.3 * drop), (0.48 * reach, -0.5 * drop),
            (0.36 * reach, -0.78 * drop), (0.3 * reach, -drop), (0, -drop)]
    for k, h in ((-1, -1), (1, 1)):
        face(fr, "E", [(s + k * w / 2, d + x, z + y) for x, y in prof], (h, 0, 0))
    for (x0, y0), (x1, y1) in zip(prof[1:-1], prof[2:]):
        face(fr, "E", [(s - w / 2, d + x0, z + y0), (s + w / 2, d + x0, z + y0), (s + w / 2, d + x1, z + y1),
                       (s - w / 2, d + x1, z + y1)], (0, abs(y1 - y0) + 0.01, -abs(x1 - x0)))


def pipe(fr, s, d=0.0, top=SOF, reach=OV - 0.25, foot=0.0):
    """A red downpipe on the wall, with the sloping piece that comes down from the gutter."""
    w, off = 0.12, 0.2
    box(fr, "E", s - w / 2, s + w / 2, d + off - w, d + off, foot, top - 0.95, "lr")
    a, b = (d + off, top - 0.95), (d + reach, top - 0.02)
    for sg, h in ((-1, -1), (1, 1)):
        face(fr, "E", [(s + sg * w / 2, a[0], a[1]), (s + sg * w / 2, b[0], b[1]), (s + sg * w / 2, b[0] - w * 1.4, b[1]),
                       (s + sg * w / 2, a[0] - w, a[1])], (h, 0, 0))
    face(fr, "E", [(s - w / 2, a[0], a[1]), (s + w / 2, a[0], a[1]), (s + w / 2, b[0], b[1]), (s - w / 2, b[0], b[1])],
         (0, 1, -1))


def tall_bay(fr, c, gw, half, ground):
    """The tall red-framed glass bay: three storeys under one arch, standing forward on a canopy."""
    a, b = c - gw / 2, c + gw / 2
    ar = Arch(a, b, 13.6, 2.2, 16)
    g = BAY - 0.34
    opening(fr, c - half, c + half, CAN[1], SOF2, CAN[1] + 0.12, ar, 0.34, BAY)
    for s, h in ((c - half, -1), (c + half, 1)):                                     # cheeks of the bay
        face(fr, "W", [(s, -0.05, CAN[0]), (s, BAY, CAN[0]), (s, BAY, SOF2), (s, -0.05, SOF2)], (h, 0, 0))
    z0 = CAN[1] + 0.12
    bands = ((7.5, 8.35), (11.5, 12.35))
    face(fr, "G", [(a, g, z0), (b, g, z0)] + [(s, g, z) for s, z in reversed(ar.pts())], OUT)
    for lo, hi in bands:
        rect(fr, "P", a, b, lo, hi, g + 0.04)
        for z in (lo, hi):
            bar_h(fr, a, b, z, 0.1, g, 0.08)
    for z in (6.0, 9.95, 13.75):
        bar_h(fr, a, b, z, MW, g, 0.06)
    bar_h(fr, a, b, z0 + 0.07, 0.14, g, 0.08)
    bar_v(fr, a + 0.07, z0, ar.top(a + 0.14), 0.14, g, 0.08)
    bar_v(fr, b - 0.07, z0, ar.top(b - 0.14), 0.14, g, 0.08)
    for i, w in ((1, MW), (2, 0.13), (3, MW)):
        s = a + gw * i / 4
        bar_v(fr, s, z0, ar.top(s), w, g, 0.07)
    p = ar.pts()
    zc0 = ar.zs + ar.rise - ar.R
    for (sa, za), (sb, zc) in zip(p, p[1:]):
        k = 1 - 0.14 / ar.R
        ia, ja, ib, jb = ar.c + (sa - ar.c) * k, zc0 + (za - zc0) * k, ar.c + (sb - ar.c) * k, zc0 + (zc - zc0) * k
        face(fr, "R", [(sa, g + 0.08, za), (sb, g + 0.08, zc), (ib, g + 0.08, jb), (ia, g + 0.08, ja)], OUT)
        face(fr, "R", [(ia, g + 0.08, ja), (ib, g + 0.08, jb), (ib, g, jb), (ia, g, ja)], (0, 0, -1))
    # canopy: a band with a moulded top edge, its underside, two brackets
    x = half + 0.12
    box(fr, "C", c - x, c + x, 0, BAY + 0.12, CAN[0], CAN[1] - 0.16, "lrb")
    box(fr, "C", c - x - 0.12, c + x + 0.12, 0, BAY + 0.26, CAN[1] - 0.16, CAN[1], "lrtb")
    for s in (c - half + 0.25, c + half - 0.25):
        bracket(fr, s, CAN[0], 0.62, 0.95, 0.26)
    ground(fr, c, half)


def ground_windows(fr, c, half):
    """Ground storey under a tall bay: two windows in the wall."""
    w = half * 0.72
    for x0, x1, c0, c1 in ((c - 0.2 - w, c - 0.2, c - half, c), (c + 0.2, c + 0.2 + w, c, c + half)):
        opening(fr, c0, c1, BOT, CAN[0], BASE, Arch(x0, x1, 3.3, 0), 0.25)
        window(fr, x0, x1, BASE, 3.3, 2, [2.45], -0.25)
    rect(fr, "B", c - half, c + half, BOT, BASE, 0.004)
    plinth(fr, c - half, c - 0.2 - w, l="", r="e")
    plinth(fr, c + 0.2 + w, c + half, l="e", r="")


def ground_entrance(fr, c, half):
    """The north entrance: a single door, the double doors and a window, all shut, under the lettered canopy."""
    f = DOOR_Z
    units = ((c - 2.75, c - 1.75, f, 1), (c - 1.05, c + 0.95, f, 2), (c + 1.65, c + 2.75, BASE, 0))
    edges = [c - half, c - 1.4, c + 1.3, c + half]
    for (x0, x1, zb, leaves), c0, c1 in zip(units, edges, edges[1:]):
        opening(fr, c0, c1, BOT, CAN[0], zb, Arch(x0, x1, 3.3, 0), 0.25)
        if not leaves:
            window(fr, x0, x1, zb, 3.3, 2, [2.45], -0.25)
            continue
        window(fr, x0, x1, zb, 3.3, 1, [], -0.25)
        bar_h(fr, x0, x1, zb + 2.3, 0.14, -0.25, 0.07)
        lw = (x1 - x0 - 0.1) / leaves
        for i in range(leaves):
            l0 = x0 + 0.05 + i * lw
            for s in (l0 + 0.09, l0 + lw - 0.09):
                bar_v(fr, s, zb, zb + 2.25, 0.16, -0.25, 0.07)
            rect(fr, "R", l0, l0 + lw, zb, zb + 0.3, -0.175)
            bar_h(fr, l0, l0 + lw, zb + 1.0, 0.14, -0.25, 0.07)
    for x0, x1, l, r in ((c - half, units[0][0], "", "e"), (units[0][1], units[1][0], "e", "e"),
                         (units[1][1], units[2][0], "e", "e"), (units[2][1], c + half, "e", "")):
        plinth(fr, x0, x1, l=l, r=r)
    rect(fr, "B", units[2][0], units[2][1], BOT, BASE, 0.004)
    for x0, x1, _, leaves in units[:2]:
        rect(fr, "B", x0, x1, BOT, DOOR_Z, 0.004)


def plain_wall(fr, s0, s1, z0=BOT, z1=SOF, d=0.0):
    rect(fr, "W", s0, s1, z0, z1, d)


def panel(fr, s0, s1, p0, p1):
    """A blank wall with one shallow sunk panel between the base and the moulding (north end)."""
    opening(fr, s0, s1, BOT, CORN[0], BASE + 0.32, Arch(p0, p1, CORN[0] - 0.75, 0), 0.08)
    rect(fr, "W", p0, p1, BASE + 0.32, CORN[0] - 0.75, -0.08)
    rect(fr, "W", s0, s1, CORN[0], SOF)


DOOR_Z = 0.42
BAYS = {"E": [], "N": [], "W": [], "S": []}    # (centre, half width) of the raised roofs


def bay(fr, c, gw, half, ground=ground_windows):
    tall_bay(fr, c, gw, half, ground)
    BAYS[fr].append((c, half))


def long_front(fr, pairs, talls, end):
    """Pair bays and tall bays in order; end: where the regular wall stops."""
    cells = sorted([(c, w, None) for c, w in pairs] + [(c, None, h) for c, h in talls])
    edge = {}
    for c, h in talls:
        edge[c] = (c - h, c + h)
    for i, (c, w, h) in enumerate(cells):
        if h:
            continue
        lo = 0.0 if i == 0 else edge[cells[i - 1][0]][1] if cells[i - 1][2] else (cells[i - 1][0] + c) / 2
        hi = end if i == len(cells) - 1 else edge[cells[i + 1][0]][0] if cells[i + 1][2] else (cells[i + 1][0] + c) / 2
        pair_bay(fr, c, w, lo, hi)
        l, r = ("x" if lo == 0.0 else ""), ("" if hi != end else "x" if end == L else "e")
        moulding(fr, lo, hi, l=l, r=r)
        plinth(fr, lo, c - w / 2, l=l, r="e")
        plinth(fr, c + w / 2, hi, l="e", r=r)
        rect(fr, "B", c - w / 2, c + w / 2, BOT, BASE, 0.004)
    for c, h in talls:
        bay(fr, c, 5.1, h)


# ---- the four fronts ----------------------------------------------------------------------------------------------
# east, to the Science Quad (s from the south corner)
STRIP = (42.85, 45.25)            # the recessed glass strip beside the north-east corner
SD = 0.55
long_front("E", [(2.78, 4.3), (14.95, 5.0), (21.0, 5.0), (27.05, 5.0), (39.45, 5.0)], [(8.6, 3.35), (33.1, 3.35)], STRIP[0])
s0, s1 = STRIP
for s, h in ((s0, 1), (s1, -1)):
    face("E", "W", [(s, 0, BASE), (s, -SD, BASE), (s, -SD, SOF), (s, 0, SOF)], (h, 0, 0))
    face("E", "B", [(s, 0.1, BOT), (s, -SD, BOT), (s, -SD, BASE), (s, 0.1, BASE)], (h, 0, 0))
x0, x1 = s0 + 0.35, s1 - 0.35
opening("E", s0, s1, BOT, CORN[0], BASE - 0.3, Arch(x0, x1, 11.0, 0), 0.2, -SD)
g = -SD - 0.2
rect("E", "G", x0, x1, BASE - 0.3, 11.0, g)
for z0, z1 in ((3.2, 3.75), (7.1, 7.65), (BASE - 0.3, BASE)):
    rect("E", "P", x0, x1, z0, z1, g + 0.04)
for z in (3.2, 3.75, 7.1, 7.65, 10.93):
    bar_h("E", x0, x1, z, 0.1, g, 0.07)
for z in (2.3, 5.5, 9.4):
    bar_h("E", x0, x1, z, MW, g, 0.05)
for s, w in ((x0 + 0.09, 0.18), ((x0 + x1) / 2, MW), (x1 - 0.09, 0.18)):
    bar_v("E", s, BASE - 0.3, 11.0, w, g, 0.07)
opening("E", s0, s1, CORN[0], SOF, 12.35, Arch(x0 - 0.1, x1 + 0.1, 14.65, 0), 0.2, -SD)
window("E", x0 - 0.1, x1 + 0.1, 12.35, 14.65, 2, [13.4], -SD - 0.2)
moulding("E", s0, s1, -SD)
plinth("E", s0, s1, -SD)
plain_wall("E", s1, L)
moulding("E", s1, L, l="e", r="x")
plinth("E", s1, L, l="e", r="x")

# north end, with the entrance (s from the north-east corner)
NC, NH = 7.7, 3.75
panel("N", 0, NC - NH, 1.2, NC - NH)
panel("N", NC + NH, DP, NC + NH, DP - 1.3)
moulding("N", 0, NC - NH, l="x")
moulding("N", NC + NH, DP, r="x")
plinth("N", 0, NC - NH, l="x")
plinth("N", NC + NH, DP, r="x")
bay("N", NC, 5.6, NH, ground_entrance)

# west side (s from the north-west corner)
long_front("W", [(3.05, 4.6), (16.35, 5.2), (23.25, 5.2), (30.15, 5.2), (43.45, 4.6)], [(9.5, 3.4), (37.0, 3.4)], L)

# south end: plain, with the two small windows over the link (s from the south-west corner)
wx0, wx1, wc0, wc1 = 8.1, 9.5, 7.0, 10.6
rect("S", "W", 0, wc0, BOT, SOF)
rect("S", "W", wc1, DP, BOT, SOF)
opening("S", wc0, wc1, BOT, CORN[0], 8.5, Arch(wx0, wx1, 10.6, 0), 0.2)
window("S", wx0, wx1, 8.5, 10.6, 2, [9.5], -0.2)
opening("S", wc0, wc1, CORN[0], SOF, 12.35, Arch(wx0, wx1, 14.65, 0), 0.2)
window("S", wx0, wx1, 12.35, 14.65, 2, [13.4], -0.2)
moulding("S", 0, DP, l="x", r="x")
plinth("S", 0, DP, l="x", r="x")

# the end of the Schmitt link: a plain white piece between its last window and the south wall
ls0, ls1, lz = 3.5, 18.0, 146.0 - Z0
box("S", "W", ls0, ls1, 0, 2.8, BOT, lz, "lr")
box("S", "B", ls0 - 0.03, ls1 + 0.03, 0, 2.8, BOT, BASE + 0.3, "lrt")
box("S", "E", ls0 - 0.1, ls1 + 0.1, 0, 2.8, lz - 0.02, lz + 0.19, "lrb")
face("S", "D", [(ls0 - 0.1, 0, lz + 0.19), (ls1 + 0.1, 0, lz + 0.19), (ls1 + 0.1, 2.8, lz + 0.19), (ls0 - 0.1, 2.8, lz + 0.19)], (0, 0, 1))

# ---- eaves and roof -----------------------------------------------------------------------------------------------
LEN = {"E": L, "W": L, "N": DP, "S": DP}
INS = 5.3                         # the tile ring's inner edge, in from the walls
ZI = FAS + (OV + INS) * PITCH     # its height


def zr(d):
    return FAS + (OV - d) * PITCH


def tile(fr, pts):
    k = math.sqrt(1 + PITCH ** 2)
    face(fr, "T", pts, (0, 0, 1), [(s, -d * k) for s, d, z in pts])


NOTCH = 0.0
for fr, n in LEN.items():
    cuts = sorted(BAYS[fr])
    low = [(-OV, OV)]
    for c, h in cuts:
        low += [(c - h, OV), (c - h, NOTCH), (c + h, NOTCH), (c + h, OV)]
    low += [(n + OV, OV)]
    tile(fr, [(s, d, zr(d)) for s, d in low] + [(n - INS, -INS, ZI), (INS, -INS, ZI)])
    runs = [-OV] + [x for c, h in cuts for x in (c - h, c + h)] + [n + OV]
    for a, b in zip(runs[::2], runs[1::2]):
        rect(fr, "E", a, b, SOF, FAS, OV)                                            # fascia
        ia, ib = (0 if a == -OV else a), (n if b == n + OV else b)
        face(fr, "E", [(a, OV, SOF), (b, OV, SOF), (ib, 0, SOF), (ia, 0, SOF)], (0, 0, -1))   # soffit
        rect(fr, "E", a - (0.09 if a == -OV else 0), b + (0.09 if b == n + OV else 0), FAS - 0.16, FAS + 0.03, OV + 0.09)   # gutter
        face(fr, "E", [(a, OV - 0.05, FAS + 0.03), (b, OV - 0.05, FAS + 0.03), (b, OV + 0.09, FAS + 0.03), (a, OV + 0.09, FAS + 0.03)], (0, 0, 1))
        face(fr, "E", [(a, OV, FAS - 0.16), (b, OV, FAS - 0.16), (b, OV + 0.09, FAS - 0.16), (a, OV + 0.09, FAS - 0.16)], (0, 0, -1))
        for s in (a, b):
            if s not in (-OV, n + OV):
                h = 1 if s == b else -1
                face(fr, "E", [(s, 0, SOF), (s, OV + 0.09, SOF), (s, OV + 0.09, FAS), (s, 0, zr(0))], (h, 0, 0))
    # the raised roof over each tall bay: a small hip roof whose ridge runs back into the main slope
    for c, h in cuts:
        x, e = h + 1.0, BAY + 1.75
        k = math.sqrt(1 + PITCH ** 2)
        zt = FAS2 + x * PITCH
        back, rb = OV - (FAS2 - FAS) / PITCH, OV - (zt - FAS) / PITCH               # where eave and ridge meet the main slope
        face(fr, "T", [(c - x, e, FAS2), (c + x, e, FAS2), (c, e - x, zt)], (0, 0, 1), [(c - x, 0), (c + x, 0), (c, x * k)])
        for sg in (-1, 1):
            face(fr, "T", [(c + sg * x, e, FAS2), (c, e - x, zt), (c, rb, zt), (c + sg * x, back, FAS2)], (0, 0, 1),
                 [(e, 0), (e - x, x * k), (rb, x * k), (back, 0)])
            face(fr, "E", [(c + sg * x, e, SOF2), (c + sg * x, e, FAS2), (c + sg * x, back, FAS2), (c + sg * x, back, SOF2)], (sg, 0, 0))
        rect(fr, "E", c - x, c + x, SOF2, FAS2, e)
        box(fr, "E", c - x - 0.09, c + x + 0.09, e - 0.05, e + 0.09, FAS2 - 0.16, FAS2 + 0.03, "lrtb")
        face(fr, "E", [(c - x, e, SOF2), (c + x, e, SOF2), (c + x, back, SOF2), (c - x, back, SOF2)], (0, 0, -1))
        for s in (c - h + 0.3, c + h - 0.3):
            bracket(fr, s, SOF2, 1.2, 1.2, 0.28, BAY)

# the flat deck inside the tile ring, a step down, with the air units
for fr, n in LEN.items():
    face(fr, "E", [(INS, -INS, ZI - 0.8), (n - INS, -INS, ZI - 0.8), (n - INS, -INS, ZI + 0.02), (INS, -INS, ZI + 0.02)], (0, -1, 0))
face("E", "D", [(INS, -INS, ZI - 0.8), (L - INS, -INS, ZI - 0.8), (L - INS, INS - DP, ZI - 0.8), (INS, INS - DP, ZI - 0.8)], (0, 0, 1))
for u, v, a, b in ((11, -10.2, 5, 4), (20, -10.2, 6, 3.2), (29.5, -10.2, 6, 4), (38, -10.2, 3.6, 5)):
    z = ZI - 0.8
    for f, pts in (((1, 0, 0), [(u + a / 2, v - b / 2), (u + a / 2, v + b / 2)]), ((-1, 0, 0), [(u - a / 2, v - b / 2), (u - a / 2, v + b / 2)]),
                   ((0, 1, 0), [(u - a / 2, v + b / 2), (u + a / 2, v + b / 2)]), ((0, -1, 0), [(u - a / 2, v - b / 2), (u + a / 2, v - b / 2)])):
        (p, q), (r, t) = pts
        face("E", "D", [(p, q, z), (r, t, z), (r, t, z + 1.0), (p, q, z + 1.0)], f)
    face("E", "D", [(u - a / 2, v - b / 2, z + 1), (u + a / 2, v - b / 2, z + 1), (u + a / 2, v + b / 2, z + 1), (u - a / 2, v + b / 2, z + 1)], (0, 0, 1))

# brackets and downpipes at the piers
for fr, ss in {"E": (0.3, 18.0, 24.0, 42.3, 46.1), "W": (0.35, 19.8, 26.7, 46.1), "N": (0.35, 20.05), "S": (0.35, 10.2, 20.05)}.items():
    for s in ss:
        bracket(fr, s, SOF)
for fr, ss in {"E": (0.62, 12.2, 18.35, 24.35, 36.7, 45.55), "W": (12.95, 20.15, 27.05, 33.4), "N": (3.6, 12.0), "S": (10.5,)}.items():
    for s in ss:
        pipe(fr, s, foot=-0.3 if fr != "S" else 8.3)

# ---- the one-storey annex on the west side (place from the entrance-end photo and the overhead view) --------------
AN, AS, AD, AH = 24.0, 32.5, 8.3, 3.5
FR["An"] = (corner(L - AN, -DP), -V, U)          # its north face, s out from the building
FR["Aw"] = (corner(L - AN, -DP - AD), -U, -V)
FR["As"] = (corner(L - AS, -DP - AD), V, -U)
for fr, n in (("An", AD), ("Aw", AS - AN), ("As", AD)):
    rect(fr, "W", 0, n, BASE, AH)
    box(fr, "B", 0, n, 0, 0.05, BOT, BASE, "t")
    box(fr, "E", -0.12 if fr != "An" else 0, n + (0.12 if fr != "As" else 0), 0, 0.12, AH, AH + 0.28, "tb")
box("An", "D", 3.0, 4.9, 0, 0.06, -0.2, 2.2, "lrt")
face("W", "D", [(AN, 0, AH + 0.2), (AS, 0, AH + 0.2), (AS, AD, AH + 0.2), (AN, AD, AH + 0.2)], (0, 0, 1))

# ---- mesh ---------------------------------------------------------------------------------------------------------
me = bpy.data.meshes.new("CCIS_building")
me.from_pydata([tuple(v) for v in verts], [], faces)
for k in KEYS:
    me.materials.append(MATS[k])
uv = me.uv_layers.new(name="UVMap")
for p, m, t in zip(me.polygons, fmat, fuv):
    p.material_index = m
    for li, c in zip(p.loop_indices, t):
        uv.data[li].uv = c
me.validate()
ob = bpy.data.objects.new("CCIS_building", me)
coll.objects.link(ob)

# lettering on the entrance canopy
text.align_x, text.align_y = 'CENTER', 'CENTER'
text.size, text.extrude = 0.3, 0.0
lt = bpy.data.objects.new("CCIS_entrance_lettering", text)
o, a, n = FR["N"]
lt.location = (*(o + a * NC + n * (BAY + 0.14)), Z0 + (CAN[0] + CAN[1] - 0.16) / 2)
lt.rotation_euler = (math.pi / 2, 0, math.atan2(a.y, a.x))
coll.objects.link(lt)
tris = sum(len(f) - 2 for f in faces)
print("FCCIS removed", n_old, "objects; built CCIS_building", len(faces), "faces", tris, "triangles")
