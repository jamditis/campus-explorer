# ws366 f366a: CCIS west slope north of the tan brick block -> tile (NJ 2020 ortho; insp365c/insp366a).
# Evidence: the tan brick walls (photos 10/11) stop at v 22.0 (top 154.7), but ws326 recoloured the LiDAR roof grey out to v 33.2.
# insp366a: north of v 22.5 those faces are a continuous slope rising from u -9 (z ~154) to a shelf at ~156.2 (u -3..0) under the
# ws365 deck edge (z 157); the 2020 ortho shows red tile on that strip. Fix: every WS326 grey/coping face of the CCIS LiDAR roof with
# centre v > 22.5, plus gated Roof_tile_or_membrane slope faces in u -11..0.5, v 22.5..34, z > 153.0 (alpha < 0.02 renders grey),
# -> WS363_CCIS_roof_tile_ring. Old index kept in face attr ws366_mi_prev. Faces over the brick block (v <= 22.5) are not touched.
# UNVERIFIED: the ortho's separate white flat roof at about u -12..-5, v 20..30 (no LiDAR roof there above the terrain; not built).
# REV b (after test render 1441): the face-centre split left a stair-step grey/tile edge (triangle grid is world-aligned, 22 deg off);
# the roof faces crossing v 22.5 in u -11..1.5 are first bisected along the line v = 22.5, so the boundary is straight at the block's north end.
import bpy, bmesh
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
ro=bpy.data.objects['Center for Computing and Information Science roof (LiDAR)']; me=ro.data; mw=ro.matrix_world; R=mw.to_3x3()
nm=[m.name if m else '' for m in me.materials]
ri=nm.index('WS363_CCIS_roof_tile_ring'); si=nm.index('Roof_tile_or_membrane')
bm=bmesh.new(); bm.from_mesh(me); mi=mw.inverted(); lay=bm.faces.layers.int.get('ws366_mi_prev')
def fv(f): return [uvz(mw@v.co) for v in f.verts]
cand=[f for f in bm.faces if any(-11<=p[0]<=1.5 for p in fv(f)) and min(p[1] for p in fv(f))<22.5<max(p[1] for p in fv(f)) and max(p[2] for p in fv(f))>153.0]
geom=list({e for f in cand for e in f.edges})+list({v for f in cand for v in f.verts})+cand
co=mi@(O+V*22.5); no=(mi.to_3x3()@V).normalized()
r=bmesh.ops.bisect_plane(bm,geom=geom,dist=0.01,plane_co=co,plane_no=no)
nf0=len(bm.faces); bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4])
bm.to_mesh(me); bm.free(); me.update(); print('F366A bisect: faces crossing v 22.5 %d, cut verts %d, faces now %d'%(len(cand),len([g for g in r['geom_cut'] if isinstance(g,bmesh.types.BMVert)]),len(me.polygons)))
g=[nm.index('WS326_flat_roof_grey_membrane'),nm.index('WS326_coping_light_grey_PH11')]
if 'ws366_mi_prev' not in me.attributes: me.attributes.new('ws366_mi_prev','INT','FACE')
pa=me.attributes['ws366_mi_prev']; n=[0,0,0]
for f in me.polygons:
    pa.data[f.index].value=f.material_index
    u,v,z=uvz(mw@f.center); nz=(R@f.normal).normalized().z
    if f.material_index in g and v>22.5:
        n[g.index(f.material_index)]+=1; f.material_index=ri
    elif f.material_index==si and -11<=u<=0.5 and 22.5<v<=34 and z>153.0 and 0.3<nz<0.97:
        n[2]+=1; f.material_index=ri
me.update(); print('F366A grey %d coping %d tile/membrane slope %d -> tile ring'%tuple(n))
