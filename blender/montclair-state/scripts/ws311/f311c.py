# ws311 f311c (merge208 CHAIN, runs before f311b): fill the small holes in the ws310 paving slab just inside the stair foot (the lawn
# cell that showed in front of the bottom riser in the ws310 close-up WIP). 0.25 m raster from 0.5 m inside the fitted foot to 2 m outside it (past
# the band); every slab miss with a slab hit within 0.75 m gets a 0.25 m quad at the mean neighbour height (raise only: never below
# LiDAR ground + 0.03 from grid310b). Concrete, same material as the slab.
import bpy, bmesh, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
TAG='F311C'; OB=bpy.data.objects; MA=bpy.data.materials
P0=Vector((-187.0,-57.87,0)); U=Vector((0.9662,-0.2577,0)); NN=Vector((-0.2577,-0.9662,0))
def W(s,d,z): return P0+U*s+NN*d+Vector((0,0,z))
ms,k,md,S2,dj=7.442,0.679,-17.75,12.143,-10.83
def foot(d): return ms+k*(d-md) if d<dj else S2
J=json.load(open('/workspace/nj-scenes/montclair-state/scripts/ws310/grid310b.json'))
G={(round(r[0]*2),round(r[1]*2)):r[2] for r in J['rows']}
SL=OB['WS310_Kasser_E_plaza_paving_over_lawn_PH02_ORTHO_UNVERIFIED']; KS=[o for o in OB if o.type=='MESH' and o.name.startswith('Kasser') and len(o.data.polygons)<400000]
bvs=BVHTree.FromObject(SL,bpy.context.evaluated_depsgraph_get())
def hit(s,d):
    h=bvs.ray_cast(W(s,d,140),Vector((0,0,-1))); return h[0].z if h[0] else None
C=0.25; cells={}
for jd in range(int(-24/C),int(-4/C)+1):
    d=jd*C; f0=foot(d)
    for i in range(-2,9):
        s=f0+i*C; cells[(i,jd)]=(s,d,hit(s,d))
holes=[(i,jd) for (i,jd),(s,d,z) in cells.items() if z is None and any((i+a,jd+bb) in cells and cells[(i+a,jd+bb)][2] is not None for a in (-3,-2,-1,1,2,3) for bb in (-3,-2,-1,0,1,2,3))]
hits=[(s,d,z) for (s,d,z) in cells.values() if z is not None]
def zc(s,d):
    # inverse-distance height from slab hits within 1 m (continuous across shared corners)
    w=0; t=0
    for hs,hd,hz in hits:
        r2=(hs-s)**2+(hd-d)**2
        if r2<1.0: ww=1/(r2+0.01); w+=ww; t+=ww*hz
    z=t/w if w else None
    g=G.get((round(s*2),round(d*2)))
    if z is not None and g is not None: z=max(z,g+0.03)
    return z
b=bmesh.new(); n=0; VC={}
def vc(s,d):
    key=(round(s,3),round(d,3))
    if key not in VC:
        z=zc(s,d); VC[key]=b.verts.new(W(s,d,(z if z is not None else 0)+0.004)) if z is not None else None
    return VC[key]
for (i,jd) in holes:
    s,d,_=cells[(i,jd)]
    vs=[vc(s+a*C/2,d+bb*C/2) for a,bb in ((-1,-1),(1,-1),(1,1),(-1,1))]
    if any(v is None for v in vs) or len(set(vs))<4: continue
    try: f=b.faces.new(vs)
    except ValueError: continue
    f.normal_update()
    if f.normal.z<0: f.normal_flip()
    n+=1
bmesh.ops.remove_doubles(b,verts=b.verts,dist=0.002)
print(TAG,'hole cells filled',n)
if n:
    nm='WS311_Kasser_E_stair_foot_slab_hole_patch_UNVERIFIED'
    me=bpy.data.meshes.new(nm); b.to_mesh(me); me.materials.append(SL.data.materials[0])
    o=OB.new(nm,me); bpy.data.collections['WS310_Kasser_E_plaza_JOE20261203'].objects.link(o)
    o['source']='ws311 f311c: fills slab holes inside the stair foot (ws310 close-up WIP showed lawn)'
b.free()
