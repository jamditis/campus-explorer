# ws408 f408a (CHAIN for run408.sh): Dickson Hall wing step. The tall wing's east edge (where it drops from 152.5 to the low block
# roof at 145.3, x ~ -164..-158.6) followed the LiDAR raster: 0.33 m saw-tooth plus bumps up to ~1 m (y 113-118, 147-151), which read
# as a wavy wall from the SE and NW. Straighten it to one wall line parallel to the wing's west wall (slope k = 0.07 in plan).
# Roof drape: x-only moves (y kept, so the N/S end walls stay straight). Step faces (low roof outside) -> on the line; wing-top verts
# east of the line -> line; low-roof verts west of the line -> line; outer end-wall verts -> min(s, line). Monotone, no folds.
# Line = the parapet raise's outer face (already straight); the parapet, coping, windows etc. are not moved (see insp408a.out).
import bpy, bmesh, statistics
from mathutils import Vector
from mathutils.bvhtree import BVHTree
K=0.0700
R=bpy.data.objects['Dickson Hall roof (LiDAR)']; me=R.data
assert R.matrix_world.is_identity and me.users==1
S=lambda x,y: x-K*y
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
bvh=BVHTree.FromBMesh(bm)
def lowroof(x,y):
    h=bvh.ray_cast(Vector((x,y,170)),Vector((0,0,-1)))
    return h[0] is not None and h[0].z<146.5
vert=[f for f in bm.faces if abs(f.normal.z)<0.3 and min(v.co.z for v in f.verts)<146 and max(v.co.z for v in f.verts)>152]
# east edge candidates: vertical faces east half of the wing (s > -175)
east=[f for f in vert if S(f.calc_center_median().x,f.calc_center_median().y)>-174]
step=[];outer=[]
for f in east:
    c=f.calc_center_median(); n=f.normal
    p=c+Vector((n.x,n.y,0)).normalized()*0.4
    (step if lowroof(p.x,p.y) else outer).append(f)
ef=[f for f in step if f.normal.x>0.9 and 80<f.calc_center_median().y<157]
w=[];
for f in ef:
    c=f.calc_center_median(); w+= [S(c.x,c.y)]*max(1,int(f.calc_area()*10))
S0m=statistics.median(w); S0=-169.37  # parapet raise outer face (insp408a: PY raise/PX infill/PZ stain sit on s=-169.37, already straight)
print('F408 step faces',len(step),'outer',len(outer),'east-facing',len(ef),'S0 %.3f (raster median %.3f) range %.2f..%.2f'%(S0,S0m,min(w),max(w)),flush=True)
# local edge function from east-facing step faces (all y)
EF=[]
for f in step:
    if f.normal.x>0.9:
        ys=[v.co.y for v in f.verts]; c=f.calc_center_median(); EF.append((min(ys),max(ys),S(c.x,c.y)))
def sedge(x,y):
    s=S(x,y); cand=[e[2] for e in EF if e[0]-0.03<=y<=e[1]+0.03]
    if not cand: cand=[min(EF,key=lambda e:min(abs(y-e[0]),abs(y-e[1])))[2]]
    return min(cand,key=lambda c:abs(s-c))
new={}
sv=set(v for f in step for v in f.verts); ov=set(v for f in outer for v in f.verts)-sv
for v in bm.verts:
    x,y,z=v.co; s=S(x,y)
    if not (77.0<=y<=160.5) or abs(s-S0)>1.8: continue
    if v in sv: t=S0
    elif v in ov: t=min(s,S0)
    elif z>150: t=min(s,S0)
    elif z<146.5: t=max(s,S0)
    else: continue
    if abs(t-s)>1e-5: new[v]=t-s
for v,d in new.items(): v.co.x+=d
print('F408 roof verts moved',len(new),'max |dx| %.3f'%max(abs(d) for d in new.values()),flush=True)
bm.to_mesh(me); bm.free(); me.update()
R['mx_note_ws408']='ws408: wing east step straightened to one wall line (x = %.3f + %.3f*y)'%(S0,K)
# Parapet raise, infill, coping, joints, stains, back strip and top-row windows already sit on the straight line s=-169.37
# (insp408a.out); the raster drape wavered in front of and behind them. They are left where they are.
print('F408 done',flush=True)
