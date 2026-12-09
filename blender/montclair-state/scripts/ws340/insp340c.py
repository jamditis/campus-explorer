import bpy
F='/workspace/nj-scenes/montclair-state/montclair_state.blend'
with bpy.data.libraries.load(F) as (a,b): b.objects=['Susan A. Cole Hall walls']
o=b.objects[0]; me=o.data; M=o.matrix_world
print('UVL',[u.name for u in me.uv_layers],'users',me.users)
for fi in [60,62,64,65,66,67,68,69,70,71,72,73,74,75]:
    p=me.polygons[fi]
    out=[]
    for l in p.loop_indices:
        v=M@me.vertices[me.loops[l].vertex_index].co
        out.append(((round(v.x,2),round(v.y,2),round(v.z,2)),[tuple(round(c,2) for c in ul.data[l].uv) for ul in me.uv_layers]))
    print('F',fi,'mi',p.material_index,out)
m=bpy.data.materials.get('Wall_stucco_mission')
if m and m.use_nodes:
    for n in m.node_tree.nodes: print('N',n.type,n.name,getattr(n,'uv_map',''),getattr(n,'attribute_name',''))
