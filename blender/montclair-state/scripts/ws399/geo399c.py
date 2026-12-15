# ws399 geo399c (geo python + shapely): Memorial Auditorium rooftop boxes left at the old roof levels by the ws398 rebuild.
# Roof_hvac / Roof_pent boxes that straddle the new stage tower (T) or house block (H) outline stood half inside a wall or
# hung over a lower roof (renders/wip/20261214-1649). Each straddling box gets the smallest plan shift (0.1 m steps along
# the building axes) that puts it wholly on one roof level, 0.3 m clear of the taller block's walls, and its base is set to
# that level with its old offset kept. Boxes wholly inside a taller block (buried, not visible) are left. Positions UNVERIFIED.
# In: scripts/ws398/ma398a_geom.json (H, T outlines), scripts/ws399/insp399c.out. Out: scripts/ws399/ma399c_moves.json
import json, re, numpy as np
from shapely.geometry import Polygon, box
from shapely import affinity
g=json.load(open('/workspace/nj-scenes/montclair-state/scripts/ws398/ma398a_geom.json'))
H=Polygon([p[:2] for p in g['H']]); T=Polygon([p[:2] for p in g['T']])
LV={'T':156.07,'H':150.32,'W':145.57}
from shapely.ops import unary_union
R=g['roof']; FP=Polygon([R['v'][i][:2] for i in R['f'][0][0]]).buffer(0)  # face 0 = the 145.57 footprint roof
FPin=FP.buffer(-0.1)  # whole roof footprint, 0.1 m in from its edge: a box may not hang over the outer walls
U=np.array([0.972,-0.236]); V=np.array([0.236,0.972])
def level_ok(b):
    if T.buffer(-0.3).contains(b): return 'T'
    if H.buffer(-0.3).contains(b) and b.distance(T)>=0.3: return 'H'
    if b.distance(T)>=0.3 and b.distance(H)>=0.3 and FPin.contains(b): return 'W'
    return None
# every box over Memorial (old footprints; a moved box replaces its own): a new spot may not touch another box (Codex P2 on
# PR 456: hvac 40 had landed in the corner of pent 24). Boxes are checked in file order, so a moved box's new footprint counts.
ALL={}
for l in open('/workspace/nj-scenes/montclair-state/scripts/ws399/insp399c.out'):
    m=re.match(r'INSP399C (Roof_hvac|Roof_pent) verts \d+ first (\d+) bb ([\d.]+) ([\d.]+) ([\d.]+) ([\d.]+) z ([\d.]+) ([\d.]+)',l)
    if m:
        x0,x1,y0,y1,z0,z1=map(float,m.groups()[2:]); ALL[(m.group(1),int(m.group(2)))]=(box(x0,y0,x1,y1),z0,z1)
def clear(key,bb,za,zb):
    for k,(o,z0,z1) in ALL.items():
        if k==key or z1<=za or z0>=zb: continue
        if o.distance(bb)<0.3: return False
    return True
moves=[]
for l in open('/workspace/nj-scenes/montclair-state/scripts/ws399/insp399c.out'):
    m=re.match(r'INSP399C (Roof_hvac|Roof_pent) verts \d+ first (\d+) bb ([\d.]+) ([\d.]+) ([\d.]+) ([\d.]+) z ([\d.]+) ([\d.]+)',l)
    if not m: continue
    n=m.group(1); first=int(m.group(2)); x0,x1,y0,y1,z0,z1=map(float,m.groups()[2:])
    b=box(x0,y0,x1,y1); oldlv=min(LV.values(),key=lambda L:abs(L-z0)); off=oldlv-z0
    cur=level_ok(b)
    if cur and abs(LV[cur]-oldlv)<0.05: continue  # sits on its level already
    if (H.contains(b) or T.contains(b)) and z1<(LV['T'] if T.contains(b) else LV['H']): print('GEO399C buried, left',n,first); continue
    best=None
    for want_same in (True,False):  # keep the box on the roof level it was built for when a spot is within 6 m (else the nearest spot on any level, up to 15 m)
        for s in np.arange(0.1,(6.01 if want_same else 15.01),0.1):
            for d in (U,-U,V,-V,(U+V)/2**.5,(U-V)/2**.5,(-U+V)/2**.5,(-U-V)/2**.5):
                bb=affinity.translate(b,*(d*s)); lv=level_ok(bb)
                if lv and (not want_same or abs(LV[lv]-oldlv)<0.05):
                    dz_=LV[lv]-off-z0
                    if clear((n,first),bb,z0+dz_,z1+dz_): best=(s,d*s,lv); break
            if best: break
        if best: break
    if not best: print('GEO399C no spot',n,first); continue
    s,dxy,lv=best; dz=LV[lv]-off-z0
    ALL[(n,first)]=(affinity.translate(b,*dxy),z0+dz,z1+dz)
    moves.append({'obj':n,'first':first,'bb':[x0,x1,y0,y1,z0,z1],'dx':round(float(dxy[0]),3),'dy':round(float(dxy[1]),3),'dz':round(dz,3),'level':lv})
    print('GEO399C move',n,first,'from z %.2f'%z0,'shift %.1f m'%s,'to level',lv,'dz %.2f'%dz,flush=True)
json.dump(moves,open('/workspace/nj-scenes/montclair-state/scripts/ws399/ma399c_moves.json','w'),indent=1)
