# ws349 f349a (UNIFY #38 SW corner): the quadrant outside the island E curb / lot S curb L corner (-228.66,-253.16) had no apron,
# so the S curb W end stood 13-16 cm out of the lawn (end face + back corner) and the WS129f aprons' ends showed raised edges with
# a dark gap below (probe349a: lot apron W end +4..+14 cm, island apron S end). New lawn fan WS349_Chapin_S_lot_SW_corner_lawn_fill:
# angles 168..292 deg round the corner, r 0..1.6 m, z = curb top -1 cm at the corner, smoothstep to evaluated ground -3 cm at
# 1.6 m, kept 5 mm over the apron ends it overlaps (hides their raised ends); side edges at 160/300 deg sunk 2 cm under
# the neighbouring apron/ground (no visible skirt); overlaps both apron ends a little (higher surface wins, same lawn material); 15 cm skirts on the free edges. UNVERIFIED
# (no photo or ortho S of y -250; LiDAR ground there is 120.2-120.35, within 5 cm of the fill).
exec(open('/workspace/nj-scenes/montclair-state/scripts/ws349/common349.py').read())
import math
cx,cy=-228.66,-253.16
cS=_ob('WS129_Chapin_S_lot_S_curb'); mw=cS.matrix_world
ztop=max((mw@v.co).z for v in cS.data.vertices if (mw@v.co).x<-228.6)-0.01
AP=[_bvh(_ob(n),False) for n in ('WS129f_lot_S_curb_lawn_apron','WS129f_island_E_curb_lawn_apron')]
def E(x,y):
    z=[z for z in [gz(x,y)]+[_top(t,x,y) for t in AP] if z is not None]; return max(z)
R=1.6; NR=9; A=np.radians(np.linspace(160,300,15)); na_=len(A)
verts=[(cx,cy,ztop)]; faces=[]; nsunk=0; nlift=0
Rr=[R*(i/NR)**1.2 for i in range(1,NR+1)]
XY=np.array([[(cx+r*math.cos(a),cy+r*math.sin(a)) for a in A] for r in Rr])
Gg=np.array([[gz(x,y) for x,y in row] for row in XY]); Ee=np.array([[E(x,y) for x,y in row] for row in XY])
Es=Ee.copy()   # lift field smoothed (radial + angular [1,2,1], 3 passes) so lifting over the apron ends makes a soft swell, not a fold
for _ in range(3):
    P=np.pad(Es,1,mode='edge'); Es=np.maximum(Ee,(P[1:-1,:-2]+2*P[1:-1,1:-1]+P[1:-1,2:]+P[:-2,1:-1]+P[2:,1:-1]+2*P[1:-1,1:-1])/8)
for i in range(1,NR+1):
    r=Rr[i-1]; s=_ss(0,R,r)
    for j in range(na_):
        x,y=XY[i-1,j]; g=Gg[i-1,j]; e=Ee[i-1,j]
        z=g*s+ztop*(1-s)-0.03*s
        if i<NR:
            zl=max(z,Es[i-1,j]+0.005); nlift+=zl>z; z=zl
        else: z=e-0.03
        k=min(j,na_-1-j)
        if k<2: w=(0.0,0.5)[k]; z=w*z+(1-w)*(e-0.02); nsunk+=1
        verts.append((x,y,z))
na=len(A)
idx=lambda i,j: 1+(i-1)*na+j
for j in range(na-1): faces.append((0,idx(1,j),idx(1,j+1)))
for i in range(1,NR):
    for j in range(na-1): faces.append((idx(i,j),idx(i+1,j),idx(i+1,j+1),idx(i,j+1)))
# winding: make normals point up
like=_ob('WS129f_lot_S_curb_lawn_apron')
o=_newobj('WS349_Chapin_S_lot_SW_corner_lawn_fill_UNVERIFIED',verts,faces,'COLE_lawn_post2020_bs',like)
if sum(p.normal.z for p in o.data.polygons)<0: o.data.flip_normals()
ns=_skirt(o,0.15)
for p in o.data.polygons: p.use_smooth=True
dz=[v[2]-gz(v[0],v[1]) for v in verts]
print('F349A lifted over apron',nlift,'side verts sunk',nsunk,flush=True)
print('F349A corner fill verts',len(verts),'faces',len(faces),'skirt',ns,'ztop',round(ztop,3),'max over ground',round(max(dz),3),'outer ring over ground max',round(max(dz[-na:]),3),flush=True)
