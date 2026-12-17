# ws410 inspect i (no save): all Roof_parapet loose parts overlapping the Speech footprint, with hide flags and modifiers
import bpy, os, math, bmesh
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
A=math.radians(65.4-90); U=Vector((math.cos(A),math.sin(A),0)); V=Vector((-math.sin(A),math.cos(A),0))
o=bpy.data.objects['Roof_parapet']; mw=o.matrix_world
print('I410I mods',[(m.name,m.type,m.show_viewport,m.show_render) for m in o.modifiers],'hide',o.hide_render,o.hide_viewport,'coll',[ (c.name,c.hide_render) for c in o.users_collection],flush=True)
bm=bmesh.new(); bm.from_mesh(o.data); seen=set()
for v in bm.verts:
    if v.index in seen: continue
    st=[v]; comp=[]; seen.add(v.index)
    while st:
        a=st.pop(); comp.append(a)
        for e in a.link_edges:
            b=e.other_vert(a)
            if b.index not in seen: seen.add(b.index); st.append(b)
    P=[mw@c.co for c in comp]
    if max(p.x for p in P)<60 or min(p.x for p in P)>110 or max(p.y for p in P)<105 or min(p.y for p in P)>155: continue
    us=[p.dot(U) for p in P]; vs=[p.dot(V) for p in P]
    print('I410I part nv %d u %.1f..%.1f v %.1f..%.1f z %.2f..%.2f idx %s'%(len(comp),min(us),max(us),min(vs),max(vs),min(p.z for p in P),max(p.z for p in P),sorted(c.index for c in comp)[:4]),flush=True)
# evaluated mesh
dg=bpy.context.evaluated_depsgraph_get(); ev=o.evaluated_get(dg); me=ev.to_mesh()
print('I410I evaluated verts',len(me.vertices),'base',len(o.data.vertices),flush=True)
