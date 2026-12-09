import bpy
for n in ('WS339_Cole_court_low_plants_rows_UNVERIFIED',):
    o=bpy.data.objects[n]; me=o.data
    print('OBJ',n,'v',len(me.vertices),'f',len(me.polygons),'mods',[(m.type,m.name) for m in o.modifiers],'mats',[m.name for m in me.materials],'attrs',[a.name for a in me.attributes],'dims',tuple(round(x,2) for x in o.dimensions))
    for m in me.materials:
        print('MAT',m.name,[ (nd.type,nd.name) for nd in m.node_tree.nodes])
