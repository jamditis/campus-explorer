# ws302 probe E (#342): faces coplanar with the two hit walls (185, 141) in the Kasser roof (LiDAR) shell, and the roof
# height 0.6 m to each side of each face at 1 m steps along it (vertical ray up). Empty file + the one object.
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
MAIN='/workspace/nj-scenes/montclair-state/montclair_state.blend'
with bpy.data.libraries.load(MAIN) as (a,b): b.objects=['Alexander Kasser Theater roof (LiDAR)']
o=b.objects[0]; bpy.context.scene.collection.objects.link(o); me=o.data; mw=o.matrix_world
vs=[mw@v.co for v in me.vertices]; bv=BVHTree.FromPolygons(vs,[tuple(p.vertices) for p in me.polygons])
mats=[s.material.name if s.material else '' for s in o.material_slots]
def roof(q):
    h=bv.ray_cast(q,Vector((0,0,1))); return round(h[0].z,2) if h[0] else None
for fi in (185,141):
    f=me.polygons[fi]; n=(mw.to_3x3()@f.normal).normalized(); c0=mw@f.center; dd=n.dot(c0)
    co=[g.index for g in me.polygons if abs((mw.to_3x3()@g.normal).normalized().dot(n))>0.999 and abs(n.dot(mw@g.center)-dd)<0.05]
    print('P302E plane of',fi,'n',[round(c,3) for c in n],'coplanar faces',co)
    for gi in co:
        g=me.polygons[gi]; ws=[vs[i] for i in g.vertices]; zmin=min(w.z for w in ws); zmax=max(w.z for w in ws)
        e=max(ws,key=lambda w:w.y); s=min(ws,key=lambda w:w.y); rows=[]
        L=(Vector((e.x,e.y,0))-Vector((s.x,s.y,0))).length; k=max(2,int(L)+1)
        for i in range(k):
            t=(i+0.5)/k; q=Vector((s.x+(e.x-s.x)*t,s.y+(e.y-s.y)*t,zmin+0.3))
            rows.append((round(q.y,1),roof(q+Vector((n.x,n.y,0))*0.6),roof(q-Vector((n.x,n.y,0))*0.6)))
        print('P302E face',gi,mats[g.material_index],'nv',len(ws),'z',round(zmin,2),round(zmax,2),'y',round(s.y,2),round(e.y,2),'roof(+n side, -n side)',rows)
