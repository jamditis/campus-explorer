# FNORTH11 Bohn Hall: windows on the east, north and south faces (main .blend, tile t_1_2).
#
# Bohn's west faces have a window grid (VW_/WA_/WB_ ..._glass, piers, reveals), but every other face of
# the base and the tower levels was blank white wall, so from the campus side the tower read as a
# windowless block. The photos (Commons frontal view from the plaza, Montclarion exteriors) show rows
# of dark windows on every face. This script adds a dark pane per bay and storey on each blank wall
# face, at the row heights the west grid already uses, 4 cm proud of the wall, into the existing
# west glass mesh (same material: no new material, texture or draw call).
#
# Window width 2.4 m on a 3.2 m bay, centred on each face: UNVERIFIED (from the west grid's panes).
# Run in the main .blend (CHAIN). Prints one line starting with FNORTH11.
import os
import json
import bpy
import bmesh
from mathutils import Vector

WALLS = [
    "TK_Bohn_Hall_232853538_base_UNVERIFIED",
    "TL_Bohn_Hall_L2_0_rect_UNVERIFIED",
    "TL_Bohn_Hall_L3_0_rect_UNVERIFIED",
    "TL_Bohn_Hall_L4_0_rect_UNVERIFIED",
]
GLASS = [
    "VW_Bohn_W_glass_UNVERIFIED",
    "WA_Bohn_S_wing_W_glass_UNVERIFIED",
    "WB_Bohn_N_wing_W_glass_UNVERIFIED",
]
TARGET = "VW_Bohn_W_glass_UNVERIFIED"
WALL_MAT = "TM_Bohn_wall_v2_UNVERIFIED"
WIDE, BAY, PROUD, EDGE = 2.4, 3.2, 0.04, 0.6

for n in WALLS + GLASS:
    if n not in bpy.data.objects:
        raise SystemExit("FNORTH11 missing object " + n)

# the west grid's storey rows (bottom, top) and its glass points (to leave faces that have windows)
rows, glass_pts = set(), []
for n in GLASS:
    ob = bpy.data.objects[n]
    mw = ob.matrix_world
    for p in ob.data.polygons:
        vs = [mw @ ob.data.vertices[i].co for i in p.vertices]
        glass_pts += vs
        z0, z1 = min(v.z for v in vs), max(v.z for v in vs)
        if z1 - z0 > 1.2 and abs((mw.to_3x3() @ p.normal).z) < 0.2:
            rows.add((round(z0, 2), round(z1, 2)))
merged = []
for r in sorted(rows):  # the three grids round a row slightly differently: one row per storey
    if merged and abs(r[0] - merged[-1][0]) < 0.3:
        continue
    merged.append(r)
rows = merged
if len(rows) < 10:
    raise SystemExit("FNORTH11 found only %d window rows" % len(rows))

quads, faces_done, faces_skipped = [], 0, 0
for n in WALLS:
    ob = bpy.data.objects[n]
    mw = ob.matrix_world
    slots = [i for i, s in enumerate(ob.material_slots) if s.material and s.material.name == WALL_MAT]
    for p in ob.data.polygons:
        if p.material_index not in slots:
            continue
        nrm = (mw.to_3x3() @ p.normal).normalized()
        if abs(nrm.z) > 0.2:
            continue
        nrm = Vector((nrm.x, nrm.y, 0)).normalized()
        u = Vector((-nrm.y, nrm.x, 0))
        vs = [mw @ ob.data.vertices[i].co for i in p.vertices]
        ss = [v.dot(u) for v in vs]
        s0, s1 = min(ss), max(ss)
        z0, z1 = min(v.z for v in vs), max(v.z for v in vs)
        length = s1 - s0
        if length < WIDE + 2 * EDGE or z1 - z0 < 2.5:
            continue
        a = vs[ss.index(s0)]
        plane = a.dot(nrm)
        # a face the west grid already covers: glass within 1 m in front of it, over its span
        near = sum(1 for g in glass_pts if -0.2 < g.dot(nrm) - plane < 1.0 and s0 < g.dot(u) < s1 and z0 < g.z < z1)
        if near >= 4:
            faces_skipped += 1
            continue
        nb = int((length - 2 * EDGE + (BAY - WIDE)) // BAY)
        if nb < 1:
            continue
        start = s0 + (length - (nb * BAY - (BAY - WIDE))) / 2
        base = a - u * a.dot(u) + nrm * PROUD  # a point on the pane plane at s = 0
        base.z = 0
        faces_done += 1
        for r0, r1 in rows:
            if r0 < z0 + 0.3 or r1 > z1 - 0.3:
                continue
            for k in range(nb):
                sa = start + k * BAY
                sb = sa + WIDE
                quads.append([base + u * sa + Vector((0, 0, r0)), base + u * sb + Vector((0, 0, r0)),
                              base + u * sb + Vector((0, 0, r1)), base + u * sa + Vector((0, 0, r1))])

tgt = bpy.data.objects[TARGET]
inv = tgt.matrix_world.inverted()
bm = bmesh.new()
bm.from_mesh(tgt.data)
for q in quads:  # wound so the face looks outward (along nrm): bottom-left, bottom-right, top-right, top-left seen from outside
    vv = [bm.verts.new(inv @ c) for c in q]
    f = bm.faces.new(vv)
    f.material_index = 0
bm.normal_update()
bm.to_mesh(tgt.data)
bm.free()
tgt.data.update()

if os.environ.get("FNORTH11_DUMP"):  # preview only: the panes in world coordinates
    with open(os.environ["FNORTH11_DUMP"], "w") as fh:
        json.dump([[list(c) for c in q] for q in quads], fh)
print("FNORTH11 Bohn windows: %d panes (%d tris) on %d faces, %d faces already glazed, %d rows" % (len(quads), 2 * len(quads), faces_done, faces_skipped, len(rows)))
