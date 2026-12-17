# ws410 inspect b (no save): Speech roof plan map in the building's own axes (long axis ~ -21.8 deg? walls run at the axis of the wall top line)
import bpy, os, collections, math
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
w=bpy.data.objects['Speech Building walls']
P=[(w.matrix_world@v.co) for v in w.data.vertices if (w.matrix_world@v.co).z>145.9]
# find dominant wall directions from wall faces
dirs=collections.Counter()
for p in w.data.polygons:
    n=(w.matrix_world.to_3x3()@p.normal)
    if abs(n.z)<0.1:
        a=math.degrees(math.atan2(n.y,n.x))%90
        dirs[round(a,1)]+=p.area
print('I410B wall dirs',dirs.most_common(5),flush=True)
ang=math.radians(dirs.most_common(1)[0][0])
U=Vector((math.cos(ang),math.sin(ang),0)); V=Vector((-math.sin(ang),math.cos(ang),0))
o=bpy.data.objects['Speech Building roof (LiDAR)']; me=o.data; mw=o.matrix_world
cell=collections.defaultdict(list)
us=[];vs=[]
for p in me.polygons:
    n=(mw.to_3x3()@p.normal).normalized()
    if n.z<0.9: continue
    c=mw@p.center; u=c.dot(U); v=c.dot(V); us.append(u); vs.append(v)
    k='a' if c.z<144 else ('m' if c.z<145.7 else 'H')
    cell[(int(u//1.0),int(v//1.0))].append(k)
u0,u1=int(min(us))-1,int(max(us))+2; v0,v1=int(min(vs))-1,int(max(vs))+2
print('I410B axis deg %.2f u %.1f..%.1f v %.1f..%.1f'%(math.degrees(ang),min(us),max(us),min(vs),max(vs)),flush=True)
print('I410B      '+''.join(str(abs(i)%10) for i in range(u0,u1)),flush=True)
for j in range(v1-1,v0-1,-1):
    row=''
    for i in range(u0,u1):
        L=cell.get((i,j)); row+='.' if not L else collections.Counter(L).most_common(1)[0][0]
    print('I410B %4d %s'%(j,row),flush=True)
# walls outline top
Q=sorted(set((round((p).dot(U),1),round((p).dot(V),1)) for p in P))
print('I410B wall top uv',Q,flush=True)
