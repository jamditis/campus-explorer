# ws398 insp398d: what draws the dark blotches on flat scanned roofs (Life Hall, SCM, Morehead): materials, node types, mesh attributes.
import bpy, os
for n in ['Life Hall roof (LiDAR)','School of Communication and Media roof (LiDAR)','Morehead Hall roof (LiDAR)','Memorial Auditorium roof (LiDAR)','Schmitt Hall roof (LiDAR)']:
    o=bpy.data.objects[n]; me=o.data
    from collections import Counter
    c=Counter(p.material_index for p in me.polygons)
    print('INSP398D',n,'mats',[(i,m.name if m else None,c.get(i,0)) for i,m in enumerate(me.materials)],'uv',[u.name for u in me.uv_layers],'attrs',[(a.name,a.domain,a.data_type) for a in me.attributes if not a.name.startswith('.')],flush=True)
for mn in ['Roof_tile_or_membrane','Eave_tile_top_soffit_under']:
    m=bpy.data.materials.get(mn)
    if not m: continue
    print('INSP398D mat',mn,'users',m.users,flush=True)
    for nd in m.node_tree.nodes:
        extra=''
        if nd.type=='TEX_IMAGE' and nd.image: extra=nd.image.filepath
        if nd.type=='ATTRIBUTE': extra=nd.attribute_name
        if nd.type in ('VERTEX_COLOR',): extra=nd.layer_name
        print('INSP398D  node',nd.type,nd.name,extra,[ (l.from_node.name+'.'+l.from_socket.name) for i in nd.inputs for l in i.links][:6],flush=True)
import sys; sys.stdout.flush(); os._exit(0)
