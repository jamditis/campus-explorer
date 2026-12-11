# ws363 insp363a: Roof_tile_or_membrane gate nodes; CCIS LiDAR roof faces near the tile/membrane break (v 8..30); WS362 object materials
import bpy, math
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
m=bpy.data.materials['Roof_tile_or_membrane']
for n in m.node_tree.nodes:
    extra=''
    if n.type=='MATH': extra=(n.operation,[round(i.default_value,3) for i in n.inputs if hasattr(i,'default_value') and not i.is_linked])
    if n.type=='MAP_RANGE': extra=[(i.name,round(i.default_value,3)) for i in n.inputs if hasattr(i,'default_value') and not i.is_linked and isinstance(i.default_value,float)]
    if n.type=='ATTRIBUTE': extra=n.attribute_name
    print('N',n.name,n.type,extra)
for l in m.node_tree.links: print('L',l.from_node.name,l.from_socket.name,'->',l.to_node.name,l.to_socket.name)
o=bpy.data.objects['Center for Computing and Information Science roof (LiDAR)']
mw=o.matrix_world
print('attrs',[a.name for a in o.data.attributes])
rows=[]
for f in o.data.polygons:
    u,v,z=uvz(mw@f.center); n=(mw.to_3x3()@f.normal).normalized()
    if 10.5<u<14.5 and 7<v<31: rows.append((round(v,1),round(u,2),round(z,2),round(n.z,3),o.data.materials[f.material_index].name[:20],len(f.vertices)))
for r in sorted(rows): print('F',r)
w=bpy.data.objects.get('WS362_CCIS_E_bay_barrel_tiles_caps_rods_PH09_UNVERIFIED')
print('WS362',w and [s.material.name for s in w.material_slots], w and w.data.materials[1].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value[:], w and w.data.materials[1].users)
for nm in ('Galvanized_Steel',):
    mm=bpy.data.materials[nm]; b=[n for n in mm.node_tree.nodes if n.type=='BSDF_PRINCIPLED']
    print(nm,[ (tuple(round(x,3) for x in bb.inputs['Base Color'].default_value), bb.inputs['Metallic'].default_value, bb.inputs['Roughness'].default_value, bb.inputs['Base Color'].is_linked) for bb in b])
