# ws386 insp386a (read-only): objects with vertices outside the CCIS high block north wall (v > 56.6) near the north eave.
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
for ob in bpy.data.objects:
    if ob.type!='MESH' or ob.hide_render: continue
    if ob.name.startswith(('Context_skirt','BD_farfield')): continue
    mw=ob.matrix_world; me=ob.data
    if len(me.vertices)>400000: continue
    bb=[uvz(mw@Vector(c)) for c in ob.bound_box]
    if max(b[1] for b in bb)<56.6 or min(b[1] for b in bb)>59 or max(b[0] for b in bb)<-6 or min(b[0] for b in bb)>19.5 or max(b[2] for b in bb)<152.5 or min(b[2] for b in bb)>157: continue
    pts=[]
    for vt in me.vertices:
        u,v,z=uvz(mw@vt.co)
        if 56.6<v<59 and -6<u<19.5 and 152.5<z<157: pts.append((u,v,z,vt.index))
    if not pts: continue
    mats=set()
    S=set(p[3] for p in pts)
    for f in me.polygons:
        if any(i in S for i in f.vertices):
            mats.add(me.materials[f.material_index].name if me.materials and me.materials[f.material_index] else 'None')
    print('INSP386A %s nv=%d u %.2f..%.2f v %.2f..%.2f z %.2f..%.2f mats=%s'%(ob.name,len(pts),min(p[0] for p in pts),max(p[0] for p in pts),min(p[1] for p in pts),max(p[1] for p in pts),min(p[2] for p in pts),max(p[2] for p in pts),sorted(mats)),flush=True)
