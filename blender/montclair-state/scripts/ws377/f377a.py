# ws377 f377a: CCIS high block roof well shaped from the 2017 LiDAR (scripts/ws373/lid373a.out, ws377/lid377a.out).
# Scan (P95, 0.5 x 1 m cells): flat roof at ~154.1 with two raised deck blocks (~156.4): west u ~1.75..4.75 (v 20..46.5, a ~1 m channel
# at v ~34.5..35.5) and east u ~9..11.75 (v 20..43.5, a channel at v ~30.5..32.5); a ~0.5 m gutter along u ~1.25..1.75 and u ~12..12.5;
# the well u ~5..8.75 runs v ~22.7..51.5 and opens to the full width north of v ~43.5 (east) / ~46.5 (west). The model had the WS365
# deck's map-grid diagonal edge, the old scan roof tile (C) sloping up inside the well, the ws368 hip/deck pieces and the WS374 deck
# fill covering u 6.7..12.55 instead.
# (1) In R = u 1.25..12.55, v 22.7..52.0: bisect + delete faces (centroid in R, z > 154.12) of WS365 deck, old CCIS roof (LiDAR),
#     WS368 hip tile, WS368 deck north end and the WS374 deck fill (the WS374 hip v>52 and east slope u>12.55 stay).
# (2) WS376 floor object: keep the membrane floor only (its old walls stood at the deck fill edges).
# (3) New WS377 object: four deck blocks (top 156.96 = WS365 deck) + stucco walls: west u 1.15..1.25 (v 22.7..49.5), east under the slope
#     start (u 12.45..12.55), hip south face (v 52, u 1.25..12.55), south end (v 22.6..22.7).
# UNVERIFIED: no photo of the roof; block edges +-0.5 m (scan cell size); block top kept at the model's deck height (scan ~0.5 m lower).
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def W(u,v,z): p=O+U*u+V*v; return Vector((p.x,p.y,z))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
U0,U1,V0,V1=1.25,12.55,22.7,52.0
A='WS374_CCIS_high_block_E_roof_slope_hip_LIDAR_UNVERIFIED'
def ray(name,u,v):
    o=bpy.data.objects[name]; mw=o.matrix_world
    t=BVHTree.FromPolygons([mw@x.co for x in o.data.vertices],[tuple(f.vertices) for f in o.data.polygons])
    loc,n,i,d=t.ray_cast(W(u,v,175),Vector((0,0,-1))); return loc.z if loc else None
zt=ray(A,12.62,40.0); zh=ray(A,8.0,52.08); print('F377A slope edge z',zt,'hip edge z',zh,flush=True)
for name in ['WS365_CCIS_flat_roof_deck_ORTHO_UNVERIFIED','Center for Computing and Information Science roof (LiDAR)',
             'WS368_CCIS_N_end_hip_tile_ORTHO_UNVERIFIED','WS368_CCIS_deck_north_end_ORTHO_UNVERIFIED',A]:
    o=bpy.data.objects[name]; mw=o.matrix_world; mwi=mw.inverted(); n3=mwi.to_3x3().transposed()
    bm=bmesh.new(); bm.from_mesh(o.data); nf0=len(bm.faces)
    def near(f,m=0.6):
        q=[uvz(mw@v.co) for v in f.verts]
        return max(a for a,b,c in q)>U0-m and min(a for a,b,c in q)<U1+m and max(b for a,b,c in q)>V0-m and min(b for a,b,c in q)<V1+m and max(c for a,b,c in q)>154.12
    for (pu,pv,val) in ((1,0,U0),(1,0,U1),(0,1,V0),(0,1,V1)):
        fs=[f for f in bm.faces if near(f)]
        if not fs: continue
        nw=(U*pu+V*pv); co=mwi@(O+nw*val); no=(n3@nw).normalized()
        es=list({e for f in fs for e in f.edges}); vs=list({v for f in fs for v in f.verts})
        bmesh.ops.bisect_plane(bm,geom=fs+es+vs,plane_co=co,plane_no=no,dist=0.0005)
    dele=[]
    for f in bm.faces:
        c=uvz(mw@f.calc_center_median())
        if U0+0.001<c[0]<U1-0.001 and V0+0.001<c[1]<V1-0.001 and c[2]>154.12: dele.append(f)
    bmesh.ops.delete(bm,geom=dele,context='FACES')
    bm.to_mesh(o.data); bm.free(); o.data.update()
    print('F377A cut',name,'faces',nf0,'->',len(o.data.polygons),'deleted',len(dele),flush=True)
# (2)
of=bpy.data.objects['WS376_CCIS_high_block_sunken_strip_floor_walls_LIDAR_UNVERIFIED']; mw=of.matrix_world
bm=bmesh.new(); bm.from_mesh(of.data); dv=[v for v in bm.verts if (mw@v.co).z>154.105]
bmesh.ops.delete(bm,geom=dv,context='VERTS')
tops=[f for f in bm.faces if all(abs((mw@v.co).z-154.10)<0.002 for v in f.verts)]
big=max(tops,key=lambda f:f.calc_area()); bmesh.ops.delete(bm,geom=[f for f in tops if f is not big],context='FACES_ONLY')
bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS'); bm.to_mesh(of.data); bm.free(); of.data.update()
print('F377A WS376 walls removed, faces left',len(of.data.polygons),flush=True)
# (3)
def box(bm,u0,u1,v0,v1,z0,z1,top=1,side=1):
    vs=[bm.verts.new(W(u,v,z)) for z in (z0,z1) for (u,v) in ((u0,v0),(u1,v0),(u1,v1),(u0,v1))]
    for k,f in enumerate(((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7))):
        ff=bm.faces.new([vs[i] for i in f]); ff.material_index=(top if k==1 else side)
bm=bmesh.new(); ZD=156.96; ZF=154.10
for (u0,u1,v0,v1) in ((1.75,4.85,22.7,34.5),(1.75,4.85,35.5,46.5),(8.85,12.0,22.7,30.5),(8.85,12.0,32.5,43.5)):
    box(bm,u0,u1,v0,v1,ZF,ZD,0,1)
box(bm,1.15,1.25,22.7,49.5,ZF,ZD)
box(bm,12.45,12.55,22.7,52.0,ZF,zt-0.01)
box(bm,1.25,12.55,51.92,52.02,ZF,zh-0.01)
box(bm,1.25,11.5,22.6,22.7,ZF,ZD)
# (4) close-up 20261212-1101: dark gap west of the u 1.15 step cheek near the eave = the old scan roof dips to ~151 at u 0.5..1.1,
#     v 53..57. Tile strip u 0.40..1.15 on the ws368 hip plane (156.92 - 0.42*(v-49.5)) minus 3 cm (the ws368 hip wins where it exists).
zs=lambda v: 156.92-(v-49.5)*0.42-0.03
vv=[49.5,51.5,53.5,55.5,56.4]
t=[bm.verts.new(W(u,v,zs(v))) for v in vv for u in (0.40,1.15)]
b=[bm.verts.new(W(u,v,zs(v)-0.05)) for v in vv for u in (0.40,1.15)]
for i in range(len(vv)-1):
    for L,rev in ((t,False),(b,True)):
        q=[L[2*i],L[2*i+1],L[2*i+3],L[2*i+2]]
        f=bm.faces.new(list(reversed(q)) if rev else q); f.material_index=2
    for j in (0,1):
        f=bm.faces.new([t[2*i+j],t[2*i+2+j],b[2*i+2+j],b[2*i+j]]); f.material_index=2
for k in (0,len(vv)-1):
    f=bm.faces.new([t[2*k],t[2*k+1],b[2*k+1],b[2*k]]); f.material_index=2
bmesh.ops.recalc_face_normals(bm,faces=[f for f in bm.faces if f.material_index==2])
# trial ws377b/c close-ups: a small dark slot stayed west of the cheek: the old wall skin and window frames (QF_*, top ~154.32, u -3.6..1.5, v 56.3..56.7) poke ~0.2 m above the ws368 hip eave (154.09); stucco coping cap over that wall top
box(bm,-3.75,1.15,56.20,56.75,154.00,154.36)
NM='WS377_CCIS_high_block_roof_well_deck_blocks_LIDAR_UNVERIFIED'
me=bpy.data.meshes.new(NM); bm.normal_update(); bm.to_mesh(me); bm.free()
def mat_copy(src,new):
    mm=src.copy(); mm.name=new; mm['own_mesh']=1; return mm
me.materials.append(mat_copy(bpy.data.objects['WS365_CCIS_flat_roof_deck_ORTHO_UNVERIFIED'].data.materials[0],'WS377_CCIS_well_deck_top'))
me.materials.append(mat_copy(bpy.data.materials['WS376_CCIS_sunken_strip_wall_stucco'],'WS377_CCIS_well_wall_stucco'))
oa=bpy.data.objects[A]; mwa=oa.matrix_world; best=None
for p in oa.data.polygons:
    c=uvz(mwa@p.center)
    if 2<c[0]<12 and 53<c[1]<56 and p.normal.z>0.5: best=p.material_index; break
me.materials.append(mat_copy(oa.data.materials[best],'WS377_CCIS_step_gap_tile'))
o=bpy.data.objects.new(NM,me)
for c in bpy.data.objects['Center for Computing and Information Science walls'].users_collection: c.objects.link(o)
print('F377A new',o.name,len(me.polygons),[x.name for x in me.materials],flush=True)
