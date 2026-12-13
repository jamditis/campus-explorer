# ws388 f388c: the plain salmon band on the CCIS high block west slope (renders/test 20261213-1259; the "lighter tile stripe on the
# NW slope" in every high oblique since ws37x). insp388e.out: it is the west eave tile overhang slab in
# QF_CCIS_windows_red_frames_spandrels_brackets_photo (Roof_tile_or_membrane, u -3.79..-4.82, v 34.19..56.58, top 154.47 -> 154.09,
# 14 cm thick, flush with the LiDAR tile slope at the wall), but every face of the slab faces inward: its top face's normal points
# down (z -0.929). The tile shader sends faces with normal z < 0.45 to its plain edge branch, so the whole top painted as a flat
# salmon band. The same inverted slabs sit on the brick block's diagonal eave (u -3.9..-11.5) and at the NW corner. Change: every
# Roof_tile_or_membrane / Eave_tile_top_soffit_under face of QF whose normal points into its own connected slab is flipped (normals
# only; no vertex moves).
import bpy, bmesh
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
ob=bpy.data.objects['QF_CCIS_windows_red_frames_spandrels_brackets_photo']; me=ob.data; mw=ob.matrix_world
names=[m.name if m else None for m in me.materials]
tgt={i for i,n in enumerate(names) if n in ('Roof_tile_or_membrane','Eave_tile_top_soffit_under')}
bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
faces=[f for f in bm.faces if f.material_index in tgt]
seen=set(); comps=[]
for f in faces:
    if f.index in seen: continue
    st=[f]; comp=[]; seen.add(f.index)
    while st:
        g=st.pop(); comp.append(g)
        for e in g.edges:
            for h in e.link_faces:
                if h.material_index in tgt and h.index not in seen: seen.add(h.index); st.append(h)
    comps.append(comp)
flip=[]; keep=0
for comp in comps:
    vs={v for g in comp for v in g.verts}; c=sum((v.co for v in vs),Vector())/len(vs)
    closed=all(len([h for h in e.link_faces if h.material_index in tgt])==2 for g in comp for e in g.edges)
    nin=sum(1 for g in comp if g.normal.dot(g.calc_center_median()-c)<0)
    P=[uvz(mw@v.co) for v in vs]
    print('F388C comp faces %d closed %s inward %d u %.2f..%.2f v %.2f..%.2f z %.2f..%.2f mats %s'%(len(comp),closed,nin,min(p[0] for p in P),max(p[0] for p in P),min(p[1] for p in P),max(p[1] for p in P),min(p[2] for p in P),max(p[2] for p in P),sorted({names[g.material_index] for g in comp})),flush=True)
    if len(comp)>=4 and nin>len(comp)/2: flip+=comp   # open slabs too (the west slab lost its north end face)
    else: keep+=len(comp)
bmesh.ops.reverse_faces(bm,faces=flip)
bm.to_mesh(me); bm.free(); me.update()
print('F388C flipped %d faces in %d comps; kept %d'%(len(flip),len(comps),keep),flush=True)
