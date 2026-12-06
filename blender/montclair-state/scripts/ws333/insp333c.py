import bpy
F='/workspace/nj-scenes/montclair-state/montclair_state.blend'
with bpy.data.libraries.load(F) as (a,b): b.objects=['Life Hall walls']
o=b.objects[0]; me=o.data; M=o.matrix_world; uv=me.uv_layers['facade'].data
ez=me.attributes['eb_orig_z'].data; ef=me.attributes['ec_fill'].data
mat=me.materials[0]; print('I333C attrnodes',[n.attribute_name for n in mat.node_tree.nodes if n.type=='ATTRIBUTE'])
for fi in [295,294,293,292,291,290,289,288,287,643,642,644,646,645,648,647,649,651,650]:
    p=me.polygons[fi]
    print('I333C f',fi,'fill',ef[fi].value,[(round((M@me.vertices[me.loops[l].vertex_index].co).y,2),round((M@me.vertices[me.loops[l].vertex_index].co).z,2),round(ez[me.loops[l].vertex_index].value,2),tuple(round(c,3) for c in uv[l].uv)) for l in p.loop_indices])
