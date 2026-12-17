# probe: Speech roof step-wall faces (near-vertical faces of the roof drape) - shading, material, size
import bpy,os,math
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
o=bpy.data.objects['Speech Building roof (LiDAR, ws410 step lines UNVERIFIED)']; me=o.data
A=math.radians(65.4-90); U=Vector((math.cos(A),math.sin(A),0)); V=Vector((-math.sin(A),math.cos(A),0))
print('I411B smooth faces',sum(p.use_smooth for p in me.polygons),'of',len(me.polygons),'autosmooth mods',[m.type for m in o.modifiers])
from collections import Counter
cnt=Counter()
for p in me.polygons:
    n=p.normal; c=p.center
    if abs(n.z)<0.3:
        u,v=c.dot(U),c.dot(V); key=('W' if abs(u-16.5)<0.6 else 'E' if abs(u-39.9)<0.6 else 'N' if abs(v-164.25)<0.6 else 'S' if abs(v-146.9)<0.6 else 'edge')
        cnt[(key,p.material_index,p.use_smooth,round(n.z,1))]+=1
for k,v in sorted(cnt.items()): print('I411B',k,v)
print('I411B mats',[m.name for m in me.materials])
# where is the material slot node tree using UV or generated/object coords
for m in me.materials:
    if m and m.use_nodes:
        print('I411B mat',m.name,[n.type for n in m.node_tree.nodes][:20])
