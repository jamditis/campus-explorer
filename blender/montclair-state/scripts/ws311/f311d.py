# ws311 f311d (merge208 CHAIN, after f311c + f311b): Joe's photo 02 shows the brick band along the WHOLE east-stair foot, up to the
# ADA ramp's north wall. The ws310/ws311 band stopped at d -4 where the ws310 slab meets the Cole plaza deck. Continue it south on
# the straight foot line (s 12.143) over the deck from d -4.0 to d -1.7 (the ramp's north wall is at d -1.40, ws309), same
# 0.8 m section and UVs; heights = top of deck / slab + 8 mm by BVH (raise only).
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
TAG='F311D'; OB=bpy.data.objects
P0=Vector((-187.0,-57.87,0)); U=Vector((0.9662,-0.2577,0)); NN=Vector((-0.2577,-0.9662,0))
def W(s,d,z): return P0+U*s+NN*d+Vector((0,0,z))
S2=12.143; ACROSS=[-0.3,-0.1,0.1,0.3,0.5,0.65]
dg=bpy.context.evaluated_depsgraph_get()
TS=[BVHTree.FromObject(OB[n],dg) for n in ('COLE_plaza_deck_bs','WS310_Kasser_E_plaza_paving_over_lawn_PH02_ORTHO_UNVERIFIED') if n in OB]
def zat(s,d):
    best=None
    for t in TS:
        h=t.ray_cast(W(s,d,140),Vector((0,0,-1)))
        if h[0] is not None and (best is None or h[0].z>best): best=h[0].z
    return best
BAND=OB['WS311_Kasser_E_stair_foot_brick_band_straight_PH02_UNVERIFIED']; me=BAND.data
b=bmesh.new(); b.from_mesh(me); uv=b.loops.layers.uv.verify()
ds=[-4.0-0.0+(-0.25*0)]+[-4.0+0.25*i for i in range(1,10)]+[-1.7]
ds=sorted(set(round(x,3) for x in ds if x<=-1.7))
rows=[]; L0=22.7
for i,d in enumerate(ds):
    zz=[zat(S2+a,d) for a in ACROSS]
    if any(z is None for z in zz): print(TAG,'miss at d',d); rows.append(None); continue
    rows.append(([b.verts.new(W(S2+a,d,z+0.008)) for a,z in zip(ACROSS,zz)],L0+(d+4.0)))
nq=0
for r0,r1 in zip(rows,rows[1:]):
    if not r0 or not r1: continue
    for q in range(len(ACROSS)-1):
        f=b.faces.new((r0[0][q],r0[0][q+1],r1[0][q+1],r1[0][q])); f.normal_update()
        if f.normal.z<0: f.normal_flip()
        for lp in f.loops:
            for rr in (r0,r1):
                if lp.vert in rr[0]: lp[uv].uv=(rr[1],ACROSS[rr[0].index(lp.vert)]+0.3)
        nq+=1
    a0=r0[0][-1]; a1=r1[0][-1]
    c0=b.verts.new(a0.co-Vector((0,0,0.15))); c1=b.verts.new(a1.co-Vector((0,0,0.15))); b.faces.new((a0,a1,c1,c0))
bmesh.ops.remove_doubles(b,verts=b.verts,dist=0.003)
b.to_mesh(me); b.free(); me.update()
print(TAG,'south extension quads',nq,'d',ds[0],'..',ds[-1])
