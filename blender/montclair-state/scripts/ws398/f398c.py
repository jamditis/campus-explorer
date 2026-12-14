# ws398 f398c: split the 4 Memorial Auditorium wall quads whose tops straddle two roof levels into three quads with a vertical
# step at the level boundary (no sloped wedge above the low roof, no notch under the high roof edge). UVs interpolated.
import bpy, bmesh, json
from mathutils import Vector
CUTS=json.load(open('/workspace/nj-scenes/montclair-state/scripts/ws398/ma398c_cuts.json'))
Wo=bpy.data.objects['Memorial Auditorium walls']; me=Wo.data; mw=Wo.matrix_world; imw=mw.inverted()
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
uvl=bm.loops.layers.uv.active
n=0
REF=[(c,[bm.verts[c[k]] for k in ('A0','B0','A1','B1')],bm.faces[c['f']]) for c in CUTS]
for c,(A0,B0,A1,B1),f in REF:
    fv=[v.index for v in f.verts]
    assert set(fv)=={c['A0'],c['B0'],c['A1'],c['B1']},(c,fv)
    uv={l.vert.index:l[uvl].uv.copy() for l in f.loops}
    # cyclic order: is A0 followed by B0 ?
    i=fv.index(c['A0']); fwd=(fv[(i+1)%4]==c['B0'])
    mat=f.material_index; smooth=f.smooth
    wA0,wB0,wA1,wB1=(mw@v.co for v in (A0,B0,A1,B1))
    kA=(uv[A1.index]-uv[A0.index])/max(1e-6,(wA1.z-wA0.z)); kB=(uv[B1.index]-uv[B0.index])/max(1e-6,(wB1.z-wB0.z))
    def mk(s,ztop):
        pb=wA0.lerp(wB0,s); ub=uv[A0.index].lerp(uv[B0.index],s); k=kA.lerp(kB,s)
        vb=bm.verts.new(imw@pb); vt=bm.verts.new(imw@Vector((pb.x,pb.y,ztop)))
        return vb,vt,ub,ub+k*(ztop-pb.z)
    s=c['s']; e=0.005/c['L']
    P0,P1,uP0,uP1=mk(s-e,wA1.z); Q0,Q1,uQ0,uQ1=mk(s+e,wB1.z)
    bm.faces.remove(f)
    quads=[((A0,P0,P1,A1),(uv[A0.index],uP0,uP1,uv[A1.index])),((P0,Q0,Q1,P1),(uP0,uQ0,uQ1,uP1)),((Q0,B0,B1,Q1),(uQ0,uv[B0.index],uv[B1.index],uQ1))]
    for vs,us in quads:
        if not fwd: vs=vs[::-1]; us=us[::-1]
        nf=bm.faces.new(vs); nf.material_index=mat; nf.smooth=smooth
        for l,u in zip(nf.loops,us): l[uvl].uv=u
    n+=1
bm.to_mesh(me); bm.free(); me.update(); print('F398C wall quads split',n,'faces',len(me.polygons),flush=True)
