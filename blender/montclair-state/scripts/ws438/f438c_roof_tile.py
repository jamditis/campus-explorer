# cm_roof_tile.py (sbx-cemid): flat-painted red roofs get the same clay tile as Partridge and CCIS
# (PI_Feliciano_roof_tile_forced_UNVERIFIED, RoofingTiles006), with tile rows level with each face's eave:
# u runs along the face's horizontal direction, v up the slope, at Partridge's UV scale.
# Targets: the CELS L2 hip ring, and University Hall's red roofs (flat red, no image), found by name and colour.
import bpy, bmesh, re
from mathutils import Vector

TILE = bpy.data.materials["PI_Feliciano_roof_tile_forced_UNVERIFIED"]

# Partridge's tile scale and axis: on its hip faces, which UV axis follows the eave and how many units per metre
ref = bpy.data.objects["WS25_Partridge_hip_roof_E_tile_UNVERIFIED_pitch"]
rb = bmesh.new(); rb.from_mesh(ref.data); ruv = rb.loops.layers.uv.active
along = []
tc = [(n.type, [o.name for o in n.outputs if o.is_linked]) for n in TILE.node_tree.nodes if n.type in ('TEX_COORD', 'UVMAP', 'MAPPING', 'TEX_IMAGE')]
print("FCMTILE tile coords", tc, "ref has uv", ruv is not None)
for f in (rb.faces if ruv is not None else []):
    for l in f.loops:
        a, b = l.vert.co, l.link_loop_next.vert.co
        d = b - a; duv = l.link_loop_next[ruv].uv - l[ruv].uv
        if d.length < 1: continue
        if abs(d.z) < 0.05: along.append((abs(duv.x) / d.length, abs(duv.y) / d.length))
au = sum(x for x, _ in along) / max(len(along), 1); av = sum(y for _, y in along) / max(len(along), 1)
U_ALONG = au >= av            # True: u follows the eave
S = max(au, av) if along else 1.0
print("FCMTILE ref along u?", U_ALONG, "uv/m", round(S, 3))

def red_flat(m):
    if not m or not m.use_nodes: return False
    if any(n.type == 'TEX_IMAGE' for n in m.node_tree.nodes): return False
    bsdf = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if not bsdf or bsdf.inputs['Base Color'].is_linked: return False
    r, g, b, _ = bsdf.inputs['Base Color'].default_value
    return r > 0.12 and r > 1.6 * g and r > 1.6 * b

targets = []
for ob in bpy.data.objects:
    if ob.type != 'MESH' or ob.hide_render: continue
    if ob.name.startswith("CELS L2 red-tile hip ring"):
        targets.append((ob, [i for i, s in enumerate(ob.material_slots) if s.material and s.material.name.startswith("North_tile_roof_hint")]))
    elif re.search(r"University Hall", ob.name):
        idx = [i for i, s in enumerate(ob.material_slots) if red_flat(s.material)]
        if idx: targets.append((ob, idx))

for ob, idx in targets:
    me = ob.data
    if TILE.name not in [m.name for m in me.materials if m]:
        me.materials.append(TILE)
    ti = [m.name if m else None for m in me.materials].index(TILE.name)
    bm = bmesh.new(); bm.from_mesh(me)
    uvl = bm.loops.layers.uv.active or bm.loops.layers.uv.new("UVMap")
    mw = ob.matrix_world; R = mw.to_3x3()
    n_done = 0
    for f in bm.faces:
        if f.material_index not in idx: continue
        nw = (R @ f.normal).normalized()
        if nw.z < 0.2: continue          # fascia, cheeks and soffits keep their paint
        f.material_index = ti; n_done += 1
        h = Vector((nw.x, nw.y, 0))
        e = Vector((-h.y, h.x, 0)).normalized() if h.length > 1e-4 else Vector((1, 0, 0))
        s = nw.cross(e).normalized()
        if s.z < 0: s = -s                 # v grows up the slope
        for l in f.loops:
            w = mw @ l.vert.co
            a, b = w.dot(e) * S, w.dot(s) * S
            l[uvl].uv = (a, b) if U_ALONG else (b, a)
    bm.to_mesh(me); bm.free(); me.update()
    print("FCMTILE", ob.name[:60], "faces tiled", n_done, "slots were", [ob.material_slots[i].material.name[:30] for i in idx])
