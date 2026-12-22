# which viewer tile each new object lands in (centre of its box, 160 m), and a warning when it is not exported
import bpy,math,collections
from mathutils import Vector
OK="t_-1_-1 t_0_0 t_-1_0 context t_-1_-2 t_-2_-2".split();r=collections.defaultdict(list)
for o in bpy.data.objects:
    if o.type=='MESH' and o.name.startswith(('COLES_','LIFEF_','MEMF_','RUSSF_','CHAPF_')):
        c=[o.matrix_world@Vector(q) for q in o.bound_box];x=[q.x for q in c];y=[q.y for q in c]
        r['t_%d_%d'%((min(x)+max(x))/2//160,(min(y)+max(y))/2//160)].append(o.name)
for k,v in r.items(): print('TILE',k,'ok' if k in OK else 'NOT EXPORTED',len(v),v)
