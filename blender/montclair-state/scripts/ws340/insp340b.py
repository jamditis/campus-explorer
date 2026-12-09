import bpy
from mathutils import Vector
F='/workspace/nj-scenes/montclair-state/montclair_state.blend'
names=['Susan A. Cole Hall roof (LiDAR)','Susan A. Cole Hall eave soffit + fascia + rafter tails','Susan A. Cole Hall barrel tile eave course','TZ_Cole_windows_EN_UNVERIFIED','UF_Cole_east_arched_GF_UNVERIFIED','UE_Cole_east_belt_UNVERIFIED']
with bpy.data.libraries.load(F) as (a,b): b.objects=[n for n in names if n in a.objects]
for o in b.objects: bpy.context.scene.collection.objects.link(o)
# wall line: A(-86.57,-90.25) -> B(-84.42,-81.14); e along, n outward east
A=Vector((-86.57,-90.25)); B=Vector((-84.42,-81.14)); L=(B-A).length; e=(B-A)/L; nn=Vector((0.97,-0.23))
for o in b.objects:
    mw=o.matrix_world; bins={}
    for v in o.data.vertices:
        p=mw@v.co; q=Vector((p.x,p.y))-A; s=q.dot(e); d=q.dot(nn)
        if -1<s<L+1 and -2.5<d<1.5:
            k=int(s//1.5); bins.setdefault(k,[]).append((round(p.z,2),round(d,2)))
    print('O',o.name[:40])
    for k in sorted(bins):
        zs=[z for z,d in bins[k]]; ds=[d for z,d in bins[k]]
        print('  s%5.1f n%4d z %.2f..%.2f d %.2f..%.2f'%(k*1.5,len(zs),min(zs),max(zs),min(ds),max(ds)))
