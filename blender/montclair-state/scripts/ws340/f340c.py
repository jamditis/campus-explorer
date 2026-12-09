# ws340 f340c (merge208 CHAIN, on ws340b): Codex review on PR #389: the ws339 SC north door pair was one fixed object, so in
# walk mode its stiles blocked the 1.4 m doorway (each half ~0.5 m clear < the 0.6 m walker). Rebuilt on the moving-door
# contract (viewer/doors.js, blender/scripted/building.py door_leaves): the fixed frame (jambs, head, transom, threshold)
# stays WS339_SC_north_entrance_door_pair_UNVERIFIED; the two leaves are DOOR_studentcenter_north_L / _R objects with their
# own materials (door_leaf extra) and a 'door' property (swing, hinge, axis, open from massing.door_swing, span, facing,
# sill, head), so they swing out when the walker comes near and stop colliding once open.
import bpy, bmesh, math, sys
from mathutils import Vector
sys.path.insert(0,'/workspace/repos/ce-ws339/blender/scripted')
import massing
TAG='F340C'; OB=bpy.data.objects
nm='WS339_SC_north_entrance_door_pair_UNVERIFIED'; old=OB[nm]; coll=old.users_collection[0]
M_GL=[m for m in bpy.data.materials if m.name.startswith('North_SC_glass_dark')][0]
M_FR=[m for m in bpy.data.materials if m.name.startswith('North_SC_mullion_bla')][0]
M_CC=bpy.data.materials.get('WS339_Threshold_concrete_UNVERIFIED')
A=Vector((-7.03,333.01)); B=Vector((-8.32,333.55)); L=(B-A).length; e=(B-A)/L; nn=Vector((0.3827,0.9239))
def P(s,o,z): q=A+e*s+nn*o; return (q.x,q.y,z)
def box(bm,s0,s1,o0,o1,z0,z1,mi):
    vs=[bm.verts.new(P(s,o,z)) for z in (z0,z1) for o in (o0,o1) for s in (s0,s1)]
    for f in ((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)): bm.faces.new([vs[i] for i in f]).material_index=mi
Z0,Z1,ZD=140.55,142.95,142.50; o0,o1=-0.16,-0.08; f=0.07
def mk(name,bm,mats):
    if name in OB: OB.remove(OB[name],do_unlink=True)
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    ob=bpy.data.objects.new(name,me); coll.objects.link(ob); return ob
OB.remove(old,do_unlink=True)
bm=bmesh.new()
box(bm,0,f,o0,o1,Z0,Z1,0); box(bm,L-f,L,o0,o1,Z0,Z1,0); box(bm,0,L,o0,o1,Z1-f,Z1,0); box(bm,0,L,o0,o1,ZD,ZD+0.06,0)
box(bm,f,L-f,-0.13,-0.11,ZD+0.06,Z1-f,1); box(bm,-0.15,L+0.15,-0.30,0.45,140.38,Z0+0.01,2)
mk(nm,bm,[M_FR,M_GL,M_CC])
facing=round(math.degrees(math.atan2(nn.x,nn.y))%360.0,1)
for side,(s0,s1,hs) in {'L':(f+0.01,L/2-0.005,f+0.01),'R':(L/2+0.005,L-f-0.01,L-f-0.01)}.items():
    lname='DOOR_studentcenter_north_'+side
    fr=M_FR.copy(); fr.name=lname+'_frame'; fr['door_leaf']=lname
    gl=M_GL.copy(); gl.name=lname+'_glass'; gl['door_leaf']=lname
    bm=bmesh.new(); zb,zt=Z0+0.01,ZD-0.01
    box(bm,s0,s0+0.05,o0,o1,zb,zt,0); box(bm,s1-0.05,s1,o0,o1,zb,zt,0)
    box(bm,s0,s1,o0,o1,zb,zb+0.12,0); box(bm,s0,s1,o0,o1,zt-0.05,zt,0)
    box(bm,s0+0.05,s1-0.05,-0.13,-0.11,zb+0.12,zt-0.05,1)
    free=s1 if hs==s0 else s0; ps=free-0.12 if free==s1 else free+0.07
    box(bm,ps,ps+0.05,o1+0.01,o1+0.05,Z0+0.95,Z0+1.15,0)
    ob=mk(lname,bm,[fr,gl])
    hinge,ang=massing.door_swing(P(hs,0,0)[:2] if False else tuple(A+e*hs+nn*(-0.12)),tuple(A+e*free+nn*(-0.12)),"at",(nn.x,nn.y))
    ob['door']={"id":"studentcenter_north","building":"studentcenter","kind":"swing",
        "hinge":[round(hinge[0],3),round(hinge[1],3),round(Z0,3)],"axis":[0,0,1],"open":ang,
        "span":[[round(c,3) for c in P(s,0,0)[:2]] for s in (s0,s1)],"facing":facing,"sill":Z0,"head":ZD}
    print(TAG,lname,'hinge',ob['door']['hinge'],'open',ang,'facing',facing,flush=True)
