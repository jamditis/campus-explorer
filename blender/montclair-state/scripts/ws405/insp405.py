# ws405 inspect (no save): Life Hall roof material nodes, object transforms, objects near the north pavilion square.
import bpy, json
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath='/workspace/nj-scenes/montclair-state/montclair_state.blend')
U=(0.9777832367586061,-0.20961856290382183); V=(0.20961856290382183,0.9777832367586061)
ob=bpy.data.objects['Life Hall roof (LiDAR)']
print('I405 roof mw',[list(r) for r in ob.matrix_world],'mats',[m.name for m in ob.data.materials],'uv',[u.name for u in ob.data.uv_layers],'attrs',[(a.name,a.domain,a.data_type) for a in ob.data.attributes][:20],'parent',ob.parent,'colls',[c.name for c in ob.users_collection])
mat=bpy.data.materials['Roof_tile_or_membrane__life_ws401']
for n in mat.node_tree.nodes:
    ins=[(i.name,(i.links[0].from_node.name+':'+i.links[0].from_socket.name) if i.is_linked else (round(i.default_value,3) if isinstance(getattr(i,'default_value',None),float) else '')) for i in n.inputs if i.enabled][:4]
    print('I405N',n.name,n.bl_idname,getattr(n,'operation',''),getattr(n,'attribute_name',''),ins)
co=bpy.data.objects['Life Hall hip + ridge cap tiles']; print('I405 caps mats',[m.name for m in co.data.materials],'mw',[list(r) for r in co.matrix_world])
for o in bpy.data.objects:
    if o.type!='MESH' or 'University' in o.name: continue
    bb=[o.matrix_world@Vector(c) for c in o.bound_box]
    us=[p.x*U[0]+p.y*U[1] for p in bb]; vs=[p.x*V[0]+p.y*V[1] for p in bb]
    if max(us)>-10 and min(us)<13 and max(vs)>85 and min(vs)<109 and max(p.z for p in bb)>144:
        print('I405O',o.name,'u',round(min(us),1),round(max(us),1),'v',round(min(vs),1),round(max(vs),1),'z',round(min(p.z for p in bb),2),round(max(p.z for p in bb),2),'nv',len(o.data.vertices))
