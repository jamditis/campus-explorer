# ws356 insp356c: evaluated CCIS roof fascia/eave verts on the E face (u 17.3..18.5, z 153.5..154.8): u/z per v band; wall skin u at z 153-154
import bpy, collections
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvof(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V)
o=bpy.data.objects['Center for Computing and Information Science roof (LiDAR)']
for m in o.modifiers: m.show_viewport=True
dg=bpy.context.evaluated_depsgraph_get(); me=o.evaluated_get(dg).to_mesh(); mw=o.matrix_world
b=collections.defaultdict(list)
for vt in me.vertices:
    w=mw@vt.co; u,v=uvof(w)
    if 17.3<u<18.6 and 153.5<w.z<154.8 and -2<v<40: b[int(v//2)*2].append((u,w.z))
for k in sorted(b):
    L=b[k]; print('v',k,'n',len(L),'u %.2f..%.2f'%(min(x[0] for x in L),max(x[0] for x in L)),'z %.2f..%.2f'%(min(x[1] for x in L),max(x[1] for x in L)))
s=bpy.data.objects['QF_CCIS_stucco_skin_recessed_openings_photo']; c=collections.defaultdict(list)
for vt in s.data.vertices:
    w=s.matrix_world@vt.co; u,v=uvof(w)
    if 152.5<w.z<154.6 and 15<u<18 and -2<v<40: c[int(v//2)*2].append((round(u,2),round(w.z,2)))
for k in sorted(c): print('skin v',k,sorted(set(x[0] for x in c[k]))[-4:],'zmax',max(x[1] for x in c[k]))
