import bpy
from mathutils import Vector
for o in sorted([o for o in bpy.data.objects if o.name.startswith('WS13_') and 'Cole_SW_bed' in o.name],key=lambda o:o.name):
    bb=[o.matrix_world@Vector(c) for c in o.bound_box]; c=sum(bb,Vector())/8
    print('SH',o.name,'c',[round(v,2) for v in c],'dx',round(max(p.x for p in bb)-min(p.x for p in bb),2),'dz',round(max(p.z for p in bb)-min(p.z for p in bb),2),'zmin',round(min(p.z for p in bb),2),'loc',[round(v,2) for v in o.location],'scale',[round(v,2) for v in o.scale],'parent',o.parent and o.parent.name,'data users',o.data.users,'colls',[c.name for c in o.users_collection],flush=True)
    for m in o.modifiers:
        if m.type=='DISPLACE': print('   DISP',m.texture and m.texture.name,m.strength,m.texture_coords)
