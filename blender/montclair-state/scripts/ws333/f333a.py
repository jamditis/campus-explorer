# ws333 f333a (merge208 CHAIN, on ws332a): Life Hall E wall junction clean-up where the facade steps up ~1.15 m (y 70.4-73.1).
# 1) Life Hall walls: the 'facade' UV v (= z - local base; drives the procedural window glass) drifted across 4 strips at the
#    step, so the glass in those strips sat at in-between heights (broken/notched window + dark slivers next to the reveals).
#    Strips with centre y in (70.36, 73.08) on this wall now use the north mapping v = z - 136.34 (clamped >= -0.6 as built).
# 2) Life Hall sill course + base moulding: the three 0.7 m plinth segments between y 70.37 and 72.38 stepped up in 0.36 m
#    stairs; they are now sheared into one straight ramp from the south level (134.94) to the north level (136.04), following
#    the ground ramp. Geometry-only fix; the 1.15 m facade step itself is left as built (not rebuilt).
import bpy, bmesh
from mathutils import Vector
TAG='F333A'; OB=bpy.data.objects
def wx(y): return 48.53+(y-49.3)*0.2303   # wall line x at y (E wall, insp333)
w=OB['Life Hall walls']; me=w.data; M=w.matrix_world; uv=me.uv_layers['facade'].data
print(TAG,'wall users',me.users,flush=True)
nf=0
for p in me.polygons:
    c=M@p.center
    if 70.36<c.y<73.08 and abs(c.x-wx(c.y))<0.4 and abs(p.normal.x)>0.9:
        for l in p.loop_indices:
            z=(M@me.vertices[me.loops[l].vertex_index].co).z
            uv[l].uv[1]=max(z-136.34,-0.6)
        nf+=1
print(TAG,'wall faces remapped',nf,flush=True); assert 6<=nf<=10,nf
s=OB['Life Hall sill course + base moulding (3i)']; sm=s.data; SM=s.matrix_world; Si=SM.inverted()
bm=bmesh.new(); bm.from_mesh(sm); bm.verts.ensure_lookup_table()
seen=set(); isl=[]
for v in bm.verts:
    if v.index in seen: continue
    st=[v]; comp=[]; seen.add(v.index)
    while st:
        u=st.pop(); comp.append(u)
        for e in u.link_edges:
            q=e.other_vert(u)
            if q.index not in seen: seen.add(q.index); st.append(q)
    P=[SM@u.co for u in comp]; cy=sum(p.y for p in P)/len(P); cx=sum(p.x for p in P)/len(P)
    if 70.37<cy<72.38 and abs(cx-wx(cy))<0.6 and len(comp)==8: isl.append((comp,P,round(min(p.y for p in P),1)))
segb={}
for comp,P,k in isl: segb[k]=min(segb.get(k,1e9),min(p.z for p in P))
print(TAG,'segments',sorted(segb.items()),'islands',len(isl),flush=True); assert len(segb)==3 and len(isl)==9,(segb,len(isl))
def B(y): return 134.94+(min(max(y,70.37),72.38)-70.37)*(136.04-134.94)/(72.38-70.37)
for comp,P,k in isl:
    for u,p in zip(comp,P):
        q=p.copy(); q.z=p.z-segb[k]+B(p.y); u.co=Si@q
bm.to_mesh(sm); sm.update(); bm.free()
print(TAG,'plinth ramp done',flush=True)
