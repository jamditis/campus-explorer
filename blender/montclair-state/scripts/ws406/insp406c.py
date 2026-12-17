# ws406 inspect (no save): the four long sloping Kasser soffit faces flagged by f406b.
import bpy, os
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
o=[x for x in bpy.data.objects if x.name.startswith('Alexander Kasser Theater eave soffit')][0]; me=o.data; M=o.matrix_world
print('INSP406C',o.name,len(me.polygons))
for i in [10,11,18,19]:
    p=me.polygons[i]; print('INSP406C',i,[tuple(round(c,2) for c in M@me.vertices[j].co) for j in p.vertices],flush=True)
P=[M@v.co for v in me.vertices]; print('INSP406C bbox',[round(min(q[k] for q in P),1) for k in range(3)],[round(max(q[k] for q in P),1) for k in range(3)])
