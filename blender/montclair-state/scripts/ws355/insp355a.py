# ws355 insp355a: CCIS E face upper-floor openings on the bay N of the link (u 15-19, v 5-45, z>139.5): verts per object
import bpy, collections
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvof(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V)
for o in bpy.data.objects:
    if o.type!='MESH' or not ('CCIS' in o.name): continue
    mw=o.matrix_world; pts=[]
    for vt in o.data.vertices:
        w=mw@vt.co
        if w.z<139.5 or w.z>156: continue
        u,v=uvof(w)
        if 14.5<u<19.5 and 5<v<45: pts.append((u,v,w.z))
    if not pts: continue
    print('O',o.name,'n',len(pts),'verts',len(o.data.vertices),'mats',[m.name for m in o.data.materials][:6],'mods',[m.type for m in o.modifiers])
    us=collections.Counter(round(p[0],2) for p in pts); print('  u',sorted(us.items(),key=lambda x:-x[1])[:8])
    vs=sorted(set(round(p[1],2) for p in pts)); print('  v',vs[:80])
    zs=sorted(set(round(p[2],2) for p in pts)); print('  z',zs[:80])
