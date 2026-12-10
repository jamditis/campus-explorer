import bpy
for mn in ['WS340_Court_low_plants_olive_UNVERIFIED','WS346_Court_low_plants_dry_straw_UNVERIFIED']:
    m=bpy.data.materials[mn]
    for l in m.node_tree.links: print('L',mn[:6],l.from_node.name,l.from_socket.name,'->',l.to_node.name,l.to_socket.name)
    for n in m.node_tree.nodes:
        if n.type=='VALTORGB': print('R',mn[:6],n.name,[tuple(round(c,3) for c in e.color) for e in n.color_ramp.elements])
        if n.type in('HUE_SAT','MIX'): print('N',mn[:6],n.name,[(i.name,getattr(i,'default_value',None) if not hasattr(i.default_value,'__len__') else tuple(i.default_value)) for i in n.inputs if not i.is_linked])
