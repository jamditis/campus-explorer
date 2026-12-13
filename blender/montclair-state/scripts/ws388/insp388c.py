# ws388 insp388c (read-only, no depsgraph): attributes used by the CCIS tile materials and which of them each north-slope mesh has;
# per-face normals/heights of WS383 tile faces.
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
m=bpy.data.materials['WS379_CCIS_refit_tile']
for n in m.node_tree.nodes:
    if n.type=='ATTRIBUTE': print('INSP388C attr node',n.name,n.attribute_type,n.attribute_name,[ (l.to_node.name,l.to_socket.name) for l in m.node_tree.links if l.from_node==n],flush=True)
    if n.type=='TEX_IMAGE': print('INSP388C img',n.name,n.projection,flush=True)
    if n.type=='MAPPING': print('INSP388C mapping',n.name,[tuple(i.default_value) for i in n.inputs[1:4]],flush=True)
    if n.type=='MIX': print('INSP388C mix',n.name,n.blend_type,[ (i.name, (tuple(i.default_value) if hasattr(i.default_value,'__len__') else i.default_value), [l.from_node.name for l in i.links]) for i in n.inputs if i.enabled],flush=True)
    if n.type=='MATH': print('INSP388C math',n.name,n.operation,[ (i.default_value,[l.from_node.name for l in i.links]) for i in n.inputs if i.enabled],flush=True)
    if n.type=='MAP_RANGE': print('INSP388C maprange',n.name,[ (i.name,i.default_value if not hasattr(i.default_value,'__len__') else tuple(i.default_value),[l.from_node.name for l in i.links]) for i in n.inputs if i.enabled][:6],flush=True)
for l in m.node_tree.links: print('INSP388C link %s.%s -> %s.%s'%(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name))
for nm in ('WS383_CCIS_N_eave_W_of_step_tile_overhang_fascia_UNVERIFIED','WS379_CCIS_high_block_N_hip_W_part_refit_LIDAR_UNVERIFIED','WS374_CCIS_high_block_E_roof_slope_hip_LIDAR_UNVERIFIED','WS378_CCIS_high_block_N_hip_step_u3_LIDAR_UNVERIFIED'):
    ob=bpy.data.objects[nm]; me=ob.data
    print('INSP388C obj',nm[:30],'attrs',[(a.name,a.domain,a.data_type) for a in me.attributes if not a.name.startswith('.')],'props',list(ob.keys()),'color',tuple(ob.color),flush=True)
ob=bpy.data.objects['WS383_CCIS_N_eave_W_of_step_tile_overhang_fascia_UNVERIFIED']; me=ob.data; mw=ob.matrix_world
for f in me.polygons:
    n=(mw.to_3x3()@f.normal).normalized(); P=[uvz(mw@me.vertices[i].co) for i in f.vertices]
    print('INSP388C WS383 f%d mat%d n(u,v,z) %.2f %.2f %.2f u %.2f..%.2f v %.2f..%.2f z %.3f..%.3f'%(f.index,f.material_index,n.dot(U),n.dot(V),n.z,min(p[0] for p in P),max(p[0] for p in P),min(p[1] for p in P),max(p[1] for p in P),min(p[2] for p in P),max(p[2] for p in P)))
