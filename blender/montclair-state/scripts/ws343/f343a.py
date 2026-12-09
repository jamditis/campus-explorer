# ws343 f343a: Cole 2020 addition east face base.
# (1) The concrete landing under the service panel was a 0.45 m deep box with a level top on ground that rises 0.6 m across the
#     2.4 m panel, so it read as a wedge/ramp (ws342 close-up). Removed. In its place the plinth runs on under the panel as a
#     level cast-stone base course with a 8 cm sill nosing under the frame: its exposed face still tapers with the grade, but the
#     sill line and the panel joints make it read as a wall base, not a walkable ramp.
# (2) The plinth followed the grade with a continuous sloped top. Rebuilt as stepped level cast-stone panels (~1.2 m long,
#     tops quantised to 5 cm, capped at 134.93 under the window sills) with 12 mm recessed dark joints between them.
# Panel length, step heights, joint width and whether the real base steps or slopes: UNVERIFIED (no photo of this face at grade).
import bpy, bmesh, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
TAG='F343A'; OB=bpy.data.objects
Wn=Vector((0.9733,-0.2303)); W0=Vector((-96.94,-79.7)); tt=Vector((0.2303,0.9733))
T=OB['Terrain_LiDAR_DTM_1m']; M=T.matrix_world
BT=BVHTree.FromPolygons([M@v.co for v in T.data.vertices],[tuple(p.vertices) for p in T.data.polygons])
def gws(s):
    r=[]
    for o in (0.2,0.6):
        q=W0+tt*s+Wn*o; h=BT.ray_cast(Vector((q.x,q.y,250)),Vector((0,0,-1)))
        if h[0]: r.append(h[0].z)
    return max(r)
def P(s,o,z): q=W0+tt*s+Wn*o; return (q.x,q.y,z)
def wbox(bm,s0,s1,o0,o1,z0,z1,mi=0):
    vs=[bm.verts.new(P(s,o,z)) for z in (z0,z1) for o in (o0,o1) for s in (s0,s1)]
    for f in ((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)):
        fc=bm.faces.new([vs[i] for i in f]); fc.material_index=mi
pl=OB['WS339_Cole_addition_E_plinth_UNVERIFIED']; me=pl.data
assert pl.matrix_world.is_identity or True
MP=bpy.data.materials['WS339_Plinth_grey_cast_stone_UNVERIFIED']
MJ=bpy.data.materials.get('WS343_Plinth_joint_dark_UNVERIFIED')
if MJ is None:
    MJ=bpy.data.materials.new('WS343_Plinth_joint_dark_UNVERIFIED'); MJ.use_nodes=True
    b=MJ.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(0.10,0.10,0.095,1); b.inputs['Roughness'].default_value=0.95
S0,S1=-3.4,18.6; PA,PB=-2.8,-0.4; CAP=134.93; J=0.012
g0=gws(PA); g1=gws(PB); z0=max(g0,g1)
print(TAG,'panel ground',round(g0,3),round(g1,3),'z0',round(z0,3),flush=True)
Mi=pl.matrix_world.inverted()
bm=bmesh.new()
def panels(sa,sb):
    k=max(1,round((sb-sa)/1.2)); return [(sa+(sb-sa)*i/k, sa+(sb-sa)*(i+1)/k) for i in range(k)]
runs=panels(S0,PA)+panels(PB,S1); tops=[]
for a,b in runs:
    gs=[gws(a+(b-a)*t) for t in (0.0,0.25,0.5,0.75,1.0)]
    zt=min(CAP,math.ceil((max(gs)+0.95)/0.05)*0.05); zb=min(gs)-0.5
    a2=a+(J/2 if a>S0+1e-6 and abs(a-PB)>1e-6 else 0); b2=b-(J/2 if b<S1-1e-6 and abs(b-PA)>1e-6 else 0)
    wbox(bm,a2,b2,0.0,0.09,zb,zt,0)              # panel face
    wbox(bm,a2,b2,0.0,0.13,zt,zt+0.06,0)         # cap
    tops.append((a,b,zb,zt))
# joints between neighbouring panels (recessed 1.5 cm, dark)
for (a,b,zb,zt),(c,d,zb2,zt2) in zip(tops,tops[1:]):
    if abs(b-c)>1e-6: continue
    wbox(bm,b-J/2,b+J/2,0.0,0.075,min(zb,zb2),min(zt,zt2)+0.06,1)
# base course under the service panel: level top, sill nosing under the frame
wbox(bm,PA,PB,0.0,0.09,min(g0,g1)-0.5,z0-0.08,0)
wbox(bm,PA-0.04,PB+0.04,0.0,0.17,z0-0.08,z0,0)
wbox(bm,PA-J/2,PA+J/2,0.0,0.075,min(g0,g1)-0.5,z0,1); wbox(bm,PB-J/2,PB+J/2,0.0,0.075,min(g0,g1)-0.5,z0,1)
for v in bm.verts: v.co=Mi@v.co
bm.to_mesh(me); bm.free()
me.materials.clear(); me.materials.append(MP); me.materials.append(MJ); me.update()
print(TAG,'plinth panels',len(runs),'tops',[round(t[3],2) for t in tops],flush=True)
# remove the landing (material 2) from the service panel
sp=OB['WS339_Cole_addition_E_service_panel_UNVERIFIED']; bm=bmesh.new(); bm.from_mesh(sp.data)
lf=[f for f in bm.faces if f.material_index==2]; bmesh.ops.delete(bm,geom=lf,context='FACES')
bm.to_mesh(sp.data); bm.free(); sp.data.update(); print(TAG,'landing faces removed',len(lf),flush=True)
