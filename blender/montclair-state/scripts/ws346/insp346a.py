# ws346 read-only: #245 walk beds + shrubs islands; court plant materials/row spacing; gravel strip wet/cobble stats
import bpy, bmesh
from mathutils import Vector
OB=bpy.data.objects
def isl(bm):
    seen=set(); out=[]
    for f in bm.faces:
        if f.index in seen: continue
        st=[f]; g=[]; seen.add(f.index)
        while st:
            x=st.pop(); g.append(x)
            for e in x.edges:
                for h in e.link_faces:
                    if h.index not in seen: seen.add(h.index); st.append(h)
        out.append(g)
    return out
for n in ['WS330_Cole_walk_bed_N_under_shrubs_UNVERIFIED','WS330_Cole_walk_bed_S_under_shrubs_UNVERIFIED','WS339_Cole_walk_strip_mulch_UNVERIFIED','WS339_Cole_walk_strip_round_shrubs_UNVERIFIED']:
    o=OB[n]; bb=[o.matrix_world@Vector(c) for c in o.bound_box]
    print('BB',n,[round(f(p[i] for p in bb),2) for f in (min,max) for i in range(3)],'mats',[m.name for m in o.data.materials if m],'ident',o.matrix_world.is_identity,'mods',[m.type for m in o.modifiers],flush=True)
o=OB['WS339_Cole_walk_strip_round_shrubs_UNVERIFIED']; bm=bmesh.new(); bm.from_mesh(o.data)
for g in isl(bm):
    vs={v for f in g for v in f.verts}; c=sum((o.matrix_world@v.co for v in vs),Vector())/len(vs)
    r=max((o.matrix_world@v.co-c).xy.length for v in vs)
    print('SHRUB',round(c.x,2),round(c.y,2),round(c.z,2),'r',round(r,2),'nv',len(vs),flush=True)
bm.free()
for n in ['WS330_Cole_walk_bed_N_under_shrubs_UNVERIFIED','WS330_Cole_walk_bed_S_under_shrubs_UNVERIFIED']:
    o=OB[n]; bm=bmesh.new(); bm.from_mesh(o.data)
    for g in isl(bm):
        vs={v for f in g for v in f.verts}; P=[o.matrix_world@v.co for v in vs]
        print('BEDISL',n[16:28],len(g),[round(min(p.x for p in P),2),round(max(p.x for p in P),2),round(min(p.y for p in P),2),round(max(p.y for p in P),2)],flush=True)
    bm.free()
o=OB['WS339_Cole_court_low_plants_rows_UNVERIFIED']
print('PLANTS mats',[m.name for m in o.data.materials],'nf',len(o.data.polygons),'matidx',sorted(set(p.material_index for p in o.data.polygons)),flush=True)
for m in o.data.materials:
    print('MAT',m.name,[(n.type,n.name) for n in m.node_tree.nodes],flush=True)
o=OB['WS330_Cole_east_block_wall_pebble_strip_UNVERIFIED']; me=o.data
from collections import Counter
print('STRIP mats',[m.name for m in me.materials],Counter(p.material_index for p in me.polygons),flush=True)
for m in me.materials:
    print('MAT',m.name,[(n.type,n.name) for n in m.node_tree.nodes],flush=True)
    for l in m.node_tree.links: print('  L',l.from_node.name,l.from_socket.name,'->',l.to_node.name,l.to_socket.name)
bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
wi=[m.name for m in me.materials].index('WS345_Gravel_wet_line_dark_UNVERIFIED')
w=[f for f in bm.faces if f.material_index==wi]
for f in w[:3]: print('WET',[tuple(round(c,3) for c in v.co) for v in f.verts])
g=[f for f in bm.faces if f.material_index==0 and f.normal.z>0.7]
print('GRAVEL top',len(g),'edge-attached?',flush=True)
for f in g[:3]: print('GQ',[tuple(round(c,3) for c in v.co) for v in f.verts])
bm.free()
