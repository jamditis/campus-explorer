# ws384 f384b: faint white fleck at the foot of the north hip step cheek, next to the north eave (ws383 test 0251, ws384 test 0438).
# ray384b.out: it is the WS374 east/north wall's west-facing end face (f11, stucco) at u 3.00, v 56.38..56.54, z 154.35..154.68,
# showing above the WS383 eave kick between the dark red cheek (WS378, u 3.0..3.1) and the fascia. Change: a thin dark red cover plate
# just west of it (u 2.995, v 56.28..56.62, z 154.28..154.91, the wall top), WS375 material, added to WS384 brackets object as a separate piece.
# Its top matches the wall end it covers (154.90); it lies west of u 3.0, beside the cheek, seen only from the west side, where the cheek is dark red too.
import bpy, bmesh
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
def W(u,v,z): return O+U*u+V*v+Vector((0,0,z))
w=bpy.data.objects['WS374_CCIS_high_block_E_N_walls_LIDAR_UNVERIFIED']; mw=w.matrix_world; f=w.data.polygons[11]
print('F384B WS374 f11 m%d'%f.material_index,' '.join('(%.2f,%.2f,%.3f)'%uvz(mw@w.data.vertices[i].co) for i in f.vertices),flush=True)
ob=bpy.data.objects['WS384_CCIS_high_block_eave_brackets_UNVERIFIED']; me=ob.data
bm=bmesh.new(); bm.from_mesh(me)
u0,u1=2.985,2.998; v0,v1=56.28,56.62; z0,z1=154.28,154.91
q=[bm.verts.new(W(u,v,z)) for z in (z0,z1) for (u,v) in ((u0,v0),(u1,v0),(u1,v1),(u0,v1))]
for fi in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)): bm.faces.new([q[i] for i in fi])
bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free(); me.update()
print('F384B cover plate added, faces now',len(me.polygons),flush=True)
