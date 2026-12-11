# ws357 f357a: remove the old thin eave strip under the ws356 deep eave soffit on the CCIS E face first bay (photo 09 shows a plain dark-red soffit, no lower beam line or mid brackets).
# Removed from QF_CCIS_windows_red_frames_spandrels_brackets_photo (insp357a): old eave slab (u 17.37-18.35, z 153.64-154.16, roof-tile mats), its dark-red fascia (u 18.31-18.40, z 153.55-153.81),
# and the two old small brackets at v ~10.1 and ~15.1 (2 islands each). All 6 islands sit under the new soffit (154.20) and inside v 8.4-20.6. Stucco cap island (u 17.19-17.34) kept.
import bpy, bmesh
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
ob=bpy.data.objects['QF_CCIS_windows_red_frames_spandrels_brackets_photo']; mw=ob.matrix_world; me=ob.data
OK={'Roof_tile_or_membrane','Eave_tile_top_soffit_under','QF_CCIS_bracket_darkred_photo'}
bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
seen=set(); kill=[]; nisl=0
for f in bm.faces:
    if f.index in seen: continue
    isl=[];st=[f];seen.add(f.index)
    while st:
        g=st.pop(); isl.append(g)
        for e in g.edges:
            for h in e.link_faces:
                if h.index not in seen: seen.add(h.index); st.append(h)
    P=[uvz(mw@v.co) for g in isl for v in g.verts]
    us=[p[0] for p in P]; vs=[p[1] for p in P]; zs=[p[2] for p in P]
    mats={me.materials[g.material_index].name for g in isl}
    if min(us)>16.9 and max(us)>17.40 and min(vs)>8.4 and max(vs)<20.6 and min(zs)>153.15 and max(zs)<154.20 and mats<=OK and len(isl)==6:
        kill+=isl; nisl+=1
        print('F357A kill u %.2f..%.2f v %.2f..%.2f z %.2f..%.2f %s'%(min(us),max(us),min(vs),max(vs),min(zs),max(zs),sorted(mats)))
assert nisl==6, nisl
vk={v for g in kill for v in g.verts}
bmesh.ops.delete(bm,geom=kill,context='FACES_ONLY')
bmesh.ops.delete(bm,geom=[v for v in vk if v.is_valid and not v.link_faces],context='VERTS')
bm.to_mesh(me); bm.free(); me.update()
print('F357A islands',nisl,'faces now',len(me.polygons))
