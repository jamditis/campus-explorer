import bpy,os,math
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
o=bpy.data.objects['Speech Building roof (LiDAR, ws410 step lines UNVERIFIED)']; me=o.data
print('I411D attrs',[(a.name,a.domain,a.data_type) for a in me.attributes])
m=bpy.data.materials['Roof_tile_or_membrane']
for n in m.node_tree.nodes:
    if n.type in('ATTRIBUTE','MAP_RANGE','MATH','MIX','NEW_GEOMETRY','SEPXYZ','TEX_COORD'):
        print('I411D node',n.name,n.type,getattr(n,'attribute_name',''),getattr(n,'operation',''),[ (i.name, i.default_value if hasattr(i,'default_value') and not i.is_linked and not hasattr(i.default_value,'__len__') else 'L') for i in n.inputs][:6], [(l.from_node.name,l.to_node.name,l.to_socket.name) for out in n.outputs for l in out.links])
A=math.radians(65.4-90); U=Vector((math.cos(A),math.sin(A),0)); V=Vector((-math.sin(A),math.cos(A),0))
mw=o.matrix_world
names=[a.name for a in me.attributes if a.domain=='FACE' and a.data_type in('FLOAT','INT','BOOLEAN')]
for p in me.polygons:
    c=mw@p.center; u,v=c.dot(U),c.dot(V)
    if 20<u<41 and 163.5<v<166.5 and p.material_index==0:
        print('I411D f%d n.z %.2f u %.2f v %.2f z %.2f'%(p.index,p.normal.z,u,v,c.z),{nm:me.attributes[nm].data[p.index].value for nm in names})
