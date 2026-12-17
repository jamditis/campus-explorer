# ws410 inspect g (no save): Speech parapet / coping loose parts near the roof level steps
import bpy, os, math, collections, bmesh
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
A=math.radians(65.4-90); U=Vector((math.cos(A),math.sin(A),0)); V=Vector((-math.sin(A),math.cos(A),0))
for nm in ['Roof_parapet','el coping strips Speech Building (generic, UNVERIFIED profile)','Speech Building walls','Speech Building roof (LiDAR)']:
    o=bpy.data.objects[nm]; me=o.data; mw=o.matrix_world
    bm=bmesh.new(); bm.from_mesh(me)
    seen=set(); parts=[]
    for v in bm.verts:
        if v.index in seen: continue
        st=[v]; comp=[]; seen.add(v.index)
        while st:
            a=st.pop(); comp.append(a)
            for e in a.link_edges:
                b=e.other_vert(a)
                if b.index not in seen: seen.add(b.index); st.append(b)
        P=[mw@c.co for c in comp]
        if min(p.z for p in P)<142.5: continue
        if max(p.x for p in P)<64 or min(p.x for p in P)>107 or max(p.y for p in P)<109 or min(p.y for p in P)>151: continue
        us=[p.dot(U) for p in P]; vs=[p.dot(V) for p in P]
        parts.append((round(min(us),1),round(max(us),1),round(min(vs),1),round(max(vs),1),round(min(p.z for p in P),2),round(max(p.z for p in P),2),len(comp)))
    print('I410G',nm,'parts',len(parts),flush=True)
    for p in sorted(parts): print('I410G  ',p,flush=True)
