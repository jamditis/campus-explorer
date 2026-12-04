# ws311 f311a (merge208 CHAIN): self-review fix of ws310's stair-foot brick band (WIPs 20261203-1719..1724).
# ws310 built the band row by row from the 0.5 m stair-foot cells, so it stepped in plan every 0.5 m, had no UVs (rendered
# flat grey) and left a lawn cell showing at the stair foot. Joe's photo 02 shows one straight brick band along the stair
# foot. Rebuild it as two straight runs fitted to the Kasser mesh stair foot (least squares on the grid310b foot cells:
# a diagonal run d -24..-11 and the straight run s 12 from d -11 to -4), 0.8 m wide, tucked 0.15 m under the bottom tread,
# with UVs in metres. Heights: paving slab + 8 mm by BVH, never below LiDAR ground + 0.03 (house rule 6: raise only).
import bpy, bmesh, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
TAG='F311A'; OB=bpy.data.objects; MA=bpy.data.materials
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
bvs=BVHTree.FromObject(SL,bpy.context.evaluated_depsgraph_get())
def zat(s,d):
    h=bvs.ray_cast(W(s,d,140),Vector((0,0,-1)))
    z=h[0].z if h[0] else None
    g=ground(s,d)
    if z is None and g is None: return None
    return max(x for x in (z,(g+0.03) if g is not None else None) if x is not None)
OLD=OB.get('WS310_Kasser_E_stair_foot_brick_band_PH02_UNVERIFIED')
M_BR=OLD.data.materials[0] if OLD else MA['North_Feliciano_paver_brick_red']
col=OLD.users_collection[0] if OLD else bpy.data.collections['WS310_Kasser_E_plaza_JOE20261203']
if OLD:
    me0=OLD.data; bpy.data.objects.remove(OLD); bpy.data.meshes.remove(me0)
ACROSS=[-0.15,0.0,0.2,0.4,0.65]   # metres outward from the fitted foot (first strip tucked under the bottom tread)
ds=[-24.0+0.25*i for i in range(int((-4.0+24.0)/0.25)+1)]
if all(abs(d-dj)>0.05 for d in ds): ds=sorted(ds+[dj])
b=bmesh.new(); uv=b.loops.layers.uv.new('UVMap'); rows=[]; L=0.0; prevp=None; nz=0
for d in ds:
    s0=foot(d); row=[]
    for a in ACROSS:
        z=zat(s0+a,d)
        if z is None: z=zat(s0+0.8,d)
        if z is None: row=None; break
        row.append((b.verts.new(W(s0+a,d,z+0.008)),a))
    if row is None: rows.append(None); prevp=None; continue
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
                    if vv is v: lp[uv].uv=(rr[1],a+0.15)
        nq+=1
me=bpy.data.meshes.new('WS311_Kasser_E_stair_foot_brick_band_straight_PH02_UNVERIFIED')
b.to_mesh(me); b.free(); me.materials.append(M_BR)
o=OB.new(me.name,me); col.objects.link(o)
o['source']='Joe photo 02 2026-12-03 (straight brick band at the east stair foot); foot line fitted to the Kasser mesh (grid310b); ws311 f311a'
print(TAG,'band quads',nq,'rows',len([r for r in rows if r]),'mat',M_BR.name,'len %.1f m'%L)
nt=M_BR.node_tree
if nt: print(TAG,'mat nodes',[(x.type,getattr(getattr(x,'image',None),'name',None)) for x in nt.nodes])
