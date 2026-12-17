# ws410 inspect e (no save): Speech roof boundary edges between levels; plan map of flat faces in (u,v) building axes, 1 m cells
import bpy, os, math, collections, bmesh
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
o=bpy.data.objects['Speech Building roof (LiDAR)']; me=o.data; mw=o.matrix_world
A=math.radians(65.4-90); U=Vector((math.cos(A),math.sin(A),0)); V=Vector((-math.sin(A),math.cos(A),0))
P=[mw@v.co for v in me.vertices]
bm=bmesh.new(); bm.from_mesh(me)
lv=lambda z: 'a' if z<143.5 else ('m' if z<145.7 else 'H')
cell=collections.defaultdict(list)
for p in me.polygons:
    n=(mw.to_3x3()@p.normal).normalized()
    if n.z<0.95: continue
    c=mw@p.center; cell[(int(math.floor(c.dot(U))),int(math.floor(c.dot(V))))].append(lv(c.z))
us=[p.dot(U) for p in P]; vs=[p.dot(V) for p in P]
u0,u1=int(min(us))-1,int(max(us))+2; v0,v1=int(min(vs))-1,int(max(vs))+2
print('I410E u %d..%d v %d..%d'%(u0,u1,v0,v1),flush=True)
print('I410E      '+''.join(str(abs(i)%10) for i in range(u0,u1)),flush=True)
for j in range(v1-1,v0-1,-1):
    print('I410E %4d '%j+''.join('.' if (i,j) not in cell else collections.Counter(cell[(i,j)]).most_common(1)[0][0] for i in range(u0,u1)),flush=True)
# boundary edges: edges whose two verts differ in z and that join different levels, excluding outer parapet
cnt=0
for e in bm.edges:
    a,b=P[e.verts[0].index],P[e.verts[1].index]
    if abs(a.z-b.z)<0.3: continue
    if len(e.link_faces)!=2: k='bnd%d'%len(e.link_faces)
    else: k=''
    zs=sorted([round(f.calc_center_median().z,2) for f in e.link_faces])
    print('I410E edge %s (u %.2f v %.2f z %.2f)-(u %.2f v %.2f z %.2f) facez %s'%(k,a.dot(U),a.dot(V),a.z,b.dot(U),b.dot(V),b.z,zs),flush=True)
    cnt+=1
print('I410E edges',cnt,flush=True)
