"""Susan A. Cole Hall, north gable front, rebuilt simply from the photos (sbx-cecole, Dec. 19, 2026).

Photos (refs, not in git): joe-aerial-nw.jpg, usgbc-aerial-day.jpg, usgbc-aerial-dusk-far.jpg.
- A white stucco gable wall that rises above the roof as a parapet: straight sides up to the
  eaves, a short level shoulder, then a thin light coping up the slopes. No roof hangs over it.
- One tall arched window in the middle with a dark grid, starting just over a light name band;
  under the band a glazed double door as wide as the window; one tall rectangular window with a
  dark grid and a stone lintel at each side; two black lanterns on brackets beside the door; a
  grey base course. Glass plain dark blue-grey with a flat backing just behind it (as CCIS).
- The name band reads COLE HALL in small dark letters: the photo shows the old name, COLLEGE
  HALL, in the same letters; the south front reads COLE HALL.
- The wing's long sides: three large windows each (joe-aerial-nw: the west side), old walls and windows gone.
- Cole Hall's whole roof on the rebuilt fronts' one clay tile (fronts.roof_tile).
Sizes are read from the photos against the gable's measured width (23.7 m, the published tiles):
UNVERIFIED, about 0.5 m.

Runs inside ws208/merge208.py (CHAIN): objects by exact name, no file I/O. Prints one FCOLEG line.
"""

import math

import bmesh
import bpy
from mathutils.geometry import tessellate_polygon

TAG = "FCOLEG"
F0 = (-105.2, -62.85)  # middle of the gable wall's front foot (model frame)
ANG = -13.5  # the wall's direction, degrees anticlockwise from east
HALF_W = 11.84
THICK = 0.35
ZB = 133.1  # wall foot (below the plaza)
ZG = 134.45  # plaza level at the door
Z_EAVE = 143.6  # top of the straight sides: just over the roof's eave (142.9)
SHOULDER = 0.9
Z_APEX = 150.3  # the parapet stands about 1 m over the ridge (149.3)
COPING_T, COPING_H = 0.45, 0.22  # coping width over the wall, height

DOOR = (3.0, ZG, ZG + 2.9)  # half width, bottom, top: as wide as the arched window (joe-aerial-nw)
BAND = (3.0, ZG + 3.0, ZG + 3.5)
NAME, NAME_H = "COLE HALL", 0.3  # small dark letters (the photo shows COLLEGE HALL, the old name)
ARCH = (3.0, ZG + 3.6, ZG + 9.2)  # half width, sill, spring line (radius = half width)
SIDE = ((-7.4, 1.5), (7.4, 1.5))  # (centre u, half width)
SIDE_Z = (ZG + 1.2, ZG + 7.0)
LINTEL = (0.25, 0.45)  # stone lintel over each side window: overhang each side, height
GLASS_IN = 0.22  # glass set back from the face
BAR = 0.07  # grid bar width
BACK = 0.03  # a flat dark backing just behind the glass (the viewer's glass is see-through), as CCIS
LAMP_U, LAMP_Z = 3.6, ZG + 2.4

GONE = [
    "WS6_Cole_gable_arched_window_UNVERIFIED",
    "S03_Cole_addition_gable_arched_window_E_UNVERIFIED",
    "S03_Cole_addition_gable_arched_window_W_UNVERIFIED",
    "S03_Cole_addition_gable_brackets_oxblood_UNVERIFIED",
    "COLE_add_rake_trim_bs",
    "WS7_Cole_gable_base_course_UNVERIFIED",
]
CLIP = ["TZ_Cole_north_addition_UNVERIFIED", "WS16_Cole_addition_barrel_eave_course_UNVERIFIED"]
# Cole's roof: every upward tile face takes the one clay tile of the rebuilt fronts (fronts.roof_tile)
ROOF = {
    "TZ_Cole_north_addition_UNVERIFIED": ["S03_Cole_addition_roof_tile_clay_UNVERIFIED"],
    "WS16_Cole_addition_barrel_eave_course_UNVERIFIED": ["WS16_Barrel_tile_terracotta_plain"],
    "Susan A. Cole Hall roof (LiDAR)": ["Roof_tile_or_membrane", "Eave_tile_top_soffit_under"],
    "Susan A. Cole Hall barrel tile eave course": ["Roof_barrel_tile_course"],
    "Susan A. Cole Hall hip + ridge cap tiles": ["Roof_barrel_tile_course"],
}
UP_ONLY = {"Eave_tile_top_soffit_under"}
MATS = {
    "wall": "COLE_stucco_plain_bq",
    "glass": "COLEG_glass_bluegrey_UNVERIFIED",
    "frame": "COLEG_frame_dark_matte_UNVERIFIED",  # matte: a glossy frame caught the sun as a white bar
    "base": "WS7_Cole_base_course_limestone_UNVERIFIED",
    "lamp": "WS339_Lamp_black_UNVERIFIED",
    "globe": "WS339_Lamp_globe_opal_UNVERIFIED",
    "shadow": "COLEG_window_backing_bluegrey_UNVERIFIED",
}


def need(coll, name):
    v = coll.get(name)
    if v is None:
        raise SystemExit(f"{TAG}: missing {name!r}")
    return v


a = math.radians(ANG)
U = (math.cos(a), math.sin(a))
V = (-math.sin(a), math.cos(a))


def W(u, v, z):
    """Gable frame (u along the wall, v out of it, z up) to model coordinates."""
    return (F0[0] + u * U[0] + v * V[0], F0[1] + u * U[1] + v * V[1], z)


def arch_ring(hw, z0, zs, n=24):
    """Window outline (u, z): sill corners, then the semicircle over the spring line."""
    pts = [(-hw, z0), (hw, z0)]
    pts += [(hw * math.cos(math.pi * i / n), zs + hw * math.sin(math.pi * i / n)) for i in range(n + 1)]
    return pts


def rect(u0, u1, z0, z1):
    return [(u0, z0), (u1, z0), (u1, z1), (u0, z1)]


def wall_outline():
    return [
        (-HALF_W, ZB), (HALF_W, ZB), (HALF_W, Z_EAVE), (HALF_W - SHOULDER, Z_EAVE),
        (0.0, Z_APEX), (-HALF_W + SHOULDER, Z_EAVE), (-HALF_W, Z_EAVE),
    ]


def frame(o, along, out):
    """A wall frame: (u along the wall, v out of it, z up) to model coordinates; and its out direction."""
    return (lambda u, v, z: (o[0] + u * along[0] + v * out[0], o[1] + u * along[1] + v * out[1], z)), out


class Mesh:
    def __init__(self, name, mats, fr=None):
        self.bm = bmesh.new()
        self.name = name
        self.mats = mats
        self.W, self.out = fr or (W, V)

    def face(self, pts, mat):
        vs = [self.bm.verts.new(p) for p in pts]
        f = self.bm.faces.new(vs)
        f.material_index = self.mats.index(mat)
        return f

    def flat(self, rings, v, mat, facing=1):
        """Rings (u, z) as one face set in the plane at depth v (first ring outer, rest holes),
        facing out of the wall (1) or into it (-1)."""
        flat = [[(p[0], p[1], 0.0) for p in r] for r in rings]
        pts = [p for r in flat for p in r]
        vs = [self.bm.verts.new(self.W(p[0], v, p[1])) for p in pts]
        for tri in tessellate_polygon(flat):
            f = self.bm.faces.new([vs[i] for i in tri])
            f.normal_update()
            if (f.normal.x * self.out[0] + f.normal.y * self.out[1]) * facing < 0:
                f.normal_flip()
            f.material_index = self.mats.index(mat)

    def strip(self, ring, v0, v1, mat, closed=True):
        """Faces joining a ring (u, z) at depth v0 to the same ring at v1 (reveals, edges)."""
        n = len(ring)
        for i in range(n if closed else n - 1):
            p, q = ring[i], ring[(i + 1) % n]
            w = self.W
            self.face([w(p[0], v0, p[1]), w(q[0], v0, q[1]), w(q[0], v1, q[1]), w(p[0], v1, p[1])], mat)

    def box(self, u0, u1, v0, v1, z0, z1, mat):
        c = [self.W(u, v, z) for z in (z0, z1) for v in (v0, v1) for u in (u0, u1)]
        for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
            self.face([c[i] for i in q], mat)

    def done(self, coll, recalc):
        bmesh.ops.remove_doubles(self.bm, verts=self.bm.verts, dist=1e-4)
        if recalc:  # closed pieces only
            bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        me = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(me)
        self.bm.free()
        for m in self.mats:
            me.materials.append(need(bpy.data.materials, MATS[m]))
        ob = bpy.data.objects.new(self.name, me)
        ob["evidence"] = "joe-aerial-nw, usgbc-aerial-day photos; width from the published tiles"
        coll.objects.link(ob)
        return ob


def grid(m, ring_fn, u0, u1, z0, z1, cols, rows, glass=GLASS_IN):
    """Dark bars over a window: `cols` verticals and `rows` horizontals, each clipped to the
    window's height at its place by ring_fn(u) -> top z."""
    v = -glass + 0.02
    for i in range(1, cols):
        u = u0 + (u1 - u0) * i / cols
        m.box(u - BAR / 2, u + BAR / 2, v, v + 0.05, z0, ring_fn(u), "frame")
    for j in range(1, rows):
        z = z0 + (z1 - z0) * j / rows
        m.box(u0, u1, v, v + 0.05, z - BAR / 2, z + BAR / 2, "frame")


def name_faces(m):
    """NAME in small dark letters on the name band: Blender's own font, flat, 5 mm proud of the band."""
    cu = bpy.data.curves.new("COLEG_name_tmp", "FONT")
    cu.body = NAME
    cu.size = NAME_H / 0.72  # the font's capitals stand about 0.72 of its size
    cu.align_x, cu.align_y = "CENTER", "CENTER"
    ob = bpy.data.objects.new("COLEG_name_tmp", cu)
    bpy.context.scene.collection.objects.link(ob)
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    me.calc_loop_triangles()
    zc, v = (BAND[1] + BAND[2]) / 2, 0.055
    for t in me.loop_triangles:
        f = m.face([W(-me.vertices[i].co.x, v, zc + me.vertices[i].co.y) for i in t.vertices], "frame")
        f.normal_update()
        if f.normal.x * V[0] + f.normal.y * V[1] < 0:
            f.normal_flip()
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(cu)
    bpy.data.meshes.remove(me)


def ensure_mats():
    """Cole's own glass (plain dark blue-grey), the flat backing behind it and the matte dark frames."""
    for key, rgb, rough in (("glass", (0.10, 0.13, 0.16), 0.15), ("shadow", (0.035, 0.045, 0.06), 0.6),
                            ("frame", (0.03, 0.03, 0.033), 0.8)):
        if MATS[key] not in bpy.data.materials:
            m = bpy.data.materials.new(MATS[key])
            m.use_nodes = True
            b = m.node_tree.nodes["Principled BSDF"]
            b.inputs["Base Color"].default_value = (*rgb, 1)
            b.inputs["Roughness"].default_value = rough
            m.diffuse_color = (*rgb, 1)


def build(coll):
    openings = [arch_ring(ARCH[0], ARCH[1], ARCH[2]), rect(-DOOR[0], DOOR[0], DOOR[1], DOOR[2])]
    openings += [rect(c - hw, c + hw, SIDE_Z[0], SIDE_Z[1]) for c, hw in SIDE]
    wall = Mesh("COLEG_gable_wall_UNVERIFIED", ["wall", "base"])
    outline = wall_outline()
    wall.flat([outline] + openings, 0.0, "wall")
    wall.flat([outline] + openings, -THICK, "wall", facing=-1)
    wall.strip(outline, 0.0, -THICK, "wall")
    for r in openings:  # reveals down to the glass, then on through the wall
        wall.strip(r, 0.0, -THICK, "wall")
    # coping: a thin light cap over the two slopes and the shoulders
    for s in (-1, 1):
        p0, p1 = (s * HALF_W, Z_EAVE), (s * (HALF_W - SHOULDER), Z_EAVE)
        p2 = (0.0, Z_APEX)
        for q0, q1 in ((p0, p1), (p1, p2)):
            ring = [(q0[0], q0[1]), (q1[0], q1[1]), (q1[0], q1[1] + COPING_H), (q0[0], q0[1] + COPING_H)]
            wall.flat([ring], 0.05, "base")
            wall.flat([ring], -THICK - 0.05, "base", facing=-1)
            wall.face([W(q0[0], 0.05, q0[1] + COPING_H), W(q1[0], 0.05, q1[1] + COPING_H),
                       W(q1[0], -THICK - 0.05, q1[1] + COPING_H), W(q0[0], -THICK - 0.05, q0[1] + COPING_H)], "base")
    # base course, broken at the door
    for u0, u1 in ((-HALF_W, -DOOR[0]), (DOOR[0], HALF_W)):
        wall.box(u0, u1, -0.04, 0.04, ZB, ZG + 0.55, "base")
    # name band (its letters: name_faces) and a stone lintel over each side window
    wall.box(-BAND[0], BAND[0], 0.0, 0.05, BAND[1], BAND[2], "base")
    for c, hw in SIDE:
        wall.box(c - hw - LINTEL[0], c + hw + LINTEL[0], 0.0, 0.06, SIDE_Z[1], SIDE_Z[1] + LINTEL[1], "base")
    wall_ob = wall.done(coll, recalc=True)

    win = Mesh("COLEG_gable_windows_UNVERIFIED", ["glass", "frame", "lamp", "globe", "shadow"])
    for r in openings:
        win.flat([r], -GLASS_IN, "glass")
        win.flat([r], -GLASS_IN - BACK, "shadow")  # the viewer's glass is see-through: a dark room behind it
        win.strip(r, -GLASS_IN + 0.06, -GLASS_IN, "frame")  # a thin dark frame round the glass
    hw, z0, zs = ARCH

    def arch_top(u):
        return zs + math.sqrt(max(hw * hw - u * u, 0.0))

    grid(win, arch_top, -hw, hw, z0, zs + hw, 6, 9)
    for c, w in SIDE:
        grid(win, lambda u: SIDE_Z[1], c - w, c + w, SIDE_Z[0], SIDE_Z[1], 3, 6)
    grid(win, lambda u: DOOR[2], -DOOR[0], DOOR[0], DOOR[1], DOOR[2], 4, 1)  # four leaves
    win.box(-DOOR[0], DOOR[0], -GLASS_IN + 0.02, -GLASS_IN + 0.07, DOOR[2] - 0.5, DOOR[2] - 0.43, "frame")
    for s in (-1, 1):  # wall lanterns
        u = s * LAMP_U
        win.box(u - 0.10, u + 0.10, 0.0, 0.03, LAMP_Z - 0.1, LAMP_Z + 0.45, "lamp")  # wall plate
        win.box(u - 0.03, u + 0.03, 0.03, 0.34, LAMP_Z + 0.36, LAMP_Z + 0.42, "lamp")  # bracket arm
        win.box(u - 0.02, u + 0.02, 0.28, 0.32, LAMP_Z + 0.28, LAMP_Z + 0.36, "lamp")  # its drop
        win.box(u - 0.17, u + 0.17, 0.13, 0.47, LAMP_Z + 0.20, LAMP_Z + 0.28, "lamp")  # cap
        win.box(u - 0.13, u + 0.13, 0.17, 0.43, LAMP_Z - 0.22, LAMP_Z + 0.20, "lamp")  # black lantern
        win.box(u - 0.09, u + 0.09, 0.43, 0.432, LAMP_Z - 0.16, LAMP_Z + 0.15, "globe")  # its lit front pane
    name_faces(win)
    win_ob = win.done(coll, recalc=False)
    return wall_ob, win_ob


# the wing's two long sides (photo joe-aerial-nw: three large windows on the west side; the east side
# the same, so both agree), each in its own frame: u runs from the gable's back face (0) south along the
# wall, v out of it, z up
WING = (THICK, 18.1)  # wall from u0 to u1
WING_TOP = 142.9  # the eave
WING_WIN = ((4.0, 1.9), (9.25, 1.9), (14.5, 1.9))  # (centre u, half width): large, near square
WING_Z = (ZG + 1.8, ZG + 6.6)
# glass this far in: the interior's second floor (blender/scripted/colehall) reaches 0.24 m into the wall,
# and showed as a pale bar between deeper glass and its backing
WING_GLASS = 0.12
# side: (sign of u in the gable frame, top of the base course). The ground falls about 1 m along the
# west side (the viewer, Dec. 19); the east side stands on the courtyard's beds.
WING_SIDES = {"west": (-1, 133.95), "east": (1, ZG + 0.55)}
GONE_EAST = [  # the east side's old extra mullions, stucco infill and drip stains
    "WS339_Cole_addition_E_extra_mullions_UNVERIFIED",
    "WS339_Cole_addition_E_bay1_stucco_infill_UNVERIFIED",
    "WS18_Cole_add_east_sill_drip_stains_UNVERIFIED",
]


def wing_frame(sign):
    o = (F0[0] + sign * HALF_W * U[0], F0[1] + sign * HALF_W * U[1])
    return frame(o, (-V[0], -V[1]), (sign * U[0], sign * U[1]))


def build_wing(coll):
    out = []
    for side, (sign, base) in WING_SIDES.items():
        fr = wing_frame(sign)
        holes = [rect(c - hw, c + hw, WING_Z[0], WING_Z[1]) for c, hw in WING_WIN]
        wall = Mesh(f"COLEG_wing_{side}_wall_UNVERIFIED", ["wall", "base"], fr)
        # plain rectangles round the row of windows: tessellating the outline with its holes bridged
        # the last hole with a sliver (a white bar across the window in the viewer)
        z0, z1 = WING_Z
        edges = [WING[0]] + [x for c, hw in WING_WIN for x in (c - hw, c + hw)] + [WING[1]]
        pieces = [rect(WING[0], WING[1], ZB, z0), rect(WING[0], WING[1], z1, WING_TOP)]
        pieces += [rect(edges[k], edges[k + 1], z0, z1) for k in range(0, len(edges), 2)]
        for r in pieces:
            wall.flat([r], 0.0, "wall")
            wall.flat([r], -THICK, "wall", facing=-1)
        for r in holes:
            wall.strip(r, 0.0, -THICK, "wall")
        wall.box(WING[0], WING[1], -0.04, 0.04, ZB, base, "base")
        out.append(wall.done(coll, recalc=True))
        win = Mesh(f"COLEG_wing_{side}_windows_UNVERIFIED", ["glass", "frame", "shadow"], fr)
        for r, (c, hw) in zip(holes, WING_WIN):
            win.flat([r], -WING_GLASS, "glass")
            win.strip(r, -WING_GLASS + 0.06, -WING_GLASS, "frame")
            win.flat([r], -WING_GLASS - BACK, "shadow")
            grid(win, lambda u: WING_Z[1], c - hw, c + hw, WING_Z[0], WING_Z[1], 3, 3, glass=WING_GLASS)
        out.append(win.done(coll, recalc=False))
    return out


def clip_wing(ob):
    """Drop the old long sides of the wing (their wall, glass, bars and drips) under the eave."""
    me = ob.data
    if me.users > 1:
        ob.data = me = me.copy()
    mw = ob.matrix_world
    bm = bmesh.new()
    bm.from_mesh(me)
    gone = []
    for f in bm.faces:
        c = mw @ f.calc_center_median()
        u = (c.x - F0[0]) * U[0] + (c.y - F0[1]) * U[1]
        v = (c.x - F0[0]) * V[0] + (c.y - F0[1]) * V[1]
        mat = me.materials[f.material_index].name.lower() if me.materials else ""
        if abs(u) > HALF_W - 0.5 and -WING[1] - 0.2 < v < 0.2 and c.z < WING_TOP - 0.02 and "eave" not in mat:
            gone.append(f)
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    bm.to_mesh(me)
    bm.free()
    me.update()
    return len(gone)


def clip_front(ob):
    """Drop the faces of `ob` in front of the gable wall's back face (no roof over the parapet,
    no old wall behind the new one), cut exactly at that plane. Returns the faces dropped."""
    me = ob.data
    if me.users > 1:
        ob.data = me = me.copy()
    mw, inv = ob.matrix_world, ob.matrix_world.inverted()
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.transform(mw)
    co = W(0.0, -THICK, 0.0)
    geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=(V[0], V[1], 0.0))
    back = -GLASS_IN - BACK - 0.02  # nothing may stand in a window's dark box (the eave course crosses it)
    geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=W(0.0, back, 0.0), plane_no=(V[0], V[1], 0.0))
    boxes = [(-ARCH[0], ARCH[0], ARCH[1], ARCH[2] + ARCH[0]), (-DOOR[0], DOOR[0], DOOR[1], DOOR[2])]
    boxes += [(c - hw, c + hw, SIDE_Z[0], SIDE_Z[1]) for c, hw in SIDE]
    gone = []
    for f in bm.faces:
        c = f.calc_center_median()
        v = (c.x - F0[0]) * V[0] + (c.y - F0[1]) * V[1]
        u = (c.x - F0[0]) * U[0] + (c.y - F0[1]) * U[1]
        mat = me.materials[f.material_index].name.lower() if me.materials else ""
        roofish = "roof" in mat or "barrel" in mat or "eave" in mat
        if v > -THICK + 1e-3 and (roofish or abs(u) < HALF_W + 0.05):
            gone.append(f)
        elif v > back + 1e-3 and any(u0 - 0.1 < u < u1 + 0.1 and z0 - 0.1 < c.z < z1 + 0.1 for u0, u1, z0, z1 in boxes):
            gone.append(f)
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    bm.transform(inv)
    bm.to_mesh(me)
    bm.free()
    me.update()
    return len(gone)


def roof_tile():
    """fronts.roof_tile() (hlo-workers/shared/fronts.py), the same material by name and colour:
    the merge chain runs this file alone, so it cannot import fronts."""
    name = "MSU_roof_tile_plain_red"
    if name not in bpy.data.materials:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        s = m.node_tree.nodes["Principled BSDF"]
        s.inputs["Base Color"].default_value = (0.41, 0.13, 0.068, 1)
        s.inputs["Roughness"].default_value = 0.8
        m.diffuse_color = (0.41, 0.13, 0.068, 1)
    return bpy.data.materials[name]


def retile(ob, names, tile):
    """The faces of `ob` in the materials `names` take `tile`; of a material in UP_ONLY, only those
    that face up (its soffits stay)."""
    me = ob.data
    if me.users > 1:
        ob.data = me = me.copy()
    idx = {i for i, m in enumerate(me.materials) if m and m.name in names}
    if not idx:
        raise SystemExit(f"{TAG}: no roof material {names} on {ob.name}")
    if tile.name not in [m.name for m in me.materials if m]:
        me.materials.append(tile)
    t = [m.name if m else "" for m in me.materials].index(tile.name)
    rot = ob.matrix_world.to_3x3()
    n = 0
    for p in me.polygons:
        up_only = me.materials[p.material_index].name in UP_ONLY if p.material_index in idx else False
        if p.material_index in idx and (not up_only or (rot @ p.normal).z > 0.2):
            p.material_index = t
            n += 1
    return n


# ---------------------------------------------------------------- the north side (joe-aerial-nw)
# Each face from its left end as seen from outside (east) to its right end (west), on the walls'
# own faces ("Susan A. Cole Hall walls", the 20261219b release). The two blocks are one line.
NORTH = {
    "west_block": ((-132.54, -69.73), (-159.23, -63.45), "block"),
    "west_recess": ((-122.45, -81.44), (-134.63, -78.58), "recess"),
    "east_recess": ((-86.57, -90.25), (-98.95, -87.36), "recess"),
    "east_block": ((-57.59, -87.38), (-84.42, -81.14), "block"),
}
EAVE = 142.9
BAYS = 8  # a block's bays (photo: an even rhythm of about 3.4 m)
UP = dict(hw=0.65, sash=135.4, panel=(136.8, 137.5), spring=140.7)  # tall arched upper window
LOW = (0.45, 132.9, 133.8)  # small square ground window: half width, bottom, top
MOULD, BELT = (141.65, 141.85), (134.55, 134.75)
FLOORS = ((132.5, 134.5, None), (135.8, 138.0, None), (139.0, 140.6, 0.4))  # bottom, top or spring, arch
PAIR = (0.4, 0.55)  # recess windows: half width, centre offset in the pair
OLD_WIN = ["TZ_Cole_windows_EN_UNVERIFIED", "TZ_Cole_sill_drips_EN_UNVERIFIED", "TW_Cole_windows_SW_UNVERIFIED"]
STREAKS = "Eave drip / moss streaks"  # the greenish band under the eaves: off Cole Hall (UNVERIFIED choice)


def face_frame(a, b):
    t = ((b[0] - a[0]) / math.dist(a, b), (b[1] - a[1]) / math.dist(a, b))
    return frame(a, t, (t[1], -t[0])), math.dist(a, b)


def shift(ring, du):
    return [(u + du, z) for u, z in ring]


def pane(m, ring, bars_u, bars_z, top):
    """One window drawn on the wall: a dark backing, glass, a thin dark frame and flat bars."""
    m.flat([ring], 0.015, "shadow")
    m.flat([ring], 0.03, "glass")
    us = [p[0] for p in ring]
    u0, u1, z0 = min(us), max(us), min(p[1] for p in ring)
    e = 0.06
    m.flat([rect(u0 - e, u0, z0 - e, top(u0)), ], 0.045, "frame")
    m.flat([rect(u1, u1 + e, z0 - e, top(u1))], 0.045, "frame")
    m.flat([rect(u0, u1, z0 - e, z0)], 0.045, "frame")
    for u in bars_u:
        m.flat([rect(u - BAR / 2, u + BAR / 2, z0, top(u))], 0.04, "frame")
    for z in bars_z:
        m.flat([rect(u0, u1, z - BAR / 2, z + BAR / 2)], 0.04, "frame")


def arch_top(c, hw, spring):
    return lambda u: spring + math.sqrt(max(hw * hw - (u - c) ** 2, 0.0))


def north_side(coll):
    win = Mesh("COLEG_north_windows_UNVERIFIED", ["glass", "frame", "shadow"])
    trim = []
    for key, (a, b, kind) in NORTH.items():
        fr, L = face_frame(a, b)
        win.W, win.out = fr
        t = Mesh(f"COLEG_north_trim_{key}_UNVERIFIED", ["wall"], fr)
        if kind == "block":
            for i in range(BAYS):
                c = (i + 0.5) * L / BAYS
                hw, sp = UP["hw"], UP["spring"]
                ring = shift(arch_ring(hw, UP["sash"], sp, n=8), c)
                pane(win, ring, [c], [136.1, UP["panel"][0], UP["panel"][1], 138.6, 139.7], arch_top(c, hw, sp))
                win.flat([rect(c - hw, c + hw, *UP["panel"])], 0.045, "frame")  # the dark panel between storeys
                lw, l0, l1 = LOW
                pane(win, rect(c - lw, c + lw, l0, l1), [c], [], lambda u: l1)
            t.box(0.0, L, 0.0, 0.07, *MOULD, "wall")
            t.box(0.0, L, 0.0, 0.07, *BELT, "wall")
        else:
            for g in (L / 6, L / 2, 5 * L / 6):
                for c in (g - PAIR[1], g + PAIR[1]):
                    hw = PAIR[0]
                    for z0, z1, arch in FLOORS:
                        if arch:
                            ring, top = shift(arch_ring(hw, z0, z1, n=6), c), arch_top(c, hw, z1)
                        else:
                            ring, top = rect(c - hw, c + hw, z0, z1), (lambda u, z1=z1: z1)
                        pane(win, ring, [], [(z0 + z1) / 2], top)
            for u in (0.2, L - 0.2):  # a dark downpipe in each inside corner
                win.box(u - 0.065, u + 0.065, 0.05, 0.18, 130.8, EAVE - 0.1, "frame")
        t.box(0.0, L, -0.05, 0.10, EAVE - 0.22, EAVE - 0.08, "wall")  # snow rail's sill: a thin cornice
        trim.append(t.done(coll, recalc=True))
    return [win.done(coll, recalc=False), *trim]


def clip_north():
    """The old windows and sill drips on the faces rebuilt; the eave streaks on all of Cole Hall."""
    lines = [(face_frame(a, b), a) for a, b, _k in NORTH.values()]
    dropped = 0
    for name in OLD_WIN + [o.name for o in bpy.data.objects if o.name.startswith(STREAKS)]:
        ob = need(bpy.data.objects, name)
        me = ob.data
        if me.users > 1:
            ob.data = me = me.copy()
        mw = ob.matrix_world
        bm = bmesh.new()
        bm.from_mesh(me)
        gone = []
        for f in bm.faces:
            c = mw @ f.calc_center_median()
            if name.startswith(STREAKS):
                hit = -170 < c.x < -55 and -135 < c.y < -60
            else:
                hit = False
                for ((_w, out), L), a in lines:
                    d = (c.x - a[0]) * out[0] + (c.y - a[1]) * out[1]
                    along = (c.x - a[0]) * -out[1] + (c.y - a[1]) * out[0]
                    hit |= abs(d) < 1.2 and -0.3 < along < L + 0.3
            if hit:
                gone.append(f)
        bmesh.ops.delete(bm, geom=gone, context="FACES")
        bm.to_mesh(me)
        bm.free()
        me.update()
        dropped += len(gone)
    return dropped


def main():
    ref = need(bpy.data.objects, CLIP[0])
    coll = ref.users_collection[0]
    for n in GONE:
        bpy.data.objects.remove(need(bpy.data.objects, n))
    clipped = {n: clip_front(need(bpy.data.objects, n)) for n in CLIP}
    wing_gone = clip_wing(need(bpy.data.objects, CLIP[0]))
    for n in GONE_EAST:
        bpy.data.objects.remove(need(bpy.data.objects, n))
    ensure_mats()
    wall, win = build(coll)
    wing = build_wing(coll)
    north_gone = clip_north()
    north = north_side(coll)
    tile = roof_tile()
    retiled = sum(retile(need(bpy.data.objects, n), m, tile) for n, m in ROOF.items())
    tris = sum(len(p.vertices) - 2 for o in (wall, win, *wing, *north) for p in o.data.polygons)
    print(f"{TAG} removed {len(GONE)} objects, clipped {clipped}, wing sides -{wing_gone} faces, north side -{north_gone} faces, new {tris} triangles, "
          f"{retiled} roof faces to {tile.name}", flush=True)


main()
