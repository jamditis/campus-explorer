# ws378 f378b = f378a with the tile slab widened west to u -0.30 and 1 cm lower (closes the dark slot: old scan roof visible between the ws368 hip edge and the WS377 strip at u ~0.3, v 55..55.9)
# ws378 f378a: CCIS high block north hip step moved from u 1.25 to u 3.0 north of v 54.5 (2017 LiDAR: west of u ~3.25 the roof is
# 0.5-1.2 m lower from v ~54.5 north, ws377 lid377a/lid373a). u 3.0 = where the WS374 north wall (top 154.90) meets the older
# QF/WS370 wall (top 154.32), insp378a.out. The ws368 hip plane (156.92 - 0.42*(v-49.5)) is carried east to u 3.05 first (new tile),
# then the WS374 hip and its WS375 trim/cheek are cut in u 1.10..3.0, v > 54.5. New stucco step face at v 54.5 (u 1.15..3.0) and
# cheek at u 3.0..3.1 (v 54.5..57.2); coping cap over the older wall top carried from u 1.15 to 3.0.
# UNVERIFIED: 2017 scan only (may predate the 2018 roof), no photo; step position +-0.5 m.
import bpy, bmesh
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def W(u,v,z): p=O+U*u+V*v; return Vector((p.x,p.y,z))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
US,VS=3.0,54.5
zA=lambda v: 157.0-0.4615*(v-52.0)
zs=lambda v: 156.92-(v-49.5)*0.42-0.03
for name,u0 in (('WS374_CCIS_high_block_E_roof_slope_hip_LIDAR_UNVERIFIED',1.10),('WS375_CCIS_high_block_eave_trim_hip_cheek_UNVERIFIED',1.10)):
    o=bpy.data.objects[name]; mw=o.matrix_world; mwi=mw.inverted(); n3=mwi.to_3x3().transposed()
    bm=bmesh.new(); bm.from_mesh(o.data); nf0=len(bm.faces)
    def near(f,m=0.6):
        q=[uvz(mw@v.co) for v in f.verts]
        return max(a for a,b,c in q)>u0-m and min(a for a,b,c in q)<US+m and max(b for a,b,c in q)>VS-m and max(c for a,b,c in q)>153.5
    for (nw,val) in ((U,US),(V,VS)):
        fs=[f for f in bm.faces if near(f)]
        if not fs: continue
        co=mwi@(O+nw*val); no=(n3@nw).normalized()
        es=list({e for f in fs for e in f.edges}); vs=list({v for f in fs for v in f.verts})
        bmesh.ops.bisect_plane(bm,geom=fs+es+vs,plane_co=co,plane_no=no,dist=0.0005)
    dele=[f for f in bm.faces if (lambda c: u0<c[0]<US-0.001 and c[1]>VS+0.001 and c[2]>153.5)(uvz(mw@f.calc_center_median()))]
    bmesh.ops.delete(bm,geom=dele,context='FACES')
    bm.to_mesh(o.data); bm.free(); o.data.update()
    print('F378B cut',name,'faces',nf0,'->',len(o.data.polygons),'deleted',len(dele),flush=True)
def box(bm,u0,u1,v0,v1,z0,z1,mi=1,ztop=None):
    zt=(lambda u,v:z1) if ztop is None else ztop
    vs=[bm.verts.new(W(u,v,z0)) for (u,v) in ((u0,v0),(u1,v0),(u1,v1),(u0,v1))]+[bm.verts.new(W(u,v,zt(u,v))) for (u,v) in ((u0,v0),(u1,v0),(u1,v1),(u0,v1))]
    for f in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
        ff=bm.faces.new([vs[i] for i in f]); ff.material_index=mi
bm=bmesh.new()
# tile on the ws368 hip plane, u 1.10..3.05, v 54.4..56.4 (5 cm slab)
vv=[54.0,55.0,56.0,56.4]; uu=(-0.30,3.05)  # f378b: west edge to u -0.30 under the ragged ws368 hip edge (ray378a.out: old scan roof seen at u ~0.28)
t=[bm.verts.new(W(u,v,zs(v)-0.01)) for v in vv for u in uu]; b=[bm.verts.new(W(u,v,zs(v)-0.06)) for v in vv for u in uu]
for i in range(len(vv)-1):
    for L,rev in ((t,False),(b,True)):
        q=[L[2*i],L[2*i+1],L[2*i+3],L[2*i+2]]; f=bm.faces.new(list(reversed(q)) if rev else q); f.material_index=0
    for j in (0,1):
        f=bm.faces.new([t[2*i+j],t[2*i+2+j],b[2*i+2+j],b[2*i+j]]); f.material_index=0
for k in (0,len(vv)-1):
    f=bm.faces.new([t[2*k],t[2*k+1],b[2*k+1],b[2*k]]); f.material_index=0
bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
box(bm,1.15,US,VS-0.05,VS+0.05,zs(VS)-0.10,zA(VS)-0.01)                     # north-facing step face
box(bm,US,US+0.10,VS-0.05,57.2,153.95,0,1,lambda u,v: zA(v)-0.01)          # west-facing cheek, top on the WS374 hip plane
box(bm,1.10,US,56.20,56.75,154.00,154.36)                                   # coping cap over the older wall top
NM='WS378_CCIS_high_block_N_hip_step_u3_LIDAR_UNVERIFIED'
me=bpy.data.meshes.new(NM); bm.normal_update(); bm.to_mesh(me); bm.free()
def mat_copy(src,new):
    mm=src.copy(); mm.name=new; mm['own_mesh']=1; return mm
me.materials.append(mat_copy(bpy.data.materials['WS377_CCIS_step_gap_tile'],'WS378_CCIS_step_tile'))
me.materials.append(mat_copy(bpy.data.materials['WS377_CCIS_well_wall_stucco'],'WS378_CCIS_step_stucco'))
o=bpy.data.objects.new(NM,me)
for c in bpy.data.objects['Center for Computing and Information Science walls'].users_collection: c.objects.link(o)
print('F378B new',o.name,len(me.polygons),[x.name for x in me.materials],flush=True)
