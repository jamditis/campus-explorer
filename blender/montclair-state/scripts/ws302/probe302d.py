# ws302 probe D (#342): the Kasser roof (LiDAR) shell; faces hit along the mezzanine-to-stage ray from #342, with each
# face's plane, extent and whether it is interior (both sides inside the shell's outer bounds). Empty file + one object.
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
MAIN='/workspace/nj-scenes/montclair-state/montclair_state.blend'
with bpy.data.libraries.load(MAIN) as (a,b): b.objects=[n for n in a.objects if n.startswith('Alexander Kasser Theater')]
for o in b.objects: bpy.context.scene.collection.objects.link(o)
print('P302D objs',[(o.name,o.type,len(o.data.polygons) if o.type=='MESH' else 0,[m.type for m in o.modifiers]) for o in b.objects])
o=bpy.data.objects['Alexander Kasser Theater roof (LiDAR)']; me=o.data; mw=o.matrix_world
vs=[mw@v.co for v in me.vertices]; bv=BVHTree.FromPolygons(vs,[tuple(p.vertices) for p in me.polygons])
mats=[s.material.name if s.material else '' for s in o.material_slots]; print('P302D mats',mats)
A=Vector((-195.277,-31.444,138.110)); B=Vector((-220.998,-25.067,134.000)); d=(B-A).normalized(); L=(B-A).length+5
p=A.copy(); t=0
while True:
    h=bv.ray_cast(p+d*1e-4,d,L-t)
    if not h[0]: break
    t+=(h[0]-p).length; p=h[0]
    f=me.polygons[h[2]]; ws=[vs[i] for i in f.vertices]
    print('P302D hit',[round(c,3) for c in h[0]],'face',h[2],'mat',mats[f.material_index],'n',[round(c,2) for c in (mw.to_3x3()@f.normal).normalized()],'nv',len(ws),
          'x',round(min(w.x for w in ws),2),round(max(w.x for w in ws),2),'y',round(min(w.y for w in ws),2),round(max(w.y for w in ws),2),'z',round(min(w.z for w in ws),2),round(max(w.z for w in ws),2))
xs=[v.x for v in vs]; ys=[v.y for v in vs]; zs=[v.z for v in vs]
print('P302D bbox',min(xs),max(xs),min(ys),max(ys),min(zs),max(zs),'faces',len(me.polygons))
# vertical rays at the camera, the two hits (2 m to each side of the wall) and mid-ray: is each point under a roof face?
for nm,q in [('cam',A),('h185_E',Vector((-196.0,-30.76,137.67))),('h185_W',Vector((-200.0,-30.0,137.67))),('mid',A+(B-A)*0.5),('h141_E',Vector((-216.9,-26.0,134.3))),('h141_W',Vector((-221.0,-25.0,134.3)))]:
    up=bv.ray_cast(q,Vector((0,0,1))); dn=bv.ray_cast(q,Vector((0,0,-1)))
    f=lambda h:(round(h[0].z,2),mats[me.polygons[h[2]].material_index],round((mw.to_3x3()@me.polygons[h[2]].normal).z,2)) if h[0] else None
    print('P302D vert',nm,[round(c,2) for c in q],'up',f(up),'down',f(dn))
