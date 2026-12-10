# ws350 f350b (UNIFY #38 "soft lawn ridge S of the SW corner"): probe350f shows a 6-7 cm hump with a 6-7 cm dip east of it in the
# WS110 lawn along x -228.2..-227.0, y -254.4..-256 (W end of the lot S curb apron). Raise-only fix: lawn overlay
# WS350_Chapin_S_lot_SW_lawn_ridge_smoothing_overlay = morphological closing (fills the dip to the hump/apron level) then a
# 3-pass blur, kept >= the existing top; drawn where it is > 5 mm above the lawn plus a 0.45 m fade ring (rise blended to 0), outer edge 6 mm under.
# Never lowers anything. UNVERIFIED (no photo S of y -250; the dip may be a real swale in the 2023 LiDAR, but at 1 m it reads as a crease).
exec(open('/workspace/nj-scenes/montclair-state/scripts/ws349/common349.py').read())
LN=('WS110_ground_patch_S_of_y-238','WS129f_island_E_curb_lawn_apron','WS129f_lot_S_curb_lawn_apron','WS349_Chapin_S_lot_SW_corner_lawn_fill','WS60_terrain_edge_apron','Terrain_LiDAR_DTM_1m')
PV=('WS129_Chapin_S_lot_asphalt','WS129_Chapin_S_lot_island_E_curb','WS129_Chapin_S_lot_S_curb')
TL=[_bvh(o,True) for o in bpy.data.objects if o.type=='MESH' and o.name.startswith(LN)]
TP=[_bvh(o,False) for o in bpy.data.objects if o.type=='MESH' and o.name.startswith(PV)]
_dg.update()
xs=np.arange(-229.8,-225.99,0.15); ys=np.arange(-257.8,-253.69,0.15); nx,ny=len(xs),len(ys)
S=np.full((ny,nx),np.nan); lawn=np.zeros((ny,nx),bool)
for j,y in enumerate(ys):
    for i,x in enumerate(xs):
        zl=[z for z in (_top(t,x,y) for t in TL) if z is not None]; zp=[z for z in (_top(t,x,y) for t in TP) if z is not None]
        if zl: S[j,i]=max(zl)
        lawn[j,i]=bool(zl) and (not zp or max(zl)>max(zp)+0.002)
Sf=np.where(np.isnan(S),np.nanmin(S),S)
def mf(a,r,f):
    P=np.pad(a,r,mode='edge'); out=a.copy()
    for dy in range(-r,r+1):
        for dx in range(-r,r+1): out=f(out,P[r+dy:r+dy+a.shape[0],r+dx:r+dx+a.shape[1]])
    return out
C=mf(mf(Sf,3,np.maximum),3,np.minimum)       # closing r=0.45 m: fills dips narrower than ~0.9 m
for _ in range(3):
    P=np.pad(C,1,mode='edge'); C=(P[1:-1,:-2]+P[1:-1,2:]+P[:-2,1:-1]+P[2:,1:-1]+4*P[1:-1,1:-1])/8
Z=np.maximum(C,Sf); rise=Z-Sf
rise[:3,:]=0; rise[-3:,:]=0; rise[:,:3]=0; rise[:,-3:]=0   # closing pads with edge values: drop the grid-border artefact
rise[~lawn]=0
use=rise>0.005
for _ in range(3): use=mf(use.astype(float),1,np.maximum)>0   # 3-cell (0.45 m) fade ring
use&=lawn
# fade weight: 1 where rise > 5 mm, falling to 0 over the 3-cell ring (Chebyshev distance)
core=rise>0.005; dist=np.where(core,0,99).astype(float)
for k in range(1,4):
    grown=mf(core.astype(float),k,np.maximum)>0; dist=np.where((dist==99)&grown,k,dist)
w=np.clip(1-dist/4.0,0,1)
Rb=rise.copy()
for _ in range(2):
    P=np.pad(Rb,1,mode='edge'); Rb=np.maximum(rise,(P[1:-1,:-2]+P[1:-1,2:]+P[:-2,1:-1]+P[2:,1:-1]+4*P[1:-1,1:-1])/8)
verts=[]; vid={}
for j in range(ny):
    for i in range(nx):
        if not use[j,i]: continue
        edge=any(not(0<=j+dj<ny and 0<=i+di<nx and use[j+dj,i+di]) for dj in (-1,0,1) for di in (-1,0,1))
        lift=Rb[j,i]*w[j,i]
        z=Sf[j,i]-0.006 if (edge or lift<0.008) else Sf[j,i]+lift+0.002   # < 8 mm: tuck under (2 mm offsets z-fought with WS110 in the SW eye render)
        vid[(j,i)]=len(verts); verts.append((xs[i],ys[j],z))
faces=[]
for j in range(ny-1):
    for i in range(nx-1):
        q=[(j,i),(j,i+1),(j+1,i+1),(j+1,i)]
        if all(k in vid for k in q): faces.append(tuple(vid[k] for k in q))
like=_ob('WS110_ground_patch_S_of_y-238')
o=_newobj('WS350_Chapin_S_lot_SW_lawn_ridge_smoothing_overlay_UNVERIFIED',verts,faces,'COLE_lawn_post2020_bs',like)
if sum(p.normal.z for p in o.data.polygons)<0: o.data.flip_normals()
for p in o.data.polygons: p.use_smooth=True
print('F350B overlay verts %d faces %d maxrise %.3f cells_raised %d'%(len(verts),len(faces),float(rise[lawn].max()),int((lawn&(rise>0.005)).sum())),flush=True)
for j in range(0,ny,3): print('F350B rise y %.2f '%ys[j]+' '.join('%2d'%round(rise[j,i]*100) if lawn[j,i] else ' .' for i in range(0,nx,2)),flush=True)
