import bpy
o=bpy.data.objects['WS13_Boxwood_Cole_SW_bed_5_UNVERIFIED']
for m in o.modifiers:
    if m.type=='DISPLACE':
        t=m.texture
        print('DISP',m.texture_coords,m.direction,m.strength,m.mid_level,m.space,'tex',t.name if t else None,t.type if t else None,t.users if t else 0,flush=True)
        if t: print('TEX',{k:getattr(t,k) for k in ('noise_scale','noise_depth','noise_basis','noise_type','cloud_type') if hasattr(t,k)},flush=True)
    if m.type=='NODES':
        g=m.node_group; print('GN',g.name,g.users,flush=True)
        for n in g.nodes: print('GNN',n.type,n.name,[ (i.name, getattr(i,'default_value',None) if not hasattr(getattr(i,'default_value',None),'__len__') else tuple(i.default_value)) for i in n.inputs if not i.is_linked][:8],flush=True)
        for k,v in m.items(): print('GNI',k,v,flush=True)
v=o.data.vertices; import statistics
print('MESH zmin',min(x.co.z for x in v),'zmax',max(x.co.z for x in v),'r',max(x.co.xy.length for x in v),flush=True)
