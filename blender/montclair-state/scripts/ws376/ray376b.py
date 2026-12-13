# ws376: downward ray grid over the CCIS high block using per-object BVH (raw meshes, modifiers ignored) of CCIS-related objects.
import bpy, re
from mathutils import Vector
from mathutils.bvhtree import BVHTree
FILE='/workspace/nj-scenes/montclair-state/montclair_state.blend'
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def W(u,v,z): p=O+U*u+V*v; return Vector((p.x,p.y,z))
with bpy.data.libraries.load(FILE) as (a,b):
    b.objects=[n for n in a.objects if re.search(r'CCIS|Computing',n)]
T=[]
lo=W(-3,19,0); 
for o in b.objects:
    if o is None or o.type!='MESH' or len(o.data.polygons)==0: continue
    mw=o.matrix_world
    vs=[mw@v.co for v in o.data.vertices]
    if not any(-4<=(p-O).dot(U)<=15 and 18<=(p-O).dot(V)<=61 and p.z>145 for p in vs): continue
    T.append((o.name,BVHTree.FromPolygons(vs,[tuple(f.vertices) for f in o.data.polygons])))
names={}
def tag(n):
    if n not in names: names[n]=chr(65+len(names)) if len(names)<26 else chr(97+len(names)-26)
    return names[n]
us=[x*0.5 for x in range(-4,29)]
print('RAY v\\u '+''.join('%10.1f'%u for u in us))
for vv in [x*1.0 for x in range(59,19,-1)]+[52.5,51.5]:
    row=''
    for uu in us:
        best=None
        for n,t in T:
            loc,nrm,i,d=t.ray_cast(W(uu,vv,175),Vector((0,0,-1)))
            if loc is not None and (best is None or loc.z>best[0]): best=(loc.z,n)
        row+=('%7.2f:%s '%(best[0],tag(best[1])) if best else '     -    ')
    print('RAY %5.1f '%vv+row,flush=True)
for n,t in names.items(): print('KEY',t,n)
