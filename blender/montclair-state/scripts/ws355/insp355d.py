# ws355 insp355d: third-floor mullion verts in the left opening (v 11.85-12.95, z 147.2-150.4): frames and glass units
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvof(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V)
for nm in ['QF_CCIS_windows_red_frames_spandrels_brackets_photo','QE_CCIS_window_units_entrances_UNVERIFIED']:
    o=bpy.data.objects[nm]; mw=o.matrix_world; me=o.data; sel=set()
    for vt in me.vertices:
        w=mw@vt.co; u,v=uvof(w)
        if 11.1<v<13.7 and 147.2<w.z<150.4 and 16.5<u<17.5: sel.add(vt.index); print('V',nm[:6],vt.index,round(u,3),round(v,3),round(w.z,3))
    # faces using these verts that also use verts outside the set
    mixed=[f.index for f in me.polygons if any(i in sel for i in f.vertices) and not all(i in sel for i in f.vertices)]
    print('MIXED',nm[:6],len(mixed),'sel',len(sel))
