import bpy, numpy as np
from mathutils import Vector
for o in bpy.data.objects:
    if 'gully' in o.name.lower() or o.name.startswith('WF_east_dorm') or o.name.startswith('WS230_NE_east'):
        bb=[o.matrix_world@Vector(c) for c in o.bound_box]
        print('BB',repr(o.name),o.type,'hide_r',o.hide_render,[round(min(v.x for v in bb),1),round(min(v.y for v in bb),1),round(max(v.x for v in bb),1),round(max(v.y for v in bb),1),round(min(v.z for v in bb),1),round(max(v.z for v in bb),1)],'mods',[(m.type,m.name,getattr(m,'object',None) and m.object.name) for m in o.modifiers],flush=True)
o=bpy.data.objects['WF_east_dorm_LiDAR_terrain_patch_UNVERIFIED']; me=o.data
co=np.array([o.matrix_world@v.co for v in me.vertices])
m=co[:,0]>295
for v in sorted(co[m].tolist(),key=lambda t:t[1]): print('EV',[round(x,2) for x in v])
