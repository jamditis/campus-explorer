# ws310 f310a (merge208 CHAIN): Joe photo 02 + NJ 2020 ortho show PAVING (concrete, brick band at the stair foot) in front of the
# Kasser east stair north of the Cole plaza deck, where the model had lawn. New draped slab over the lawn/footpath cells
# (grid310b.json from probe310c.py, terrain+footpaths EVALUATED): Laplace grade fixed to the Cole deck edge (deck z - 0.02,
# tucked under), to the stair foot (lowest tread - 0.15, never below ground+0.03) and to ground+0.03 at the outer edges;
# then z = max(z, ground+0.03, footpath+0.02) everywhere (house rule 6: raise paving, never lower ground). Brick band 0.8 m
# along the stair foot. Skirt down 0.25 m at the outer edge.
import bpy, bmesh, json, math
from mathutils import Vector
TAG='F310A'; OB=bpy.data.objects; MA=bpy.data.materials
P0=Vector((-187.0,-57.87,0)); U=Vector((0.9662,-0.2577,0)); NN=Vector((-0.2577,-0.9662,0))
def W(s,d,z): return P0+U*s+NN*d+Vector((0,0,z))
J=json.load(open('/workspace/nj-scenes/montclair-state/scripts/ws310/grid310b.json'))
G={}
EDGE={}
for s,d,ter,fp,kas,deck,edge,bld,road in J['rows']:
    G[(round(s*2),round(d*2))]=(ter,fp,kas,deck,bld,road); EDGE[(round(s*2),round(d*2))]=edge
def code(k):
    ter,fp,kas,deck,bld,road=G[k]; t=ter if ter is not None else -1
    if bld and bld>t+1: return 'B'
    if kas and kas>t+0.03: return 'K'
    if deck and deck>t-0.02: return 'D'
    if road and road>t-0.02: return 'R'
    return 'L'
D_MIN,D_MAX=-48,-8   # half-metres: d -24 .. -4
def smax(i): return 54 if i>=-36 else 48   # s<=27 for d>=-18, s<=24 north of that
dom={}; fix={}; CAP={}; LB0={}
for j in range(D_MIN,D_MAX+1):
    # stair foot: last K walking east from s=-2
    sf=None
    for i in range(-4,61):
        if (i,j) in G and code((i,j))=='K' and G[(i,j)][2]<(G[(i,j)][0] or 0)+0.45: sf=i
        elif (i,j) in G and code((i,j))=='K': continue
        elif sf is not None: break
    if sf is None: continue
    tread=min(G[(ii,j)][2] for ii in (sf-1,sf) if (ii,j) in G and G[(ii,j)][2] is not None)
    for i in range(sf-1,smax(j)+1):
        if (i,j) not in G: continue
        c=code((i,j)); ter,fp,kas,deck,bld,road=G[(i,j)]
        lb=max(ter+0.03,(fp+0.02) if fp else -1)
        if i<=sf:
            if c!='K': continue
            dom[(i,j)]=lb; fix[(i,j)]=max(tread-0.15,lb) if i==sf else max(tread-0.17,lb)
            continue
        if c=='D':
            # include deck cells only next to the lawn (tuck)
            if any((i+a,j+b) in G and code((i+a,j+b))=='L' for a in (-2,-1,0,1,2) for b in (-2,-1,0,1,2)):
                dom[(i,j)]=lb; fix[(i,j)]=deck-0.02
            continue
        if c!='L': continue
        dom[(i,j)]=lb; LB0[(i,j)]=lb
        if i-sf<=4: CAP[(i,j)]=max(tread-0.14,lb)
        if i==smax(j) or j==D_MIN: fix[(i,j)]=lb
# blend up to the Cole deck: every lawn cell at least deck_z - 5 % * distance from the nearest deck tuck cell (raise only)
from collections import deque
DZ={k:v+0.02 for k,v in fix.items() if code(k)=='D'}
best={k:(0.0,DZ[k]) for k in DZ}; dq=deque(DZ)
while dq:
    k=dq.popleft(); dist,zd=best[k]
    for a,b2 in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
        n=(k[0]+a,k[1]+b2)
        if n not in dom or code(n)!='L': continue
        nd=dist+0.5*math.hypot(a,b2)
        if n not in best or nd<best[n][0]: best[n]=(nd,zd); dq.append(n)
nb=0
for k,(dist,zd) in best.items():
    if k in DZ: continue
    zm=zd-0.02-0.05*dist
    if k in CAP: zm=min(zm,CAP[k])
    if zm>dom[k]: dom[k]=zm; nb+=1
    if k in fix: fix[k]=max(fix[k],dom[k])
print(TAG,'cells raised to blend with the deck',nb)
z={k:fix.get(k,dom[k]) for k in dom}
for it in range(1500):
    nz={}
    for k in dom:
        if k in fix: nz[k]=fix[k]; continue
        nb=[z[(k[0]+a,k[1]+b)] for a,b in ((1,0),(-1,0),(0,1),(0,-1)) if (k[0]+a,k[1]+b) in z]
        nz[k]=max(sum(nb)/len(nb),dom[k])
    z=nz
for k in dom:
    if k not in fix or code(k)=='L': z[k]=max(z[k],dom[k])
    if k in CAP: z[k]=max(min(z[k],CAP[k]),LB0[k])
col=bpy.data.collections.get('WS310_Kasser_E_plaza_JOE20261203') or bpy.data.collections.new('WS310_Kasser_E_plaza_JOE20261203')
if col.name not in [c.name for c in bpy.context.scene.collection.children_recursive]:
    par=[c for c in bpy.data.collections if 'WS309_Kasser_ADA_ramp_EW_JOE20261203' in [x.name for x in c.children]]
    (par[0].children if par else bpy.context.scene.collection.children).link(col)
SRC='Joe photo 02 2026-12-03 (paving + brick band in front of the east stair) + NJOGIS 2020 ortho; ws310 f310a'
def mk(name,b,mats):
    assert len(name)<=63,name
    me=bpy.data.meshes.new(name); b.to_mesh(me); b.free()
    for m in mats: me.materials.append(m)
    o=OB.new(name,me); col.objects.link(o); o['source']=SRC; return o
b=bmesh.new(); V={}
for k in dom: V[k]=b.verts.new(W(k[0]/2,k[1]/2,z[k]))
for (i,j) in dom:
    q=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
    if all(x in V for x in q):
        f=b.faces.new([V[x] for x in q[::-1]])
b.normal_update()
for f in b.faces:
    if f.normal.z<0: f.normal_flip()
# cut the COLE deck's north edge curb where the new paving meets it (photo 02: flush paving, no curb in front of the stair)
EC=OB['COLE_plaza_edge_bs']; em=EC.data; mw=EC.matrix_world
cut_cells=set()
for (i,j) in dom:
    for a in (-1,0,1):
        for bb in (-1,0,1): cut_cells.add((i+a,j+bb))
eb=bmesh.new(); eb.from_mesh(em); kill=[]
for f in eb.faces:
    c=mw@f.calc_center_median(); rel=c-P0; s=rel.dot(U); dd=rel.dot(NN)
    if (round(s*2),round(dd*2)) in cut_cells and round(dd*2)<=D_MAX+4: kill.append(f)
nk=len(kill); bmesh.ops.delete(eb,geom=kill,context='FACES'); eb.to_mesh(em); eb.free(); em.update()
print(TAG,'edge curb faces cut',nk)
# skirt on boundary edges
bnd=[e for e in b.edges if e.is_boundary]
for e in bnd:
    a,c=e.verts; a2=b.verts.new(a.co-Vector((0,0,0.25))); c2=b.verts.new(c.co-Vector((0,0,0.25)))
    b.faces.new((a,c,c2,a2))
bmesh.ops.remove_doubles(b,verts=b.verts,dist=0.001)
M_PAVE=MA['WS3_Concrete_panels_sawcut']
mk('WS310_Kasser_E_plaza_paving_over_lawn_PH02_ORTHO_UNVERIFIED',b,[M_PAVE])
# brick band along the stair foot (0.8 m wide), 6 mm proud
M_BR=MA.get('North_Feliciano_paver_brick_red') or MA['Brick_edging']
from mathutils.bvhtree import BVHTree
SL=OB['WS310_Kasser_E_plaza_paving_over_lawn_PH02_ORTHO_UNVERIFIED']; bvs=BVHTree.FromObject(SL,bpy.context.evaluated_depsgraph_get())
def zs_(s,d):
    p=W(s,d,0); h=bvs.ray_cast(p+Vector((0,0,140)),Vector((0,0,-1)))
    return (h[0].z if h[0] else None)
feet={}
for (i,j) in dom:
    if code((i,j))=='K' and (i,j) in fix: feet[j]=max(feet.get(j,-99),i)
b=bmesh.new(); prev=None; nbq=0
for j in sorted(feet):
    s0=feet[j]/2+0.45; d=j/2
    pts=[]
    for k in range(5):
        s=s0+0.2*k; zz=zs_(s,d)
        if zz is None: pts=None; break
        pts.append(b.verts.new(W(s,d,zz+0.008)))
    if pts and prev and prev[0]==j-1:
        for k in range(4):
            f=b.faces.new((prev[1][k],prev[1][k+1],pts[k+1],pts[k])); nbq+=1
            if f.normal.z<0: f.normal_flip()
    prev=(j,pts) if pts else None
print(TAG,'brick band quads',nbq)
mk('WS310_Kasser_E_stair_foot_brick_band_PH02_UNVERIFIED',b,[M_BR])
zs=[z[k] for k in dom]; lbs=[z[k]-dom[k] for k in dom if code(k)=='L']
print(TAG,'cells',len(dom),'fixed',len(fix),'z',round(min(zs),3),round(max(zs),3),'raise over ground mean/max',round(sum(lbs)/len(lbs),3),round(max(lbs),3),'brick',M_BR.name)
