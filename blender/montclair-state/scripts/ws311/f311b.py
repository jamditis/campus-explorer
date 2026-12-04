# ws311 f311b (merge208 CHAIN, after f311c; f311a + interpolation, outer skirt, heights from slab + hole patch): self-review fix of ws310's stair-foot brick band (WIPs 20261203-1719..1724).
# ws310 built the band row by row from the 0.5 m stair-foot cells, so it stepped in plan every 0.5 m, had no UVs (rendered
# flat grey) and left a lawn cell showing at the stair foot. Joe's photo 02 shows one straight brick band along the stair
# foot. Rebuild it as two straight runs fitted to the Kasser mesh stair foot (least squares on the grid310b foot cells:
# a diagonal run d -24..-11 and the straight run s 12 from d -11 to -4), 0.8 m wide, tucked 0.15 m under the bottom tread,
# with UVs in metres. Heights: paving slab + 8 mm by BVH, never below LiDAR ground + 0.03 (house rule 6: raise only).
import bpy, bmesh, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
TAG='F311B'; OB=bpy.data.objects; MA=bpy.data.materials
P0=Vector((-187.0,-57.87,0)); U=Vector((0.9662,-0.2577,0)); NN=Vector((-0.2577,-0.9662,0))
def W(s,d,z): return P0+U*s+NN*d+Vector((0,0,z))
J=json.load(open('/workspace/nj-scenes/montclair-state/scripts/ws310/grid310b.json'))
G={}
for s,d,ter,fp,kas,deck,edge,bld,road in J['rows']:
    G[(round(s*2),round(d*2))]=(ter,fp,kas,deck,bld,road)
def code(k):
    ter,fp,kas,deck,bld,road=G[k]; t=ter if ter is not None else -1
    if bld and bld>t+1: return 'B'
    if kas and kas>t+0.03: return 'K'
    if deck and deck>t-0.02: return 'D'
    if road and road>t-0.02: return 'R'
    return 'L'
feet={}
for j in range(-48,-7):
    sf=None
    for i in range(-4,61):
        if (i,j) in G and code((i,j))=='K' and G[(i,j)][2]<(G[(i,j)][0] or 0)+0.45: sf=i
        elif (i,j) in G and code((i,j))=='K': continue
        elif sf is not None: break
    if sf is not None: feet[j/2]=sf/2+0.25   # outer edge of the last stair cell
A=[(d,s) for d,s in feet.items() if d<=-11.5]
n=len(A); md=sum(d for d,_ in A)/n; ms=sum(s for _,s in A)/n
k=sum((d-md)*(s-ms) for d,s in A)/sum((d-md)**2 for d,_ in A)
S2=sum(s for d,s in feet.items() if d>=-10.5)/len([1 for d in feet if d>=-10.5])
dj=md+(S2-ms)/k   # where the diagonal run meets the straight run
print(TAG,'fit diagonal s=%.3f+%.3f*(d-%.2f); straight s=%.3f; joint d=%.2f'%(ms,k,md,S2,dj))
def foot(d): return ms+k*(d-md) if d<dj else S2
def ground(s,d):
    v=G.get((round(s*2),round(d*2)))
    return v[0] if v and v[0] is not None else None
SL=OB['WS310_Kasser_E_plaza_paving_over_lawn_PH02_ORTHO_UNVERIFIED']
_dg=bpy.context.evaluated_depsgraph_get(); _PT=OB.get('WS311_Kasser_E_stair_foot_slab_hole_patch_UNVERIFIED')
_bl=[BVHTree.FromObject(SL,_dg)]+([BVHTree.FromObject(_PT,_dg)] if _PT else [])
class _B:
    def ray_cast(self,o,dv):
        best=(None,)
        for t in _bl:
            h=t.ray_cast(o,dv)
            if h[0] is not None and (best[0] is None or h[0].z>best[0].z): best=h
        return best
bvs=_B()
def zat(s,d):
    h=bvs.ray_cast(W(s,d,140),Vector((0,0,-1)))
    z=h[0].z if h[0] else None
    g=ground(s,d)
    if z is None and g is None: return None
    return max(x for x in (z,(g+0.03) if g is not None else None) if x is not None)
for _n in ('WS311_Kasser_E_stair_foot_brick_band_straight_PH02_UNVERIFIED',):
    _o=OB.get(_n)
    if _o:
        _m=_o.data; bpy.data.objects.remove(_o); bpy.data.meshes.remove(_m)
OLD=OB.get('WS310_Kasser_E_stair_foot_brick_band_PH02_UNVERIFIED')
M_BR=MA['North_Feliciano_paver_brick_red']
col=bpy.data.collections['WS310_Kasser_E_plaza_JOE20261203']
if OLD:
    me0=OLD.data; bpy.data.objects.remove(OLD); bpy.data.meshes.remove(me0)
ACROSS=[-0.3,-0.1,0.1,0.3,0.5,0.65]   # metres outward from the fitted foot (first strip tucked under the bottom tread)
ds=[-24.0+0.25*i for i in range(int((-4.0+24.0)/0.25)+1)]
if all(abs(d-dj)>0.05 for d in ds): ds=sorted(ds+[dj])
RZ=[]
for d in ds:
    s0=foot(d); zz=[zat(s0+a,d) for a in ACROSS]
    RZ.append([d,s0,zz])
nmiss=0
for q in range(len(ACROSS)):
    good=[(i,r[2][q]) for i,r in enumerate(RZ) if r[2][q] is not None]
    for i,r in enumerate(RZ):
        if r[2][q] is None:
            lo=max([g for g in good if g[0]<i],default=None,key=lambda g:g[0]); hi=min([g for g in good if g[0]>i],default=None,key=lambda g:g[0])
            if lo and hi: r[2][q]=lo[1]+(hi[1]-lo[1])*(i-lo[0])/(hi[0]-lo[0])
            else: r[2][q]=(lo or hi)[1]
            nmiss+=1
print(TAG,'interpolated samples',nmiss)
b=bmesh.new(); uv=b.loops.layers.uv.new('UVMap'); rows=[]; L=0.0; prevp=None
for d,s0,zz in RZ:
    row=[(b.verts.new(W(s0+a,d,z+0.008)),a) for a,z in zip(ACROSS,zz)]
    p=W(s0,d,0)
    if prevp is not None: L+=(p-prevp).length
    prevp=p; rows.append((row,L))
nq=0
for r0,r1 in zip(rows,rows[1:]):
    if not r0 or not r1: continue
    for q in range(len(ACROSS)-1):
        f=b.faces.new((r0[0][q][0],r0[0][q+1][0],r1[0][q+1][0],r1[0][q][0]))
        f.normal_update()
        if f.normal.z<0: f.normal_flip()
        for lp in f.loops:
            v=lp.vert
            for rr in (r0,r1):
                for vv,a in rr[0]:
                    if vv is v: lp[uv].uv=(rr[1],a+0.3)
        nq+=1
for r0,r1 in zip(rows,rows[1:]):
    a0=r0[0][-1][0]; a1=r1[0][-1][0]
    c0=b.verts.new(a0.co-Vector((0,0,0.15))); c1=b.verts.new(a1.co-Vector((0,0,0.15)))
    b.faces.new((a0,a1,c1,c0))
me=bpy.data.meshes.new('WS311_Kasser_E_stair_foot_brick_band_straight_PH02_UNVERIFIED')
b.to_mesh(me); b.free(); me.materials.append(M_BR)
o=OB.new(me.name,me); col.objects.link(o)
o['source']='Joe photo 02 2026-12-03 (straight brick band at the east stair foot); foot line fitted to the Kasser mesh (grid310b); ws311 f311a'
print(TAG,'band quads',nq,'rows',len([r for r in rows if r]),'mat',M_BR.name,'len %.1f m'%L)
nt=M_BR.node_tree
if nt: print(TAG,'mat nodes',[(x.type,getattr(getattr(x,'image',None),'name',None)) for x in nt.nodes])
