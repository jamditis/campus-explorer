# ws376 f376a: CCIS high block, north hip step and the open void west of the WS374 deck fill.
# Close-up renders/test/20261212-1042 (from the N lawn, high) shows an open hole between the WS374 deck fill (u 6.7) and the WS365 deck's
# diagonal edge / the ws368 hip (u ~1.25): the only roof there is the hidden QE_ref hip ring, so you see down into the building.
# 2017 LiDAR (ws373 lid373a.out): u ~1..9.5, v 23..51.5 is a sunken strip at ~154.1; north of v ~52 the 23 deg hip plane
# (156.9 @ v 52 -> 154.7 @ v 57) runs west to u ~3; west of that the roof is ~0.5-1 m lower (step).
# (1) WS374 hip extended west: its four u 6.70 hip verts (top/eave, tile + underside) moved to u 1.25 (the ws368 hip's east edge).
# (2) trim: north soffit/fascia start moved from u 6.70 to 1.25; old cheek at u 6.6 removed; new stucco cheek at u 1.15..1.25 from 154.1
#     up to max(ws368 hip, WS374 hip) for v 49.5..57.2.
# (3) new WS376 object: sunken-strip floor at 154.10 (u 1.25..12.6, v 22.7..56.3, membrane) and stucco side walls 154.1 -> deck underside
#     along the WS374 deck fill west/south edges, the slope start (u 12.55, v 23..31) and the hip's south face (v 52, u 1.25..6.7).
# UNVERIFIED: no photo of the roof; step position (u 1.25 vs LiDAR ~3), floor height from LiDAR (±0.2 m), walls assumed.
import bpy, bmesh
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def W(u,v,z): p=O+U*u+V*v; return Vector((p.x,p.y,z))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
# (1)
oh=bpy.data.objects['WS374_CCIS_high_block_E_roof_slope_hip_LIDAR_UNVERIFIED']; mw=oh.matrix_world; mwi=mw.inverted(); n=0
for v in oh.data.vertices:
    u_,v_,z_=uvz(mw@v.co)
    if abs(u_-6.70)<0.01 and v_>51.85 and min(abs(z_-156.90),abs(z_-156.70))>0.02:
        v.co=mwi@W(1.25,v_,z_); n+=1
oh.data.update(); print('F376A hip verts moved',n,flush=True)
assert n==4
# (2)
ot=bpy.data.objects['WS375_CCIS_high_block_eave_trim_hip_cheek_UNVERIFIED']; mw=ot.matrix_world; mwi=mw.inverted()
bm=bmesh.new(); bm.from_mesh(ot.data)
dele=[v for v in bm.verts if uvz(mw@v.co)[0]<6.695]; bmesh.ops.delete(bm,geom=dele,context='VERTS'); m=0
for v in bm.verts:
    u_,v_,z_=uvz(mw@v.co)
    if abs(u_-6.70)<0.01 and v_>56.5: v.co=mwi@W(1.25,v_,z_); m+=1
def z368(v): return 156.92 if v<=49.5 else max(154.12,156.92-(v-49.5)*0.42)
def z374(v): return 157.0-(v-52.0)*2.4/5.2 if v>=52.0 else None
vs_=[49.5,50.5,51.5,52.0,53.0,54.0,55.0,56.0,56.25,57.2]
top=[(v,max(z368(v),z374(v) or 0)-0.02) for v in vs_]
loop=[(57.2,154.10),(49.5,154.10)]+top
a=[bm.verts.new(mwi@W(1.15,v,z)) for v,z in loop]; b=[bm.verts.new(mwi@W(1.245,v,z)) for v,z in loop]
f=bm.faces.new(a); f.material_index=1; f=bm.faces.new(list(reversed(b))); f.material_index=1
k=len(loop)
for i in range(k):
    f=bm.faces.new([a[i],a[(i+1)%k],b[(i+1)%k],b[i]]); f.material_index=1
bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
bm.normal_update(); bm.to_mesh(ot.data); bm.free(); ot.data.update()
print('F376A trim verts deleted',len(dele),'moved',m,'faces',len(ot.data.polygons),flush=True)
# (3)
def box(bm,u0,u1,v0,v1,z0,z1,mi=0):
    vs=[bm.verts.new(W(u,v,z)) for z in (z0,z1) for (u,v) in ((u0,v0),(u1,v0),(u1,v1),(u0,v1))]
    for f in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
        ff=bm.faces.new([vs[i] for i in f]); ff.material_index=mi
bm=bmesh.new()
box(bm,1.25,12.6,22.7,56.3,154.00,154.10,0)       # floor
box(bm,6.60,6.70,31.0,52.0,154.10,156.70,1)       # W edge of the WS374 deck fill
box(bm,6.70,12.60,30.90,31.0,154.10,156.70,1)     # S edge of the deck fill
box(bm,12.45,12.55,22.7,31.0,154.10,156.78,1)     # under the E slope start
box(bm,1.25,6.70,51.92,52.02,154.10,156.82,1)     # hip south face
me=bpy.data.meshes.new('WS376_CCIS_high_block_sunken_strip_floor_walls_LIDAR_UNVERIFIED'); bm.normal_update(); bm.to_mesh(me); bm.free()
def mat_copy(src,new):
    mm=bpy.data.materials[src].copy(); mm.name=new; mm['own_mesh']=1; return mm
me.materials.append(mat_copy('WS374_CCIS_high_block_E_deck_membrane','WS376_CCIS_sunken_strip_floor_membrane'))
me.materials.append(mat_copy('WS374_CCIS_high_block_E_wall_stucco','WS376_CCIS_sunken_strip_wall_stucco'))
o=bpy.data.objects.new(me.name,me)
for c in bpy.data.objects['Center for Computing and Information Science walls'].users_collection: c.objects.link(o)
print('F376A new',o.name,len(me.polygons),[x.name for x in me.materials],flush=True)
