# ws369 f369a: CCIS deck west edge. The ws365 deck follows the LiDAR plateau, a world-axis rectangle about 22 deg off the building, so its
# west part (u < 0.3) ran out over the west tile slope on a diagonal and, at v 33..44, past the west wall (u ~-4.2) by up to ~2.3 m,
# with a 1 m fascia hanging over nothing (the "NW edge proud of the west slope" in the ws368 close-up). The NJ 2020 ortho puts the deck at
# u ~0..11 and tile on the west slope (u -6..-1). LiDAR (insp369a): for v 35..53 the west slope is a clean plane z = 154.42 + 0.447 (u + 4.0)
# from the eave at u -4.0 up to ~156.0 at u -0.5, then a ~0.7 m step up to the 156.92 deck within one LiDAR post: read as a low parapet.
# Changes: (1) the ws365 deck is cut on u = 0.3 (same line as the ws368 strip's west edge) and the part west of it removed; (2) LiDAR roof
# vertices at u -4.3..0.3, v 35..50.5 above that plane are lowered onto it (no vertex is raised); Roof_tile_or_membrane faces west of
# u 0.3 (v 22.6..50.5) -> WS363 tile ring (attr ws369_mi_prev); (3) the ws368 hip tile mesh west of u 0.3 is capped by the same plane and
# faces lying on the LiDAR are dropped; (4) the ws368 strip's west coping is removed and one straight coping + stucco parapet face is built
# along u = 0.3 from the deck's SW corner to v 49.5 (WS369_CCIS_deck_W_edge_parapet_coping_LIDAR_UNVERIFIED).
# UNVERIFIED: parapet height (LiDAR step, no photo), the plane (LiDAR fit), stucco vs grey face.
import bpy, bmesh, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0)); Z=Vector((0,0,1))
def W(u,v,z): return O+U*u+V*v+Z*z
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
ZD=156.96; UC=0.3
def PW(u): return 154.42+0.447*(u+4.0)
ro=bpy.data.objects['Center for Computing and Information Science roof (LiDAR)']; me=ro.data; mw=ro.matrix_world; mwi=mw.inverted()
# (2) LiDAR roof: lower verts above the plane, move membrane faces west of the cut to the tile ring
# REV b: ws369a left a row of LiDAR triangles (world-axis 1 m grid, diagonal to the cut) poking up in front of the parapet as teeth
# (test 2039). Cap region A (v 35..50.5, u -4.3..1.5) at the plane; region B (v 26.5..35, u -1.5..1.5) at the plane raised by
# d(v) = LiDAR(u -1.5) - plane(-1.5) (0..1 m) so it meets the untouched slope at u -1.5. Verts under the deck (u 0.3..1.5) are only lowered.
bo=bmesh.new(); bo.from_mesh(me); bo.transform(mw); bvho=BVHTree.FromBMesh(bo); bo.free()
def hz0(u,v):
    p=W(u,v,0); h=bvho.ray_cast(Vector((p.x,p.y,170)),Vector((0,0,-1)),40); return None if h[0] is None else h[0].z
DV={}
def dv(v):
    k=round(v*2)/2
    if k not in DV:
        h=hz0(-1.5,k); DV[k]=0.0 if h is None else max(0.0,min(1.0,h-PW(-1.5)))
    return DV[k]
nl=0
for vt in me.vertices:
    p=mw@vt.co; u,v,z=uvz(p)
    if z<=153.5: continue
    if -4.3<u<1.5 and 35.0<=v<=50.5: cap=PW(u)
    elif -1.5<u<1.5 and 26.5<=v<35.0: cap=PW(u)+dv(v)
    else: continue
    if z>cap+0.005: p.z=cap; vt.co=mwi@p; nl+=1
names=[m.name if m else None for m in me.materials]
si=names.index('Roof_tile_or_membrane'); ri=names.index('WS363_CCIS_roof_tile_ring')
if 'ws369_mi_prev' not in me.attributes: me.attributes.new('ws369_mi_prev','INT','FACE')
pa=me.attributes['ws369_mi_prev']; nf=0
for f in me.polygons:
    pa.data[f.index].value=f.material_index
    c=mw@f.center; u,v,z=uvz(c)
    if f.material_index==si and -10<u<UC and 22.6<v<50.5 and z>153.5: f.material_index=ri; nf+=1
me.update(); print('F369B LiDAR verts lowered',nl,'faces -> tile ring',nf)
bb0=bmesh.new(); bb0.from_mesh(me); bb0.transform(mw); bvh=BVHTree.FromBMesh(bb0); bb0.free()
def hitz(x,y):
    h=bvh.ray_cast(Vector((x,y,170)),Vector((0,0,-1)),40); return None if h[0] is None else h[0].z
# (1) cut the ws365 deck on u = UC
dk=bpy.data.objects['WS365_CCIS_flat_roof_deck_ORTHO_UNVERIFIED']; dme=dk.data; dw=dk.matrix_world
bm=bmesh.new(); bm.from_mesh(dme); bm.transform(dw)
co=W(UC,0,0); co.z=0
bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=co,plane_no=U,clear_inner=True)
bm.transform(dw.inverted()); n0=len(dme.polygons); bm.to_mesh(dme); bm.free(); dme.update()
# deck's south-west extent on the cut (lowest v of membrane verts on the cut)
vs=[uvz(dw@vt.co)[1] for vt in dme.vertices if abs(uvz(dw@vt.co)[0]-UC)<0.01 and abs((dw@vt.co).z-ZD)<0.005]
V0=min(vs); print('F369B deck faces',n0,'->',len(dme.polygons),'cut v %.2f..%.2f'%(V0,max(vs)))
# (4) ws368 strip: drop its west coping (faces of the coping material with centre u < 0.6, v < 49.3)
st=bpy.data.objects['WS368_CCIS_deck_north_end_ORTHO_UNVERIFIED']; sme=st.data; sw=st.matrix_world
bm=bmesh.new(); bm.from_mesh(sme)
kill=[f for f in bm.faces if f.material_index==1 and (lambda t: t[0]<0.6 and t[1]<49.3)(uvz(sw@f.calc_center_median()))]
bmesh.ops.delete(bm,geom=kill,context='FACES'); bm.to_mesh(sme); bm.free(); sme.update(); print('F369B strip W coping faces removed',len(kill))
# (3) ws368 hip tile mesh west of the cut: cap by the plane, drop faces on the LiDAR
hp=bpy.data.objects['WS368_CCIS_N_end_hip_tile_ORTHO_UNVERIFIED']; hme=hp.data; hw=hp.matrix_world; hwi=hw.inverted()
bm=bmesh.new(); bm.from_mesh(hme); nc=0
for vt in bm.verts:
    p=hw@vt.co; u,v,z=uvz(p)
    if u<UC+0.01 and v>=35.0:
        hz=hitz(p.x,p.y); t=min(z,PW(u)); t=max(t,(hz or -1e9)+0.01)
        if abs(t-z)>1e-4: p.z=t; vt.co=hwi@p; nc+=1
dead=[]
for f in bm.faces:
    if all((lambda p: (lambda hz: hz is not None and (p.z-hz)<0.03)(hitz(p.x,p.y)))(hw@vt.co) for vt in f.verts): dead.append(f)
bmesh.ops.delete(bm,geom=dead,context='FACES'); bm.to_mesh(hme); bm.free(); hme.update()
print('F369B hip verts capped',nc,'faces on LiDAR dropped',len(dead),'left',len(hme.polygons))
# new straight west edge: coping (ws365 profile, grey) + parapet face (stucco) along u = UC from V0 to 49.5
M=bpy.data.materials
stucco=[m for m in M if m.name.startswith('QE_CCIS_stucco_no_shader_windo')][0]
cop=dme.materials[1]
V1=49.5; n=max(1,int(round((V1-V0)/0.5)))
bm=bmesh.new()
def low(u,v):
    p=W(u-0.15,v,0); h=hitz(p.x,p.y)
    return ZD-max(0.30,min(1.2,ZD-((h if h is not None else ZD)-0.10)))
prev=None
for i in range(n+1):
    v=V0+(V1-V0)*i/n; a=W(UC,v,0)
    A=bm.verts.new((a.x,a.y,low(UC,v))); D=bm.verts.new((a.x,a.y,ZD+0.08))
    G=bm.verts.new(tuple(W(UC+0.25,v,ZD+0.08))); G2=bm.verts.new(tuple(W(UC+0.25,v,ZD-0.01)))
    cur=(A,D,G,G2)
    if prev:
        pA,pD,pG,pG2=prev
        f=bm.faces.new((pA,A,D,pD)); f.material_index=1
        f=bm.faces.new((pD,D,G,pG)); f.material_index=0
        f=bm.faces.new((pG,G,G2,pG2)); f.material_index=0
    prev=cur
# end caps (south: at V0, north: at 49.5 joins the strip's north coping)
for (A,D,G,G2),s in ((bm.verts[0:4],1),):
    pass
bm.normal_update()
for f in bm.faces:
    c=f.calc_center_median(); u,v,z=uvz(c)
    if f.material_index==1 and f.normal.dot(U)>0: f.normal_flip()
    if f.material_index==0 and abs(f.normal.z)>0.5 and f.normal.z<0: f.normal_flip()
nm='WS369_CCIS_deck_W_edge_parapet_coping_LIDAR_UNVERIFIED'
m2=bpy.data.meshes.new(nm); bm.to_mesh(m2); bm.free()
m2.materials.append(cop); m2.materials.append(stucco)
ob=bpy.data.objects.new(nm,m2); dk.users_collection[0].objects.link(ob)
lows=[low(UC,V0+(V1-V0)*i/n) for i in range(n+1)]
print('F369B W edge faces',len(m2.polygons),'parapet bottom %.2f..%.2f'%(min(lows),max(lows)))
