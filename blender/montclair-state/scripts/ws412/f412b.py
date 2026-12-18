# ws412 f412b (CHAIN): Speech Building roof, two leftover scan wedges at step corners.
# (2) South end of the west step wall (u 16.5): f1900 is a triangle from the wall top edge (16.50,147.24,146.09)-(18.34,147.24,146.09)
#     down to one low point (17.00,147.19,143.09), so the wall end reads as a sloped wedge. Fix: new low vertex (18.34,147.24,143.09);
#     f1900 becomes the quad (855, 856, new, 958): a square vertical wall end from u 16.5 to 18.34. f1797 (855,856,959) stays.
# (3) NE corner of the north step: f53/f54 are sloped scan faces (nz 0.36/0.44) meeting at low vertex 84 (38.79,165.75,143.09),
#     ~1.5 m north of the north step line v 164.25. Fix: 84 -> (38.79,164.25,143.09) on the step line; 85 (40.23,165.76,143.09)
#     -> (40.23,164.25,143.09), so the low corner becomes a square corner where the step line meets the outer east edge u 40.23.
import bpy, math, bmesh
from mathutils import Vector
o=bpy.data.objects['Speech Building roof (LiDAR, ws410 step lines UNVERIFIED)']; me=o.data; mw=o.matrix_world; mi=mw.inverted(); assert me.users==1
A=math.radians(65.4-90); U=Vector((math.cos(A),math.sin(A),0)); V=Vector((-math.sin(A),math.cos(A),0))
def W(u,v,z): return U*u+V*v+Vector((0,0,z))
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
bm.faces.ensure_lookup_table(); f=bm.faces[1900]; assert set(v.index for v in f.verts)=={855,959,958}, [v.index for v in f.verts]
mi1900=f.material_index
bm.verts.ensure_lookup_table(); nv=bm.verts.new(mi@W(18.34,147.24,143.09))
bm.verts.ensure_lookup_table(); nf=bm.faces.new((bm.verts[855],bm.verts[856],nv,bm.verts[958]))
nf.material_index=mi1900; nf.smooth=False
bm.faces.remove(f)
for vi,(u,v) in ((84,(38.79,164.25)),(85,(40.23,164.25))):
    vt=bm.verts[vi]; p=mw@vt.co
    print('F412B vert',vi,'z %.2f -> (u%.2f v%.2f)'%(p.z,u,v),flush=True)
    vt.co=mi@W(u,v,p.z)
bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
bm.to_mesh(me); bm.free(); me.update()
print('F412B done faces',len(me.polygons),flush=True)
o['mx_note_ws412b']='ws412: south end of the west step wall squared and NE corner of the north step squared onto the step line v 164.25 (corner shapes UNVERIFIED)'
