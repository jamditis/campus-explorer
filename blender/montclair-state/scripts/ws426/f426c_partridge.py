# sbx-cemid: close Partridge Hall's walls around its windows.
#
# Partridge was modelled twice: the pre-2015 precast frame with dark ribbon glazing behind it ("TX Partridge core"),
# then the renovated cream stucco infill and punched windows (WS26) laid over it. Where the old ribbon glazing lies in
# or just in front of the infill plane, the viewer draws it as window glass with lit rooms behind (look.js
# glassInterior), so whole bays read as large holes with windows floating in them (live site, Dec. 19). The old
# panes are full-height (138.6 to 155.5 m) and stand only 0.06 to 0.07 m behind the infill, and in a few gaps nothing
# is in front of them at all. The renovated building has no
# ribbon glazing (Joe's photo of the east facade, Dec. 1, and the architect's photos): the old glazing becomes cream
# stucco set 0.15 m behind the infill, so the wall reads closed and only the WS26 windows remain glass.
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

TAG = "FCM_PARTRIDGE"
CORE = "TX Partridge core: dark glazing behind frame (UNVERIFIED)"
INFILL = "WS26_Partridge_infill_stucco_JoePhoto"
GLASS = "TX_Partridge_dark_ribbon_glass_UNVERIFIED"
STUCCO = "WS25_Partridge_stucco_cream_JoePhoto"
core = bpy.data.objects.get(CORE)
infill = bpy.data.objects.get(INFILL)
stucco = bpy.data.materials.get(STUCCO)
if core is None or infill is None or stucco is None:
    raise SystemExit(f"{TAG} ERROR missing {CORE if core is None else INFILL if infill is None else STUCCO}")
gi = core.data.materials.find(GLASS)
if gi < 0:
    raise SystemExit(f"{TAG} ERROR {GLASS} not on {CORE}")

# how far each old glazing face lies from the infill (diagnostic: negative = in front of the infill)
ibm = bmesh.new(); ibm.from_mesh(infill.data); ibm.transform(infill.matrix_world)
tree = BVHTree.FromBMesh(ibm)
mw = core.matrix_world; m3 = mw.to_3x3()
cen = sum((mw @ v.co for v in core.data.vertices), Vector()) / len(core.data.vertices)
near = front = 0
for p in core.data.polygons:
    if p.material_index != gi:
        continue
    c = mw @ p.center
    hit = tree.find_nearest(c)
    if hit[0] is not None and hit[3] < 0.3:
        near += 1
        out = Vector((c.x - cen.x, c.y - cen.y, 0)).normalized()
        if (c - hit[0]).dot(out) > -0.01:
            front += 1
ibm.free()

si = core.data.materials.find(STUCCO)
if si < 0:
    core.data.materials.append(stucco); si = len(core.data.materials) - 1
n_glass = 0
bm = bmesh.new(); bm.from_mesh(core.data)
inv = m3.inverted()
for f in bm.faces:
    if f.material_index != gi:
        continue
    n_glass += 1
    f.material_index = si
# set every glazing vertex 0.15 m behind the infill: toward the core's centre in plan
moved = set()
for f in bm.faces:
    if f.material_index != si:
        continue
    for v in f.verts:
        if v.index in moved:
            continue
        w = mw @ v.co
        d = Vector((cen.x - w.x, cen.y - w.y, 0))
        if d.length > 1e-6:
            v.co = mw.inverted() @ (w + d.normalized() * 0.15)
        moved.add(v.index)
bm.to_mesh(core.data); bm.free()
core.data.update()
print(TAG, "old glazing faces", n_glass, "within 0.3 m of infill", near, "at or in front of it", front, "-> cream stucco 0.15 m behind")
