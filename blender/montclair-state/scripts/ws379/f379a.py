# ws379 f379a: CCIS high block north hip west part refit to the 2017 scan (lid379a.out).
# Scan, u -1..3, north of the ridge: ~156.6 at v 52.5, 155.6 at v 54, 154.9 at v 55, 154.25 at v 56 -> z = 156.6 - 0.67 (v - 52.5),
# capped at 156.90 (ridge/flat at u 0.3..1.25, scan 156.8-156.9), meeting the old ws368 hip (156.92 - 0.42 (v - 49.5)) at the eave
# (v 56.25, 154.09). The ws368 plane started 2.5 m too far south and sat 0.5-1.0 m low at v 52.5-54.5, which made the ~1 m step
# against the WS374 hip at u 1.25. Lift = new - old surface, applied per vertex after bisecting along the new hip line
# (west slope 156.21 + 0.45 u meets the new plane) and v 52.05 / 56.25.
# Then the step is moved to u 3.0 for v > 52.05 too (scan step at u ~3.25 in every row v 53..56): WS374 hip + WS375 trim/cheek cut
# in u 1.10..3.0, v > 52.05; WS378 step face at v 54.5 deleted; new slab u 1.15..3.05, v 52.05..54.1 on the new plane; cheek at u 3.0
# carried south to v 52.05 (top on the WS374 plane).
# UNVERIFIED: 2017 scan only (+-0.3 m, may predate the 2018 roof); no photo of this roof.
import bpy, bmesh
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def W(u,v,z): p=O+U*u+V*v; return Vector((p.x,p.y,z))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
INF=1e9
zW=lambda u: 156.21+0.45*u if u<0.3 else INF
z68=lambda v: 156.92-0.42*(v-49.5)
zN=lambda v: min(156.90,156.6-0.67*(v-52.5))
zA=lambda v: 157.0-0.4615*(v-52.0)
def base(u,v,west=True): return min(zW(u) if west else INF, z68(v))
def new(u,v,west=True): return max(base(u,v,west),min(zW(u) if west else INF, zN(v)))
def lift(u,v,west=True):
    if v<49.5 or v>56.25: return 0.0
    return new(u,v,west)-base(u,v,west)
# hip line direction: 0.45 u + 0.67 v = 156.6 + 0.67*52.5 - 156.21 = 35.565
HN=(U*0.45+V*0.67); hl=HN.length; HN=HN/hl; HC=35.565/hl
def bis(o,planes,sel):
    mw=o.matrix_world; mwi=mw.inverted(); n3=mwi.to_3x3().transposed()
    bm=bmesh.new(); bm.from_mesh(o.data)
    for nw,val in planes:
        fs=[f for f in bm.faces if sel([uvz(mw@v.co) for v in f.verts])]
        if not fs: continue
        es=list({e for f in fs for e in f.edges}); vs=list({v for f in fs for v in f.verts})
        bmesh.ops.bisect_plane(bm,geom=fs+es+vs,plane_co=mwi@(O+nw*val),plane_no=(n3@nw).normalized(),dist=0.0005)
    return bm
def apply_lift(o,bm,vsel,west=True,tag=''):
    mw=o.matrix_world; mwi=mw.inverted(); n=0; mx=0
    for v in bm.verts:
        p=mw@v.co; u,vv,z=uvz(p)
        if not vsel(u,vv,z): continue
        d=lift(u,vv,west)
        if d>1e-4:
            v.co=mwi@Vector((p.x,p.y,z+d)); n+=1; mx=max(mx,d)
    bm.to_mesh(o.data); bm.free(); o.data.update()
    print('F379A lift',tag,o.name,'verts',n,'max %.3f'%mx,flush=True)
# 1. WS368 hip tile
o=bpy.data.objects['WS368_CCIS_N_end_hip_tile_ORTHO_UNVERIFIED']
reg=lambda q: max(b for a,b,c in q)>49.4 and min(b for a,b,c in q)<56.4 and max(c for a,b,c in q)>153.8
bm=bis(o,[(HN,HC),(V,52.05),(V,56.25)],reg)
apply_lift(o,bm,lambda u,v,z: 49.45<v<56.3 and z>base(u,v)-0.6,True,'hip')
# 2. WS377 strip/walls under the ws368 hip edge (u 0.3..1.3): only verts within 0.15 m of the old hip surface
o=bpy.data.objects['WS377_CCIS_high_block_roof_well_deck_blocks_LIDAR_UNVERIFIED']
reg2=lambda q: max(a for a,b,c in q)>0.25 and min(a for a,b,c in q)<1.35 and max(b for a,b,c in q)>49.4 and min(b for a,b,c in q)<56.3
bm=bis(o,[(V,52.05)],reg2)
apply_lift(o,bm,lambda u,v,z: 0.25<u<1.35 and 49.45<v<56.3 and abs(z-base(u,v,False))<0.15,False,'strip')
# 3. WS378: lift the slab (material 0), delete the v 54.5 step face (now replaced by the continuous plane)
o=bpy.data.objects['WS378_CCIS_high_block_N_hip_step_u3_LIDAR_UNVERIFIED']; mw=o.matrix_world
bm=bmesh.new(); bm.from_mesh(o.data)
dele=[f for f in bm.faces if f.material_index==1 and (lambda c: 1.1<c[0]<3.01 and 54.4<c[1]<54.6 and c[2]>154.5)(uvz(mw@f.calc_center_median()))]
bmesh.ops.delete(bm,geom=dele,context='FACES')
loose=[v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm,geom=loose,context='VERTS')
print('F379A WS378 step face faces deleted',len(dele),flush=True)
slabv={v for f in bm.faces if f.material_index==0 for v in f.verts}
mwi=mw.inverted(); n=0
for v in slabv:
    p=mw@v.co; u,vv,z=uvz(p); d=lift(u,vv,False)
    if d>1e-4: v.co=mwi@Vector((p.x,p.y,z+d)); n+=1
bm.to_mesh(o.data); bm.free(); o.data.update(); print('F379A WS378 slab verts lifted',n,flush=True)
# 4. cut WS374 hip + WS375 trim/cheek in u 1.10..3.0, v > 52.05
US,VS=3.0,52.05
for name in ('WS374_CCIS_high_block_E_roof_slope_hip_LIDAR_UNVERIFIED','WS375_CCIS_high_block_eave_trim_hip_cheek_UNVERIFIED'):
    o=bpy.data.objects[name]; mw=o.matrix_world; nf0=len(o.data.polygons)
    near=lambda q: max(a for a,b,c in q)>1.0 and min(a for a,b,c in q)<3.6 and max(b for a,b,c in q)>VS-0.6 and max(c for a,b,c in q)>153.5
    bm=bis(o,[(U,US),(V,VS)],near)
    dele=[f for f in bm.faces if (lambda c: 1.10<c[0]<US-0.001 and c[1]>VS+0.001 and c[2]>153.5)(uvz(mw@f.calc_center_median()))]
    bmesh.ops.delete(bm,geom=dele,context='FACES')
    bm.to_mesh(o.data); bm.free(); o.data.update()
    print('F379A cut',name,'faces',nf0,'->',len(o.data.polygons),'deleted',len(dele),flush=True)
# 5. new slab u 1.15..3.05, v 52.05..54.1 on the new plane (top -0.03, 5 cm), cheek u 3.0..3.1 v 52.0..54.5
bm=bmesh.new()
vv=[52.05,52.5,53.0,53.5,54.1]; uu=(1.15,3.05)
t=[bm.verts.new(W(u,v,zN(v)-0.03)) for v in vv for u in uu]; b=[bm.verts.new(W(u,v,zN(v)-0.08)) for v in vv for u in uu]
for i in range(len(vv)-1):
    for L,rev in ((t,False),(b,True)):
        q=[L[2*i],L[2*i+1],L[2*i+3],L[2*i+2]]; f=bm.faces.new(list(reversed(q)) if rev else q); f.material_index=0
    for j in (0,1):
        f=bm.faces.new([t[2*i+j],t[2*i+2+j],b[2*i+2+j],b[2*i+j]]); f.material_index=0
for k in (0,len(vv)-1):
    f=bm.faces.new([t[2*k],t[2*k+1],b[2*k+1],b[2*k]]); f.material_index=0
bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
cv=[52.0,52.5,53.0,53.5,54.0,54.45]
bot=[bm.verts.new(W(u,v,zN(v)-0.15)) for v in cv for u in (US,US+0.10)]
top=[bm.verts.new(W(u,v,zA(v)-0.01)) for v in cv for u in (US,US+0.10)]
for i in range(len(cv)-1):
    for j in (0,1):
        f=bm.faces.new([bot[2*i+j],bot[2*i+2+j],top[2*i+2+j],top[2*i+j]]); f.material_index=1
    f=bm.faces.new([top[2*i],top[2*i+1],top[2*i+3],top[2*i+2]]); f.material_index=1
    f=bm.faces.new([bot[2*i],bot[2*i+2],bot[2*i+3],bot[2*i+1]]); f.material_index=1
f=bm.faces.new([bot[0],bot[1],top[1],top[0]]); f.material_index=1
bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
NM='WS379_CCIS_high_block_N_hip_W_part_refit_LIDAR_UNVERIFIED'
me=bpy.data.meshes.new(NM); bm.normal_update(); bm.to_mesh(me); bm.free()
def mat_copy(src,new):
    mm=src.copy(); mm.name=new; mm['own_mesh']=1; return mm
me.materials.append(mat_copy(bpy.data.materials['WS378_CCIS_step_tile'],'WS379_CCIS_refit_tile')); me.materials.append(mat_copy(bpy.data.materials['WS378_CCIS_step_stucco'],'WS379_CCIS_refit_stucco'))
o=bpy.data.objects.new(NM,me)
for c in bpy.data.objects['Center for Computing and Information Science walls'].users_collection: c.objects.link(o)
print('F379A new',o.name,len(me.polygons),flush=True)
