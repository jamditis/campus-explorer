# ws370 f370a: CCIS north stair tower, dark opening at the top. The north wall skin (QF_CCIS_stucco_skin_recessed_openings_photo,
# face plane v 56.31..56.58) rises to 154.32 west of u 1.46, but its east column (u 1.46..2.96, the top window bay) stops at 150.98 with
# a bare top face, and the QE east cover wall ends at v 56.0. That left a 1.5 m x 3.3 m slot open to the sky; from the north lawn you look
# through it into the high block and see the dark red underside of the WS364 north wing eave (insp370a, probe370a/b).
# Fix: a stucco infill block u 1.46..2.96, v 55.95..56.58, z 150.98..154.32 (same material, same top as the wall next to it).
# UNVERIFIED: no photo of the tower top; the wall top is carried across at the height of the wall beside it.
import bpy, bmesh
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0)); Z=Vector((0,0,1))
def W(u,v,z): return O+U*u+V*v+Z*z
sk=bpy.data.objects['QF_CCIS_stucco_skin_recessed_openings_photo']
st=[m for m in bpy.data.materials if m.name.startswith('QE_CCIS_stucco_no_shader_windo')][0]
u0,u1,v0,v1,z0,z1=1.46,2.96,55.95,56.58,150.98,154.32
bm=bmesh.new()
vs=[bm.verts.new(tuple(W(u,v,z))) for z in (z0,z1) for v in (v0,v1) for u in (u0,u1)]
# index: z*4 + v*2 + u
F=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
for f in F: bm.faces.new([vs[i] for i in f])
bm.normal_update(); bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
nm='WS370_CCIS_N_stair_tower_top_infill_UNVERIFIED'
me=bpy.data.meshes.new(nm); bm.to_mesh(me); bm.free(); me.materials.append(st)
ob=bpy.data.objects.new(nm,me); sk.users_collection[0].objects.link(ob)
print('F370A infill',nm,'faces',len(me.polygons),'collection',sk.users_collection[0].name,flush=True)
