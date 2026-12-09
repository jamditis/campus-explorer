import bpy,math
from mathutils import Vector
F='/workspace/nj-scenes/montclair-state/montclair_state_ws339b.blend'
with bpy.data.libraries.load(F) as (a,b):
    b.objects=['TZ_Cole_windows_EN_UNVERIFIED','Susan A. Cole Hall walls']
for o in b.objects: bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update()
o=bpy.data.objects['TZ_Cole_windows_EN_UNVERIFIED']; me=o.data; M=o.matrix_world
bad=[]
for p in me.polygons:
    if len(p.vertices)!=4 or abs(p.normal.z)>0.3: continue
    v=[M@me.vertices[i].co for i in p.vertices]
    # tilt: quad's z-extent edges: find edges with dz>0.3 and check horizontal drift
    drift=0;hz=0
    for i in range(4):
        e=v[(i+1)%4]-v[i]
        if abs(e.z)>0.3: drift=max(drift,math.hypot(e.x,e.y)/abs(e.z))
        elif math.hypot(e.x,e.y)>0.3: hz=max(hz,abs(e.z)/math.hypot(e.x,e.y))
    if drift>0.03 or hz>0.03:
        c=sum(v,Vector())/4; bad.append((round(c.x,1),round(c.y,1),round(c.z,1),round(drift,3),round(hz,3),me.materials[p.material_index].name[:14]))
print('K339 total',len(me.polygons),'bad',len(bad))
for b_ in sorted(bad)[:80]: print('K339',b_)
