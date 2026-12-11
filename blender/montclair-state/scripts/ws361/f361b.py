# ws361 f361b: the faint light line above the left 4th-floor windows of the CCIS E bay (ws360 close-up 0235) is the top of a proud head band in the window object
# (insp361b: one box v 9.67-16.15, z 154.032-154.292, front at u 17.31-17.34, ~0.12 m proud of the wall). Photo 09 shows plain stucco from the window heads up to the soffit.
# Fix: pull the box's front verts back to 7 mm in front of the wall line (wallu, as f358a/f359a; the ws358 band is at +4 mm), so no ledge or lit top face remains.
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
def wallu(v): return 17.20+(v-11.05)*(0.03/8.08)
wo=bpy.data.objects['QF_CCIS_windows_red_frames_spandrels_brackets_photo']; mw=wo.matrix_world; mi=mw.inverted(); k=0
for x in wo.data.vertices:
    w=mw@x.co; u,v,z=uvz(w)
    if 17.29<u<17.36 and 9.6<v<16.2 and 154.0<z<154.30:
        x.co=mi@(w-U*(u-(wallu(v)+0.007))); k+=1
wo.data.update(); print('F361B head band front verts moved',k)
assert 4<=k<=8
