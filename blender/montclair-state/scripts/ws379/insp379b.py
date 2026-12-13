import bpy, re
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import os; FILE=os.environ.get('FILE','/workspace/nj-scenes/montclair-state/montclair_state.blend')
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def W(u,v,z): p=O+U*u+V*v; return Vector((p.x,p.y,z))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
with bpy.data.libraries.load(FILE) as (a,b):
    b.objects=[n for n in a.objects if re.search(r'CCIS|Computing|QF_|QE_|QH_',n)]
T=[]
for o in b.objects:
    if o is None or o.type!='MESH' or len(o.data.polygons)==0: continue
    mw=o.matrix_world
    vs=[mw@v.co for v in o.data.vertices]
    q=[uvz(p) for p in vs]
    sel=[x for x in q if -8<=x[0]<=4 and 44<=x[1]<=59 and x[2]>150]
    if not sel: continue
    print('OBJ',o.name,'hide_render',o.hide_render,'n',len(sel),'u %.2f..%.2f v %.2f..%.2f z %.2f..%.2f'%(min(x[0] for x in sel),max(x[0] for x in sel),min(x[1] for x in sel),max(x[1] for x in sel),min(x[2] for x in sel),max(x[2] for x in sel)),flush=True)
    if not o.hide_render: T.append((o.name,BVHTree.FromPolygons(vs,[tuple(f.vertices) for f in o.data.polygons])))
names={}
def tag(n):
    if n not in names: names[n]=chr(65+len(names)) if len(names)<26 else chr(97+len(names)-26)
    return names[n]
us=[x*0.5 for x in range(-16,9)]
for vv in [x*0.5 for x in range(116,87,-1)]:
    row=[]
    for uu in us:
        hits=[]
        for n,t in T:
            st=W(uu,vv,175)
            for _ in range(4):
                loc,nrm,i,d=t.ray_cast(st,Vector((0,0,-1)))
                if loc is None or loc.z<150: break
                hits.append((loc.z,n)); st=Vector((loc.x,loc.y,loc.z-0.005))
        hits.sort(reverse=True)
        row.append('%.4g'%uu+'='+('/'.join('%.2f%s'%(z,tag(n)) for z,n in hits[:2]) if hits else '-'))
    print('V%5.1f '%vv+' '.join(row),flush=True)
for n,t in names.items(): print('KEY',t,n)
