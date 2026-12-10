import bpy
from mathutils import Vector
exec(open('/workspace/nj-scenes/montclair-state/scripts/ws349/common349.py').read())
# terrain GN modifiers are off under lowload328.py: switch on the ground objects' modifiers before ray casts so rays hit the evaluated ground
for _o in bpy.data.objects:
    if _o.type=='MESH' and _o.name.startswith(('WS110_ground_patch_S_of_y-238','Terrain_LiDAR_DTM_1m','WS113_terrain_fan_fill','WS60_terrain_edge_apron','Context_skirt_3DEP')):
        for _m in _o.modifiers: _m.show_viewport=True
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
for y in (-244,-248,-252,-255,-257.5,-259,-261):
    row=[]
    for x in (-206,-205,-204.2,-203.6,-203,-202.5,-202,-201.5,-201,-200,-198):
        ok,loc,n,i,ob,_=sc.ray_cast(dg,Vector((x,y,300)),Vector((0,0,-1)))
        row.append('%.3f%s'%(loc.z,ob.name[3:8]) if ok else '-')
    print('P y',y,row)
