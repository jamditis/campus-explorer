# probe: east-facing faces near the Speech east step (red strip seen from SE above)
import bpy,os,math
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
A=math.radians(65.4-90); U=Vector((math.cos(A),math.sin(A),0)); V=Vector((-math.sin(A),math.cos(A),0))
for o in bpy.data.objects:
    if o.type!='MESH' or o.hide_render: continue
    bb=[o.matrix_world@Vector(c) for c in o.bound_box]
    if max(b.x for b in bb)<60 or min(b.x for b in bb)>115 or max(b.y for b in bb)<100 or min(b.y for b in bb)>155: continue
    me=o.data; mw=o.matrix_world; R=mw.to_3x3()
    from collections import defaultdict
    g=defaultdict(list)
    for p in me.polygons:
        c=mw@p.center; n=(R@p.normal).normalized(); u,v=c.dot(U),c.dot(V)
        if 39.0<u<41.5 and 135<v<170 and n.dot(U)>0.3 and c.z>144.5:
            mn=me.materials[p.material_index].name if me.materials else None
            g[(mn,round(n.z,1))].append((round(u,2),round(v,1),round(c.z,2),round(p.area,2)))
    for k,L in g.items(): print('I411C',o.name,k,len(L),L[:6])
