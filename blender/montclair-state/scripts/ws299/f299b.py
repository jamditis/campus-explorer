# ws299b: the Kasser stair's top landing (the 22.8 m2 Kasser_step_concrete_cm face at z 130.25 in 'Alexander Kasser Theater roof (LiDAR)')
# stood 2-7 cm proud of COLE_plaza_deck_bs along its E and N edges (deck 130.18-130.23 there; ws297/ws298 self-review). Deck vertices
# outside the landing within 1.5 m of those two edges (projection inside the edge) rise to max(z, 130.245 - 0.05 * d): the deck meets the
# landing 5 mm under its top (only vertices within 10 cm of the top) and runs back to the LiDAR grade at no more than 5%. S edge (cheek wall) and W edge (flight) untouched.
import bpy
from mathutils import Vector
K=bpy.data.objects['Alexander Kasser Theater roof (LiDAR)']; km=K.matrix_world; kme=K.data
F=[p for p in kme.polygons if (lambda c:-190<c.x<-184 and -68<c.y<-61 and abs(c.z-130.25)<0.02)(km@p.center) and p.area>5]
assert len(F)==1, len(F)
V=[(km@kme.vertices[i].co) for i in F[0].vertices]; ZT=max(v.z for v in V)
cen=sum(V,Vector())/len(V)
# edges whose outer deck is near the top: pick by mean deck height later; here by geometry: the E and N edges are the ones whose
# midpoint is east / north of the centroid most (edge 1 and 2 in probe299c order)
E=[(V[i],V[(i+1)%4]) for i in range(4)]
def mid(e): return (e[0]+e[1])/2
EN=[e for e in E if (mid(e)-cen).x>1.0 or (mid(e)-cen).y>2.0]
print('F299B landing top',round(ZT,3),'edges used',[(tuple(round(c,2) for c in mid(e)[:2])) for e in EN])
def inside(x,y):
    s=0
    for a,b in E:
        cr=(b.x-a.x)*(y-a.y)-(b.y-a.y)*(x-a.x); s+= (1 if cr>0 else -1)
    return abs(s)==4
D=bpy.data.objects['COLE_plaza_deck_bs']; dme=D.data; dm=D.matrix_world; di=dm.inverted(); n=0; mx=0
for v in dme.vertices:
    w=dm@v.co
    if inside(w.x,w.y): continue
    best=None
    for a,b in EN:
        ab=(b-a); ab.z=0; L=ab.length; u=ab/L; ap=Vector((w.x-a.x,w.y-a.y,0)); t=ap.dot(u)
        if 0<=t<=L:
            d=(ap-u*t).length
            if best is None or d<best: best=d
    if best is None or best>1.5: continue
    if ZT-w.z>0.10: continue  # only the few-cm lip; lower deck (the flight's lower plaza at the NW corner) is left alone
    nz=max(w.z,ZT-0.005-0.05*best)
    if nz>w.z+1e-4: mx=max(mx,nz-w.z); w.z=nz; v.co=di@w; n+=1
dme.update(); print('F299B deck verts raised',n,'max %.3f'%mx)
bpy.ops.wm.save_as_mainfile(filepath='/workspace/nj-scenes/montclair-state/montclair_state_ws299b.blend', compress=True, copy=True); print('F299B SAVED')
