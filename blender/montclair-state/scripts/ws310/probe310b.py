import bpy
from bpy.app.handlers import persistent
@persistent
def _off(*a):
    for o in bpy.data.objects:
        for m in o.modifiers: m.show_viewport=False
bpy.app.handlers.load_post.append(_off)
bpy.ops.wm.open_mainfile(filepath='/workspace/nj-scenes/montclair-state/montclair_state.blend')
for n in ['Terrain_LiDAR_DTM_1m','COLE_plaza_deck_bs','COLE_plaza_edge_bs','Footpaths_OSM']:
    o=bpy.data.objects[n]; print('PB',n,[s.name for s in o.material_slots][:12],[(m.name,m.type,getattr(m,'node_group',None) and m.node_group.name) for m in o.modifiers], [c.name for c in o.users_collection])
    for m in o.modifiers:
        if m.type=='NODES':
            for k,v in m.items(): print('   PBI',m.name,k,str(v)[:60])
print('PBM',[m.name for m in bpy.data.materials if any(t in m.name.lower() for t in ('brick','paver','band','plaza','concrete'))][:60])
import re
print('PBW',[ (o.name,len(o.data.polygons)) for o in bpy.data.objects if re.match(r'WS29[7-9]|WS30[0-4]',o.name)][:40])
