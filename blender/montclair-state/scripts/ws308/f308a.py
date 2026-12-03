# ws308 f308a (merge208 CHAIN, on main ws307c): Kasser front stair widened east + wrap-around east end (Joe's photo 02, Dec 3 2026).
# Facade frame as f306b: P0 (-187.0,-57.87), u (0.9662,-0.2577) east, n (-0.2577,-0.9662) south.
# Evidence: photo 02 shows the wide white stair continuing past the arcade and wrapping round its right (east) end with side treads.
# 2023 LiDAR (las308.py, 1 m cells): the terrace at 131.8 runs to s ~8, then falls 131.6 / 131.1 / 130.7 / 130.2 at s 8.5..11.5 over
# d -11..-2 (the model's Kasser LiDAR mesh has its own east stair there); the stair rise reaches s ~9 at d -1..1.
# Model before: WS306 stair s 2.2..7.14; at s 7.1..9, d -1.6..0 a notch down to the plaza deck (130.2) beside the terrace.
# Change: one new object WS308_Kasser_stair_E_wrap_PH02_UNVERIFIED: the WS306 treads continue east from s 7.13 and each tread wraps
# round the east end as a side step; each side riser sits where the Kasser slope falls to the next lower tread level (sampled by ray),
# so the mesh never pokes through a tread; band d -1.5 .. front. Same materials (step concrete + nosing). The Kasser mesh's sloped
# cheek wall (see below) is cut. Nothing lowered (rule 6). UNVERIFIED: east end position (+-0.5 m), 4-9 cm level step where the
# WS306 treads meet the mesh's east-stair treads.
import bpy, bmesh, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
TAG='F308A'; OB=bpy.data.objects; MA=bpy.data.materials
P0=Vector((-187.0,-57.87,0)); U=Vector((0.9662,-0.2577,0)); NN=Vector((-0.2577,-0.9662,0))
def W(s,d,z): return P0+U*s+NN*d+Vector((0,0,z))
M_STEP=MA['Kasser_step_concrete_cm']; M_NOSE=MA['Kasser_step_nosing_cm']
K=OB['Alexander Kasser Theater roof (LiDAR)']
# ws308 (after the first build ws308a): the Kasser mesh has its own EAST stair (Kasser_step treads, s 3.4..12.7, d -24..-1.4, rising
# west) with a sloped stucco cheek wall along its south end (d -1.5..-1.0, 130.6 -> 132.1). Photo 02 shows the front stair wrapping
# straight round into that east stair with no wall between, so the cheek wall faces are cut and the wrap band (d -1.5 ..front)
# meets the east stair's treads. The first build's treads over the east stair (d -10.5..-1.5) doubled it and are not built.
bm=bmesh.new(); bm.from_mesh(K.data); kw0=K.matrix_world
ms={sl.name:i for i,sl in enumerate(K.material_slots)}; ST=ms['Arcade_stucco_white_ck']
def SDw(w): q=Vector((w.x,w.y,0))-P0; return q.dot(U), q.dot(NN)
dead=[]
for f in bm.faces:
    if f.material_index!=ST: continue
    pts=[SDw(kw0@v.co) for v in f.verts]; zz=[(kw0@v.co).z for v in f.verts]
    if all(7.0<p[0]<12.8 and -1.6<p[1]<-0.9 for p in pts) and max(zz)>130.5: dead.append(f)
bmesh.ops.delete(bm,geom=dead,context='FACES'); bm.to_mesh(K.data); bm.free(); K.data.update()
print(TAG,'cheek wall faces cut',len(dead))
dg=bpy.context.evaluated_depsgraph_get()
bv=BVHTree.FromObject(K,dg)  # local space
ki=K.matrix_world.inverted(); kw=K.matrix_world
def zA(s,d):
    w=W(s,d,140.0); o=ki@w; dirl=(ki.to_3x3()@Vector((0,0,-1))).normalized()
    h=bv.ray_cast(o,dirl,30.0)
    return (kw@h[0]).z if h[0] is not None else None
Z0,ZT,N,TD=130.24,131.87,10,0.333; H=(ZT-Z0)/N; S1=7.14; SL=S1-0.01; DN=-10.5
lev=[Z0+i*H for i in range(N+1)]
BANDS=[(-1.5,None,(-1.7,-2.5,-3.5))]  # (d0, d1 or None=front, slope samples); north of d -1.5 the Kasser mesh's own east stair stays
Bd=OB['COLE_plaza_deck_bs']; bvB=BVHTree.FromObject(Bd,dg); bi=Bd.matrix_world.inverted(); bw=Bd.matrix_world
def zB(s,d):
    w=W(s,d,140.0); h=bvB.ray_cast(bi@w,(bi.to_3x3()@Vector((0,0,-1))).normalized(),30.0)
    return (bw@h[0]).z if h[0] is not None else None
b=bmesh.new()
def box(s0,s1,d0,d1,z0,z1,mi):
    vs=[b.verts.new(W(s,d,z)) for z in (z0,z1) for d in (d0,d1) for s in (s0,s1)]
    for fi in ((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)): b.faces.new([vs[k] for k in fi]).material_index=mi
near=0; bad=0; SEB=[]
for (d0,d1,DS) in BANDS:
    prof=[]; s=7.5
    while s<13.0:
        v=[zA(s,d) for d in DS]; v=[q for q in v if q is not None]; prof.append((s,max(v) if v else None)); s+=0.05
    SE={}
    for i in range(N,0,-1):
        se=None
        for (s,z) in prof:
            if z is not None and z<=lev[i-1]+0.005: se=s; break
        if se is None: se=SE[i+1]+0.30 if i+1 in SE else 9.0
        SE[i]=se
    SE[N]=max(SE[N],S1+0.6)
    for i in range(N-1,0,-1): SE[i]=max(SE[i],SE[i+1]+0.25)
    SEB.append({i:round(SE[i],2) for i in SE})
    for i in range(1,N):
        zt=lev[i]; df=(N-i)*TD+TD; se=SE[i]
        e1=(df-0.05) if d1 is None else d1
        box(SL,se-0.05,d0,e1,129.80,zt,0)
        if d1 is None: box(SL,se,df-0.05,df,129.80,zt,1)
        box(se-0.05,se,d0,e1,129.80,zt,1)
        # checks over the visible strip of this tread (s SE[i+1]..SE[i])
        s0=SE[i+1]
        for k in range(5):
            s=s0+(se-s0)*(k+0.5)/5
            for dd in (d0+0.2,(d0+e1)/2,e1-0.2):
                za=zA(s,dd)
                if za is not None and za>zt+0.01: bad+=1
                zb=zB(s,dd)
                if zb is not None and abs(zb-zt)<0.015: near+=1
    if d1 is None: box(SL,SE[N],-1.5,TD,129.80,ZT,0)
print(TAG,'SE per band',SEB)
print(TAG,'poke(A over tread)',bad,'near-coplanar with deck B',near)
bmesh.ops.recalc_face_normals(b,faces=b.faces)
me=bpy.data.meshes.new('WS308_Kasser_stair_E_wrap_PH02_UNVERIFIED'); b.to_mesh(me); b.free()
me.materials.append(M_STEP); me.materials.append(M_NOSE)
o=OB.new('WS308_Kasser_stair_E_wrap_PH02_UNVERIFIED',me)
col=bpy.data.collections.get('WS306_Kasser_front_stair_ramp_JOE20261203'); col.objects.link(o)
o['source']='Joe photo 02 2026-12-03 (stair wraps round its east end) + 2023 LiDAR fall s 8.5..11.5; ws308 f308a'
bpy.context.view_layer.update()
