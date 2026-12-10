# ws349 f349c: W of the new island N curb (x -235.4..-237.8) the WS128 drive S edge still stood 10-11 cm over the fan-fill lawn
# (probe349b), a dark slit from the SE. Lawn edge strip WS349_Chapin_S_island_NW_lawn_edge_to_drive: from 3 cm under the drive
# edge at drive z -1 cm, smoothstep to evaluated ground -3 cm at 1.0 m, 15 cm skirts. UNVERIFIED (LiDAR shows no step at x -237).
exec(open('/workspace/nj-scenes/montclair-state/scripts/ws349/common349.py').read())
D=_bvh(_ob('WS128_Chapin_S_drive_mouth'),False)
def yedge(x):
    ys=[y for y in np.arange(-244.5,-249,-0.01) if _top(D,x,y) is not None]; return min(ys)
XS=np.arange(-235.3,-237.81,-0.25); OFF=[-0.03,0.1,0.3,0.55,0.8,1.0]; v=[]; f=[]
for x in XS:
    ye=yedge(x); zd=_top(D,x,ye+0.02)
    for d in OFF:
        y=ye-d; g=gz(x,y); s=_ss(0,1.0,max(d,0)); w=_ss(-237.8,-237.2,x)  # fade the lift out over the last 0.6 m at the W end
        z=(zd-0.01)*(1-s)+(g-0.03)*s
        z=w*z+(1-w)*(g-0.02) if d>0 else w*z+(1-w)*(min(g,zd)-0.02)
        v.append((x,y,max(z,g-0.03)))
no=len(OFF)
for k in range(len(XS)-1):
    for a in range(no-1): f.append((k*no+a,(k+1)*no+a,(k+1)*no+a+1,k*no+a+1))
o=_newobj('WS349_Chapin_S_island_NW_lawn_edge_to_drive_UNVERIFIED',v,f,'COLE_lawn_post2020_bs',_ob('WS129f_island_E_curb_lawn_apron'))
if sum(p.normal.z for p in o.data.polygons)<0: o.data.flip_normals()
ns=_skirt(o,0.15)
for p in o.data.polygons: p.use_smooth=True
print('F349C lawn edge strip verts',len(v),'skirt',ns,'max over ground',round(max(z-gz(x,y) for x,y,z in v),3),flush=True)
