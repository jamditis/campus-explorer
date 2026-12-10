import bpy
g=bpy.data.node_groups['Scatter_Boxwood.002']
for it in g.interface.items_tree: print('IFACE',getattr(it,'identifier',None),it.name,getattr(it,'in_out',None),flush=True)
for l in g.links: print('GLINK',l.from_node.name,l.from_socket.name,'->',l.to_node.name,l.to_socket.name,flush=True)
