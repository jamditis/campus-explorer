# sbx-cesouth S06 (merge208 CHAIN, after ws276 f276a): close Sprague Library's east doorway now that the rough library
# interior is gone (campus-explorer PR #497). f276a cut a 2.0 x 2.4 m opening, 1.2 m deep, into 'Sprague Library L0' at
# -50.20, 34.99 (facing 103 deg, sill 137.90) so it reached the interior lining; without the lining the hole looked into the
# hollow shell. This adds one object: a pair of glass door leaves 0.85 m inside the outer face in the existing
# North_Sprague_door_glass_cv, a dark bronze frame and mullion, and an opaque dark back panel at the cut's back plane, so the
# opening reads as a closed glass door with a dark vestibule. Door layout UNVERIFIED (no photo of this door).
import bpy, bmesh, math
from mathutils import Vector
TAG = 'FSOUTH06'; OB = bpy.data.objects; MA = bpy.data.materials
NAME = 'S06_Sprague_east_door_closed_UNVERIFIED'
C = Vector((-50.20, 34.99)); FACING = 103.0; W = 2.0; SILL = 137.90; H = 2.4; DIN = 1.2
n = Vector((math.sin(math.radians(FACING)), math.cos(math.radians(FACING))))
t = Vector((-n.y, n.x))
if not any(o.name.startswith('Sprague Library L0 (LiDAR 141.8 m east strip') for o in OB):
    raise SystemExit(TAG + ' missing Sprague Library L0')
glass = MA.get('North_Sprague_door_glass_cv')
if glass is None:
    raise SystemExit(TAG + ' missing North_Sprague_door_glass_cv')
def mat(name, rgb, rough):
    m = MA.get(name) or MA.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*rgb, 1.0); b.inputs['Roughness'].default_value = rough
    m.diffuse_color = (*rgb, 1.0)
    return m
frame = mat('S06_Sprague_door_frame_bronze_UNVERIFIED', (0.07, 0.06, 0.05), 0.45)
back = mat('S06_Sprague_vestibule_dark_UNVERIFIED', (0.035, 0.035, 0.04), 0.9)
old = OB.get(NAME)
if old is not None:
    me_old = old.data; OB.remove(old); bpy.data.meshes.remove(me_old)
def P(u, d, z):
    xy = C + t * u + n * d
    return Vector((xy.x, xy.y, z))
bm = bmesh.new()
def quad(u0, u1, z0, z1, d, mi):
    vs = [bm.verts.new(P(u0, d, z0)), bm.verts.new(P(u1, d, z0)), bm.verts.new(P(u1, d, z1)), bm.verts.new(P(u0, d, z1))]
    f = bm.faces.new(vs); f.material_index = mi
def box(u0, u1, z0, z1, d0, d1, mi):
    out = bmesh.ops.create_cube(bm, size=1.0)['verts']
    for v in out:
        u = u0 if v.co.x < 0 else u1; d = d0 if v.co.y < 0 else d1; z = z0 if v.co.z < 0 else z1
        v.co = P(u, d, z)
    for f in {f for v in out for f in v.link_faces}:
        f.material_index = mi
E = 0.01; FW = 0.06; DG = -0.85
# back panel (faces out) closes the hollow behind the opening
quad(-W / 2 - E, W / 2 + E, SILL - E, SILL + H + E, -DIN + 0.02, 2)
# frame: jambs, head, centre mullion, transom bar
box(-W / 2, -W / 2 + FW, SILL, SILL + H, DG - 0.05, DG + 0.03, 1)
box(W / 2 - FW, W / 2, SILL, SILL + H, DG - 0.05, DG + 0.03, 1)
box(-W / 2, W / 2, SILL + H - FW, SILL + H, DG - 0.05, DG + 0.03, 1)
box(-0.025, 0.025, SILL, SILL + 2.1, DG - 0.05, DG + 0.03, 1)
box(-W / 2, W / 2, SILL + 2.1, SILL + 2.1 + 0.05, DG - 0.05, DG + 0.03, 1)
# glass: two leaves and the transom light, double-sided by twin faces
for (u0, u1, z0, z1) in ((-W / 2 + FW, -0.025, SILL, SILL + 2.1), (0.025, W / 2 - FW, SILL, SILL + 2.1),
                         (-W / 2 + FW, W / 2 - FW, SILL + 2.15, SILL + H - FW)):
    quad(u0, u1, z0, z1, DG, 0)
bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces if f.material_index == 1])
me = bpy.data.meshes.new(NAME); bm.to_mesh(me); bm.free()
for m in (glass, frame, back): me.materials.append(m)
ob = OB.new(NAME, me); bpy.context.scene.collection.objects.link(ob)
src = next(o for o in OB if o.name.startswith('Sprague Library L0 (LiDAR 141.8 m east strip'))
for col in src.users_collection:
    if ob.name not in col.objects: col.objects.link(ob)
if ob.name in bpy.context.scene.collection.objects and src.users_collection and bpy.context.scene.collection not in src.users_collection:
    bpy.context.scene.collection.objects.unlink(ob)
print(TAG, NAME, 'faces', len(me.polygons), flush=True)
