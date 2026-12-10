# ws350 f350a (UNIFY #38 "dark line beyond the island seen from the SE"): the WS113 fan fill's S edge (y ~ -249.1, x -240..-229)
# ends in the air 10-26 cm above WS110 lawn, which dips under it (WS110 drops from ~120.3 to ~119.75 under the fill). Eye rays from
# the SE slip under that open lip and see the shadowed WS110 under the drive = the dark line (probe350c/e). New lawn strip
# WS350_Chapin_S_island_fan_fill_S_lip_lawn_ramp: starts 12 cm under/inside the fill edge (fill z -1 cm), runs 1.0 m south and
# smoothsteps from the fill-edge height down to WS110 -1 cm (tucked under), never below WS110 +3 mm in between; only where lip > 1 cm.
# Same lawn material as WS110. UNVERIFIED (no photo of this spot; 2023 LiDAR ground here is a smooth slope, so a continuous lawn is the likely truth).
exec(open('/workspace/nj-scenes/montclair-state/scripts/ws349/common349.py').read())
D=_bvh(_ob('WS113_terrain_fan_fill'),True)
B=[_bvh(o,True) for o in bpy.data.objects if o.type=='MESH' and o.name.startswith(('WS110_ground_patch_S_of_y-238','Terrain_LiDAR_DTM_1m','WS60_terrain_edge_apron'))]
_dg.update()
def gb(x,y):
    z=[z for z in (_top(t,x,y) for t in B) if z is not None]; return max(z) if z else None
XS=np.arange(float(__import__('os').environ.get('X0','-239.0')),-229.99,0.2)
OFF=[-0.12,0.0,0.06,0.15,0.3,0.5,0.75,1.0]
rows=[]
for x in XS:
    ye=None
    for y in np.arange(-248.3,-250.6,-0.01):
        if _top(D,x,y) is None:
            ye=y+0.01; break
    if ye is None: rows.append(None); continue
    ze=_top(D,x,ye); zb=gb(x,ye-0.05)
    lip=ze-zb if zb is not None else None
    rows.append((x,ye,ze,lip))
    print('F350A edge x %.1f ye %.2f zfill %.3f lip %s'%(x,ye,ze,None if lip is None else round(lip,3)),flush=True)
if __import__('os').environ.get('DRY')=='1': raise SystemExit(0)
# contiguous run where lip > 0.01 (plus one sample margin each side)
ok=[r is not None and r[3] is not None and r[3]>0.01 for r in rows]
idx=[i for i,v in enumerate(ok) if v]
i0=max(0,idx[0]-1); i1=min(len(rows)-1,idx[-1]+1)
use=[r for r in rows[i0:i1+1] if r is not None]
verts=[]; faces=[]; n=len(OFF)
for (x,ye,ze,lip) in use:
    for k,d in enumerate(OFF):
        y=ye-d
        if d<0: z=ze-0.01
        else:
            g=gb(x,y); s=_ss(0,1.0,d)
            z=(ze-0.005)*(1-s)+(g-0.01)*s
            if d<1.0: z=max(z,g+0.003) if s<0.9 else z
        verts.append((x,y,z))
for i in range(len(use)-1):
    for k in range(n-1):
        a=i*n+k; faces.append((a,a+1,a+n+1,a+n))
like=_ob('WS110_ground_patch_S_of_y-238')
o=_newobj('WS350_Chapin_S_island_fan_fill_S_lip_lawn_ramp_UNVERIFIED',verts,faces,'COLE_lawn_post2020_bs',like)
if sum(p.normal.z for p in o.data.polygons)<0: o.data.flip_normals()
ns=_skirt(o,0.12)
for p in o.data.polygons: p.use_smooth=True
print('F350A strip x %.1f..%.1f samples %d verts %d faces %d skirt %d maxlip %.3f'%(use[0][0],use[-1][0],len(use),len(verts),len(faces),ns,max(r[3] for r in use if r[3] is not None)),flush=True)
