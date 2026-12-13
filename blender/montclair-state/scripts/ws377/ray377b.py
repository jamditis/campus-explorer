# ws377: downward ray grid over the CCIS high block well; per-object BVH (raw mesh), top 3 hits of render-visible objects.
import bpy, re
from mathutils import Vector
from mathutils.bvhtree import BVHTree
FILE='/workspace/nj-scenes/montclair-state/montclair_state_ws377a.blend'
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def W(u,v,z): p=O+U*u+V*v; return Vector((p.x,p.y,z))
with bpy.data.libraries.load(FILE) as (a,b):
    b.objects=[n for n in a.objects if re.search(r'CCIS|Computing',n)]
T=[]
for o in b.objects:
    if o is None or o.type!='MESH' or len(o.data.polygons)==0 or o.hide_render: continue
    mw=o.matrix_world
    vs=[mw@v.co for v in o.data.vertices]
    if not any(-4<=(p-O).dot(U)<=15 and 18<=(p-O).dot(V)<=61 and p.z>150 for p in vs): continue
    T.append((o.name,BVHTree.FromPolygons(vs,[tuple(f.vertices) for f in o.data.polygons])))
names={}
def tag(n):
    if n not in names: names[n]=chr(65+len(names)) if len(names)<26 else chr(97+len(names)-26)
    return names[n]
us=[x*0.5 for x in range(-2,28)]
for vv in [x*1.0 for x in range(58,19,-1)]:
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
        row.append('%.4g'%uu+'='+('/'.join('%.2f%s'%(z,tag(n)) for z,n in hits[:3]) if hits else '-'))
    print('V%4.0f '%vv+' '.join(row),flush=True)
for n,t in names.items(): print('KEY',t,n)
