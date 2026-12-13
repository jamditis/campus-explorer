# ws383 f383a: NEXT (1) CCIS high block north eave west of the step. East of the step the tile runs out over the wall to v 57.20
# (edge z 154.60) above a dark red fascia board (WS375, v 57.03..57.20) and soffit; west of it the WS379 tile slope stopped at v 56.25
# (z 154.10) against the WS380 flat-topped dark red box (v 56.10..56.76, top 154.365) sitting on the wall top boxes (WS377/WS378,
# top 154.36). insp383a.out. Change: WS380 box deleted; new WS383 object carries the tile out over the wall to the same eave line as
# the east hip (v 57.20) with a flatter eave kick (z 154.42 at v 55.80 -> 154.27 at v 57.20, slope ~0.11, clears the stucco skin and
# window heads), a dark red fascia board (v 57.03..57.20) and soffit like WS375, and a dark red end board on the west (hip side).
# The wall top boxes under it (WS377 well wall, WS378 cheek box, top 154.36) lowered to 154.15 so they stay under the tile.
# Step cheek (WS378 m1, u 3.0..3.1) north end face -> dark red eave material (it was a white strip between the two fascias).
# Cheek top face -> dark red too (reads as a verge trim, like the fascias). Evidence added in ws383: architect's 2018 exterior photos
# (clarkecatonhintz.com, refs/cch_mallory/, not committed) show deep dark red sloped soffits and fascias on every CCIS eave.
# UNVERIFIED: no photo of this north eave; profile copied from the east hip of the same block; the eave kick is a modelling choice.
import bpy, bmesh
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
def W(u,v,z): return O+U*u+V*v+Vector((0,0,z))
red=bpy.data.materials['WS375_CCIS_high_block_eave_darkred']; tile=bpy.data.materials['WS379_CCIS_refit_tile']
old=bpy.data.objects['WS380_CCIS_N_eave_coping_cap_W_of_step_UNVERIFIED']; cols=list(old.users_collection)
bpy.data.objects.remove(old,do_unlink=True); print('F383A WS380 cap removed',flush=True)
# lower wall-top boxes
for on,ur in (('WS377_CCIS_high_block_roof_well_deck_blocks_LIDAR_UNVERIFIED',(-3.8,1.2)),('WS378_CCIS_high_block_N_hip_step_u3_LIDAR_UNVERIFIED',(1.05,3.01))):
    o=bpy.data.objects[on]; mw=o.matrix_world; mi=mw.inverted(); n=0
    for vx in o.data.vertices:
        u,v,z=uvz(mw@vx.co)
        if ur[0]<u<ur[1] and 56.15<v<56.8 and abs(z-154.36)<0.005:
            p=mw@vx.co; p.z=154.15; vx.co=mi@p; n+=1
    print('F383A lowered wall-top verts',on[:5],n,flush=True)
# cheek north end face -> red
o=bpy.data.objects['WS378_CCIS_high_block_N_hip_step_u3_LIDAR_UNVERIFIED']; me=o.data; mw=o.matrix_world
if red.name not in [m.name for m in me.materials if m]: me.materials.append(red)
ri=[m.name if m else None for m in me.materials].index(red.name); n=0
for f in me.polygons:
    u,v,z=uvz(mw@f.center); nn=(mw.to_3x3()@f.normal).normalized()
    if f.material_index==1 and 2.99<u<3.11 and v>57.15 and nn.dot(V)>0.9: f.material_index=ri; n+=1
m2=0
for f in me.polygons:
    u,v,z=uvz(mw@f.center); nn=(mw.to_3x3()@f.normal).normalized()
    if f.material_index==1 and 2.99<u<3.11 and 54.4<v<57.21 and nn.z>0.85 and 0.3<nn.dot(V)<0.5: f.material_index=ri; m2+=1
print('F383A cheek end faces -> red',n,'cheek top faces -> red',m2,flush=True)
# new eave
V0,V1,VF,VS=55.80,57.20,57.03,56.70; ZT0,ZT1,TH=154.42,154.27,0.05; ZS=153.94
def zt(v): return ZT0+(ZT1-ZT0)*(v-V0)/(V1-V0)
UE=3.0
def uw(v): return max(-4.60,-3.67-1.5*(v-55.55))
vv=[55.80,56.25,57.20]
bm=bmesh.new()
top=[bm.verts.new(W(uw(v),v,zt(v))) for v in vv]+[bm.verts.new(W(UE,v,zt(v))) for v in vv]
bot=[bm.verts.new(W(uw(v),v,zt(v)-TH)) for v in vv]+[bm.verts.new(W(UE,v,zt(v)-TH)) for v in vv]
F=[]
F.append((bm.faces.new([top[0],top[3],top[4],top[1]]),0)); F.append((bm.faces.new([top[1],top[4],top[5],top[2]]),0))
F.append((bm.faces.new([bot[1],bot[4],bot[3],bot[0]]),0)); F.append((bm.faces.new([bot[2],bot[5],bot[4],bot[1]]),0))
F.append((bm.faces.new([top[2],top[5],bot[5],bot[2]]),0))  # front edge of tile
F.append((bm.faces.new([top[0],top[1],bot[1],bot[0]]),0)); F.append((bm.faces.new([top[1],top[2],bot[2],bot[1]]),0))
F.append((bm.faces.new([top[3],bot[3],bot[4],top[4]]),0)); F.append((bm.faces.new([top[4],bot[4],bot[5],top[5]]),0))
# west end board: hip wedge (kick underside down to WS379 tile top) + end board at u -4.60 down to soffit
w=[bm.verts.new(W(uw(55.80),55.80,zt(55.80)-TH)),bm.verts.new(W(-4.60,56.25,zt(56.25)-TH)),bm.verts.new(W(-4.60,56.25,154.08)),bm.verts.new(W(uw(55.80),55.80,154.38))]
F.append((bm.faces.new(w),1))
e=[bm.verts.new(W(-4.61,56.25,zt(56.25)-TH)),bm.verts.new(W(-4.61,57.20,zt(57.20)-TH)),bm.verts.new(W(-4.61,57.20,ZS)),bm.verts.new(W(-4.61,56.25,ZS))]
F.append((bm.faces.new(e),1))
def box(u0,u1,v0,v1,z0,z1):
    q=[bm.verts.new(W(u,v,z)) for z in (z0,z1) for (u,v) in ((u0,v0),(u1,v0),(u1,v1),(u0,v1))]
    for f in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)): F.append((bm.faces.new([q[i] for i in f]),1))
box(-4.60,UE,VF,V1,ZS,zt(V1)-TH-0.002)  # fascia board
# soffit sloped like the roof (photos 181018_432/437: dark red soffit runs parallel to the roof underside), v 56.55 -> 57.03
sv=[(56.55,154.12),(VF,ZS+0.005)]
s0=[bm.verts.new(W(u,v,z)) for (v,z) in sv for u in (-4.60,UE)]
s1=[bm.verts.new(W(u,v,z+0.04)) for (v,z) in sv for u in (-4.60,UE)]
for f in ((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)):
    q=[(s0+s1)[i] for i in f]; F.append((bm.faces.new(q),1))
for f,m in F: f.material_index=m
bm.normal_update(); me=bpy.data.meshes.new('WS383_CCIS_N_eave_W_of_step_tile_overhang_fascia_UNVERIFIED'); bm.to_mesh(me); bm.free()
me.materials.append(tile); me.materials.append(red)
ob=bpy.data.objects.new(me.name,me)
for c in cols: c.objects.link(ob)
print('F383A eave added',ob.name,'faces',len(me.polygons),'cols',[c.name for c in cols],flush=True)
