# ws412 f412c (CHAIN): square the two remaining sloped scan corners on the Speech roof.
# (2) North-west corner where the west step wall (u 16.5) meets the north step line (v 164.25): f1438 is a sloped triangle
#     (n -0.65,0.65,0.38) from low vertex 772 (15.74,164.25,143.09) up to 755 (16.50,162.71,146.09) and 756 (17.07,164.25,146.09).
#     Fix: move 772 to the corner (16.50,164.25,143.09); replace f1438 by two vertical faces: west quad
#     755-(16.50,164.25,146.09)-772-754 and north triangle 772-(16.50,164.25,146.09)-756. Shape UNVERIFIED.
# (3) NE corner of the north step: top vertex 532 (39.90,164.60,146.09) sits 0.35 m north of the step line, so f53/f54/f143
#     lean. Fix: move 532 to (39.90,164.25,146.09).
import bpy, math, bmesh
from mathutils import Vector
o=bpy.data.objects['Speech Building roof (LiDAR, ws410 step lines UNVERIFIED)']; me=o.data; mw=o.matrix_world; mi=mw.inverted(); assert me.users==1
A=math.radians(65.4-90); U=Vector((math.cos(A),math.sin(A),0)); V=Vector((-math.sin(A),math.cos(A),0))
def W(u,v,z): return U*u+V*v+Vector((0,0,z))
def uv(p): return (p.x*math.cos(A)+p.y*math.sin(A), -p.x*math.sin(A)+p.y*math.cos(A))
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
f=bm.faces[1438]; assert set(v.index for v in f.verts)=={772,755,756}, [v.index for v in f.verts]
u,v=uv(mw@bm.verts[772].co); assert abs(u-15.74)<0.05 and abs(v-164.25)<0.05
bm.verts[772].co=mi@W(16.50,164.25,143.09)
u,v=uv(mw@bm.verts[532].co); assert abs(u-39.90)<0.05 and abs(v-164.60)<0.05, (u,v)
bm.verts[532].co=mi@W(39.90,164.25,146.09)
msi=f.material_index
tc=bm.verts.new(mi@W(16.50,164.25,146.09)); bm.verts.ensure_lookup_table()
q=bm.faces.new((bm.verts[755],tc,bm.verts[772],bm.verts[754]))
t=bm.faces.new((bm.verts[772],tc,bm.verts[756]))
for nf in (q,t): nf.material_index=msi; nf.smooth=False
bm.faces.remove(f)
bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
bm.to_mesh(me); bm.free(); me.update()
print('F412C done faces',len(me.polygons),flush=True)
o['mx_note_ws412c']='ws412: north-west corner of the west step wall squared and NE corner top of the north step moved onto the step line v 164.25 (corner shapes UNVERIFIED)'
