# ws406 inspect (no save): SCM south-east: soffit face 10, wall tops along the south face, roof/barrel extents east of x -8.
import bpy, os
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
S=Vector((-0.24,-0.97,0)).normalized(); A=Vector((0.97,-0.24,0)).normalized()  # S outward normal of the south face, A along it (east)
for o in bpy.data.objects:
    if not o.name.startswith('School of Communication and Media') or o.type!='MESH': continue
    me=o.data; M=o.matrix_world
    P=[M@v.co for v in me.vertices]
    print('INSP406B obj',o.name[:60],len(P),'mats',[m.name[:30] if m else None for m in me.materials][:4],flush=True)
FN=[x.name for x in bpy.data.objects if x.name.startswith('School of Communication and Media eave soffit')][0]; print('INSP406B fname',FN); o=bpy.data.objects[FN]; me=o.data; M=o.matrix_world
for i in [10]:
    p=me.polygons[i]; print('INSP406B soffit10',[tuple(round(c,2) for c in M@me.vertices[j].co) for j in p.vertices],flush=True)
for nm in ['School of Communication and Media walls',FN,'School of Communication and Media roof (LiDAR)','School of Communication and Media barrel tile eave course']:
    o=bpy.data.objects.get(nm)
    if not o: print('INSP406B missing',nm); continue
    me=o.data; M=o.matrix_world
    bins={}
    for v in me.vertices:
        w=M@v.co
        if -30<w.x<25 and -30<w.y<-12:
            k=round(w.dot(A)); s=w.dot(S)
            b=bins.setdefault(k,[1e9,-1e9,1e9,-1e9,0]); b[0]=min(b[0],w.z); b[1]=max(b[1],w.z); b[2]=min(b[2],s); b[3]=max(b[3],s); b[4]+=1
    print('INSP406B',nm[34:60],' '.join('%d:z%.1f-%.1f s%.1f-%.1f'%(k,b[0],b[1],b[2],b[3]) for k,b in sorted(bins.items())),flush=True)
