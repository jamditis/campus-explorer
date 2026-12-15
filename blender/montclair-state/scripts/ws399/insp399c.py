# ws399 insp399c (read-only): islands of Roof_hvac / Roof_pent / Roof_vent over Memorial Auditorium; Memorial roof material + attributes.
import bpy, os, bmesh
from mathutils import Vector
for n in ('Roof_hvac','Roof_pent','Roof_vent','el roof exhaust fan hoods (generic, UNVERIFIED type)'):
    o=bpy.data.objects[n]; me=o.data; mw=o.matrix_world
    bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    seen=set()
    for v0 in bm.verts:
        if v0.index in seen: continue
        st=[v0]; isl=[]; seen.add(v0.index)
        while st:
            v=st.pop(); isl.append(v)
            for e in v.link_edges:
                w=e.other_vert(v)
                if w.index not in seen: seen.add(w.index); st.append(w)
        P=[mw@v.co for v in isl]
        x0=min(p.x for p in P); x1=max(p.x for p in P); y0=min(p.y for p in P); y1=max(p.y for p in P)
        if x1>32 and x0<95 and y1>79 and y0<124:
            z0=min(p.z for p in P); z1=max(p.z for p in P)
            mats=sorted(set(me.materials[f.material_index].name for v in isl for f in v.link_faces if me.materials))
            print('INSP399C',n,'verts',len(isl),'first',isl[0].index,'bb %.1f %.1f %.1f %.1f z %.2f %.2f'%(x0,x1,y0,y1,z0,z1),mats[:2],flush=True)
    bm.free()
o=bpy.data.objects['Memorial Auditorium roof (LiDAR levels, blocks UNVERIFIED)']
print('INSP399C MA roof mats',[m.name for m in o.data.materials],'attrs',[(a.name,a.domain,a.data_type) for a in o.data.attributes if not a.name.startswith('.')],flush=True)
o=bpy.data.objects['Speech Building roof (LiDAR)']
print('INSP399C Speech roof mats',[m.name for m in o.data.materials],'attrs',[(a.name,a.domain,a.data_type) for a in o.data.attributes if not a.name.startswith('.')],flush=True)
m=bpy.data.materials['Roof_tile_or_membrane']
for nd in m.node_tree.nodes:
    if nd.type in ('ATTRIBUTE','VERTEX_COLOR'): print('INSP399C attrnode',nd.name,getattr(nd,'attribute_name',getattr(nd,'layer_name','')),[l.to_node.name for o2 in nd.outputs for l in o2.links],flush=True)
import sys; sys.stdout.flush(); os._exit(0)
