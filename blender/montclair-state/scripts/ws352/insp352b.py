import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvof(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V)
import collections
for o in bpy.data.objects:
    if o.type!='MESH' or 'CCIS' not in o.name and 'Center for Computing' not in o.name: continue
    mw=o.matrix_world; bins=collections.defaultdict(list); us=[]
    for vt in o.data.vertices:
        w=mw@vt.co
        if w.z>143.5 or w.z<138.0: continue
        u,v=uvof(w)
        if 13.5<u<18.8 and 5<v<48: bins[int(v)].append((round(u,2),round(w.z,2)))
    if not bins: continue
    print('O',o.name[:60],'mods',[m.type for m in o.modifiers])
    for k in sorted(bins):
        b=bins[k]; print('  v%d n%d u[%.2f,%.2f] zs'%(k,len(b),min(x[0] for x in b),max(x[0] for x in b)),sorted(set(x[1] for x in b))[:14])
