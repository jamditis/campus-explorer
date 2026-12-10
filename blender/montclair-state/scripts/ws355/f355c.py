# ws355 f355c: review fix. The third-floor left opening's two mullions (separate 8-vert boxes at v 11.93-11.98 and 12.83-12.88)
# sat off-centre in the two new arched windows; centre them (left window v 11.05-12.23 -> 11.64, right 12.57-13.75 -> 13.16).
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvof(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V)
o=bpy.data.objects['QF_CCIS_windows_red_frames_spandrels_brackets_photo']; mw=o.matrix_world; mi=mw.inverted(); n=0
for vt in o.data.vertices:
    w=mw@vt.co; u,v=uvof(w)
    if 16.9<u<17.1 and 147.2<w.z<150.4:
        if 11.90<v<12.00: d=11.64-11.954
        elif 12.80<v<12.90: d=13.16-12.854
        else: continue
        vt.co=mi@(w+V*d); n+=1
o.data.update(); print('F355C mullion verts moved',n)
