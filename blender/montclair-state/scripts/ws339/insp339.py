import bpy,re
from mathutils import Vector
F='/workspace/nj-scenes/montclair-state/montclair_state.blend'
with bpy.data.libraries.load(F) as (a,b):
    want=[n for n in a.objects if re.match(r'(TZ_Cole_(windows|north|sill)|Cole Hall 2020|COLE_add|WS15_Cole|WS16_Cole|WS18_Cole|WS330_|WS293_Cole|WS13_|WS4_Planting|WS11_Cole|Susan A. Cole Hall walls|WS5_Cole|COLE_plaza)',n) and 'CAM' not in n]
    b.objects=want
for o in b.objects:
    bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update()
for o in b.objects:
    tb=[o.matrix_world@Vector(c) for c in o.bound_box]
    print('I339',o.name[:60],o.type,'bb x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f'%(min(p.x for p in tb),max(p.x for p in tb),min(p.y for p in tb),max(p.y for p in tb),min(p.z for p in tb),max(p.z for p in tb)),'v',len(o.data.vertices) if o.type=='MESH' else '-', 'mat',[m.name[:25] for m in o.data.materials] if o.type=='MESH' else '', 'mods',[m.type for m in o.modifiers],'par',o.parent.name[:20] if o.parent else None, [c.name for c in o.users_collection])
