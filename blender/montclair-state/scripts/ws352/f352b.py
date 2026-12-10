# ws352 f352b: the old white plinth cap of QF_CCIS_windows_red_frames_spandrels_brackets_photo on the CCIS S return
# (v 9.33, z ~139.0-139.1) stood 7 cm proud of the new WS352 band (outer v 9.40). Pull its outer verts back to v 9.43
# (inside the band) so the band reads as one base; the cap stays in the mesh, hidden.
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvof(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V)
o=bpy.data.objects['QF_CCIS_windows_red_frames_spandrels_brackets_photo']; mw=o.matrix_world; mi=mw.inverted(); n=0; info=[]
for vt in o.data.vertices:
    w=mw@vt.co; u,v=uvof(w)
    if 14.2<u<17.45 and 9.0<v<9.43 and 138.6<w.z<139.2:
        info.append((round(u,2),round(v,3),round(w.z,2)))
        w2=w+V*(9.43-v); vt.co=mi@w2; n+=1
o.data.update()
print('F352B moved',n,sorted(info)[:40])
