# ws410 inspect (no save): Speech Building roof levels and step faces
import bpy, os, collections
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
o=bpy.data.objects['Speech Building roof (LiDAR)']; me=o.data; mw=o.matrix_world
print('I410 mats',[m.name if m else None for m in me.materials],'mods',[m.type for m in o.modifiers],'users',me.users,'nv',len(me.vertices),'nf',len(me.polygons),flush=True)
hz=collections.Counter(); steps=[]
for p in me.polygons:
    n=(mw.to_3x3()@p.normal).normalized(); c=mw@p.center
    if n.z>0.9: hz[round(c.z,2)]+=p.area
    elif abs(n.z)<0.3: steps.append((round(c.x,1),round(c.y,1),round(c.z,1),round(p.area,1),p.material_index))
print('I410 flat levels',sorted(hz.items()),flush=True)
print('I410 step faces',len(steps),flush=True)
for s in sorted(steps): print('I410 step',s,flush=True)
zs=collections.Counter(round((mw@v.co).z,2) for v in me.vertices)
print('I410 vert z',sorted(zs.items()),flush=True)
