# ws339 f339c (merge208 CHAIN): #348 Student Center north entrance - the ws303 doorway (1.4 x 2.4 m at the back of the notch, threshold 140.55)
# was an open dark void. Fit a dark-aluminium frame + glass door pair + transom + concrete threshold into it (automatic-door symbol on
# the Nov 2025 accessibility map; door type/size/finish UNVERIFIED).
import bpy, bmesh, math
from mathutils import Vector
TAG='F339C'; OB=bpy.data.objects
ref=OB[[n for n in OB.keys() if n.startswith('StudentCenter L0_low')][0]]; coll=ref.users_collection[0]
M_GL=[m for m in bpy.data.materials if m.name.startswith('North_SC_glass_dark')][0]
M_FR=[m for m in bpy.data.materials if m.name.startswith('North_SC_mullion_bla')][0]
M_CC=bpy.data.materials.get('WS339_Threshold_concrete_UNVERIFIED')
A=Vector((-7.03,333.01)); B=Vector((-8.32,333.55)); L=(B-A).length; e=(B-A)/L; nn=Vector((e.y*-1*-1,0)) if False else Vector((0.3827,0.9239))
assert abs(e.dot(nn))<0.02,(e.dot(nn))
def P(s,o,z): q=A+e*s+nn*o; return (q.x,q.y,z)
def box(bm,s0,s1,o0,o1,z0,z1,mi):
    vs=[bm.verts.new(P(s,o,z)) for z in (z0,z1) for o in (o0,o1) for s in (s0,s1)]
    for f in ((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)): bm.faces.new([vs[i] for i in f]).material_index=mi
bm=bmesh.new(); Z0,Z1,ZD=140.55,142.95,142.50; o0,o1=-0.16,-0.08; f=0.07
box(bm,0,f,o0,o1,Z0,Z1,0); box(bm,L-f,L,o0,o1,Z0,Z1,0)               # jambs
box(bm,0,L,o0,o1,Z1-f,Z1,0); box(bm,0,L,o0,o1,ZD,ZD+0.06,0)          # head, transom bar
box(bm,L/2-0.03,L/2+0.03,o0,o1+0.02,Z0,ZD,0)                          # meeting stiles
for s0,s1 in ((f,L/2-0.03),(L/2+0.03,L-f)):
    box(bm,s0,s0+0.05,o0,o1,Z0+0.02,ZD,0); box(bm,s1-0.05,s1,o0,o1,Z0+0.02,ZD,0)   # leaf stiles
    box(bm,s0,s1,o0,o1,Z0,Z0+0.12,0)                                    # bottom rail
    box(bm,s0+0.05,s1-0.05,-0.13,-0.11,Z0+0.12,ZD,1)                    # glass
box(bm,f,L-f,-0.13,-0.11,ZD+0.06,Z1-f,1)                               # transom glass
box(bm,0.55,0.60,o1+0.01,o1+0.05,Z0+0.95,Z0+1.15,0); box(bm,L-0.60,L-0.55,o1+0.01,o1+0.05,Z0+0.95,Z0+1.15,0)  # pull bars
box(bm,-0.15,L+0.15,-0.30,0.45,140.38,Z0+0.01,2)                        # threshold landing
nm='WS339_SC_north_entrance_door_pair_UNVERIFIED'
if nm in OB: OB.remove(OB[nm],do_unlink=True)
me=bpy.data.meshes.new(nm); bm.to_mesh(me); bm.free()
for m in (M_FR,M_GL,M_CC): me.materials.append(m)
ob=OB.new(nm,me); coll.objects.link(ob); ob['source']='ws339 f339c: #348 SC north entrance door pair in the ws303 doorway (type/size UNVERIFIED)'
print(TAG,'door built, opening width %.2f'%L,flush=True)
