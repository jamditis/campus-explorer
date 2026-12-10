# ws349 f349b (UNIFY #38 island N edge): the Chapin S lot island had no curb along the WS128 drive; its fan-fill lawn sat 5-14 cm
# BELOW the drive edge (probe349b) so the slab edge showed as a dark lip. 2023 LiDAR ground (las129) shows a 12-19 cm step up
# from the drive to the island at x -235..-229.5 (none at x -237, where the brick walk is): a curb. New
# WS349_Chapin_S_island_N_curb_LiDARstep_UNVERIFIED: 0.15 m wide box section (like the island E curb), face on the WS128 S edge,
# top = drive + 14 cm, bottom = top - 0.34, from the E curb's N end cap (-228.575,-246.275) round a short nose onto the drive
# edge, west to x -235.6, last 0.9 m tapered to 1 cm. Lawn apron WS349_Chapin_S_island_N_curb_lawn_apron: from the curb back
# (top -1.2 cm) smoothstep to evaluated ground -3 cm at 1.4 m, 15 cm skirts. Curb type, nose and W end UNVERIFIED.
exec(open('/workspace/nj-scenes/montclair-state/scripts/ws349/common349.py').read())
import math
D=_bvh(_ob('WS128_Chapin_S_drive_mouth'),False); L=_bvh(_ob('WS129_Chapin_S_lot_asphalt'),False)
def pz(x,y):
    z=[z for z in (_top(D,x,y),_top(L,x,y)) if z is not None]; return max(z) if z else None
def yedge(x):
    ys=[y for y in np.arange(-244.5,-249,-0.01) if _top(D,x,y) is not None]; return min(ys)
# centreline: Bezier nose then edge line (face 0.0 on the edge -> centre 0.075 S)
Q0=np.array([-228.575,-246.275]); xa=-229.9
P2=np.array([xa,yedge(xa)-0.075]); P1=np.array([-229.2,-246.33])
C=[tuple(Q0)]
for t in np.linspace(0,1,8)[1:]:
    p=(1-t)**2*Q0+2*(1-t)*t*P1+t*t*P2; C.append(tuple(p))
for x in np.arange(xa-0.3,-235.61,-0.3): C.append((x,yedge(x)-0.075))
C=np.array(C)
# smooth the edge-line part a little (LiDAR edge jitter)
Cs=C.copy()
for k in range(len(C)):
    if k>=8 and 0<k<len(C)-1: Cs[k,1]=(C[k-1,1]+2*C[k,1]+C[k+1,1])/4
C=Cs
seg=np.diff(C,axis=0); L_=np.r_[0,np.cumsum(np.hypot(seg[:,0],seg[:,1]))]; tot=L_[-1]
def nrm(k):
    a=C[max(k-1,0)]; b=C[min(k+1,len(C)-1)]; t=(b-a)/np.linalg.norm(b-a); return np.array([t[1],-t[0]])  # left normal of westward travel = north
# orientation: travel goes west, so north side = left normal
verts=[]; faces=[]; tops=[]; backs=[]
for k,(x,y) in enumerate(C):
    n=nrm(k)
    if n[1]<0: n=-n   # n points north (towards the drive)
    f=np.array([x,y])+0.075*n; b=np.array([x,y])-0.075*n
    zd=pz(*(f+0.04*n))
    if zd is None: zd=pz(*f)
    rem=tot-L_[k]; rev=0.14 if rem>0.9 else 0.01+0.13*_ss(0,0.9,rem)
    zt=zd+rev; zb=zt-0.34
    verts+= [(f[0],f[1],zb),(f[0],f[1],zt),(b[0],b[1],zt),(b[0],b[1],zb)]
    tops.append(zt); backs.append((b,n))
nk=len(C)
for k in range(nk-1):
    i=4*k; j=4*(k+1)
    for a in range(4):
        b_=(a+1)%4; faces.append((i+a,j+a,j+b_,i+b_))
faces.append((3,2,1,0)); i=4*(nk-1); faces.append((i,i+1,i+2,i+3))
like=_ob('WS129_Chapin_S_lot_island_E_curb')
cu=_newobj('WS349_Chapin_S_island_N_curb_LiDARstep_UNVERIFIED',verts,faces,'WS27_curb_concrete_UNVERIFIED',like)
bm=bmesh.new(); bm.from_mesh(cu.data); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(cu.data); bm.free(); cu.data.update()
# lawn apron behind the curb
OFF=[0.0,0.12,0.3,0.55,0.85,1.1,1.4]; av=[]; af=[]
for k,((b,n),zt) in enumerate(zip(backs,tops)):
    for d in OFF:
        p=b-(d+0.005)*n; g=gz(p[0],p[1]); s=_ss(0,1.4,d)
        z=(zt-0.012)*(1-s)+(g-0.03)*s
        av.append((p[0],p[1],max(z,g-0.03) if d>0 else z))
no=len(OFF)
for k in range(nk-1):
    for a in range(no-1): af.append((k*no+a,(k+1)*no+a,(k+1)*no+a+1,k*no+a+1))
ap=_newobj('WS349_Chapin_S_island_N_curb_lawn_apron_UNVERIFIED',av,af,'COLE_lawn_post2020_bs',_ob('WS129f_island_E_curb_lawn_apron'))
if sum(p.normal.z for p in ap.data.polygons)<0: ap.data.flip_normals()
ns=_skirt(ap,0.15)
over=[v[2]-gz(v[0],v[1]) for v in av]
print('F349B curb rings',nk,'len',round(tot,2),'verts',len(verts),'top z',round(min(tops),3),round(max(tops),3),'apron verts',len(av),'skirt',ns,'apron max over ground',round(max(over),3),flush=True)
for k in range(0,nk,3): print('F349B ring',k,np.round(C[k],2).tolist(),'top',round(tops[k],3),'gnd behind 0.3',round(gz(*(backs[k][0]-0.3*backs[k][1])),3),flush=True)
