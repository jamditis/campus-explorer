# ws301 f301b = f301a with a cleaner raise: the required deck heights in the lower-plaza band in front of the flight (y -66.9..-60.5) are folded into one
# monotone profile along x (rising toward the stair, max grade G), so the raised deck meets the flight on straight lines; then f301a's
# cone pass mops up what is left. Writes f301b.json / ws301b.
# ws301 f301a (#354 rule-6 route): drop the ws297/ws298 terrain clamp under the Kasser lower plaza and raise the paving instead.
# 1. Terrain_LiDAR_DTM_1m vertices go back to the pre-ws297 file (montclair_state_ws296.blend = release model-20261202), so the
#    published DTM is the LiDAR DTM again (AGENTS.md rule 6).
# 2. COLE_plaza_deck_bs vertices rise to clear the evaluated terrain (all GN modifiers on) by CLR, with a G-grade feather
#    (R'(v) = max_u R(u) - G*|uv|), never lowered. Where the 1 m DTM smooths the stair's 1.4 m rise, the deck covers the lowest treads.
# MODE=light: run in an empty file with the needed objects appended and write the deck coords to f301b.json.
# MODE=apply: run on main, apply f301b.json + the terrain restore, report what now sits under the raised deck, save ws301a.
import bpy, json, os, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
MODE=os.environ.get('MODE','light'); CLR=0.03; G=0.08; G2=0.06
DIR='/workspace/nj-scenes/montclair-state/'
names=['Terrain_LiDAR_DTM_1m','COLE_plaza_deck_bs','Alexander Kasser Theater roof (LiDAR)','WS40_Cole_deck_cut_fascia_concrete_UNVERIFIED','COLE_plaza_edge_bs']
if MODE=='light':
    with bpy.data.libraries.load(DIR+'montclair_state.blend') as (a,b): b.objects=list(names)
    for o in b.objects: bpy.context.scene.collection.objects.link(o)
T=bpy.data.objects['Terrain_LiDAR_DTM_1m']; D=bpy.data.objects['COLE_plaza_deck_bs']
with bpy.data.libraries.load(DIR+'montclair_state_ws296.blend') as (a,b2): b2.meshes=[T.data.name]
M0=b2.meshes[0]; assert len(M0.vertices)==len(T.data.vertices)
tm=T.matrix_world; ch=[]
for v,v0 in zip(T.data.vertices,M0.vertices):
    if (v.co-v0.co).length>1e-6: ch.append((tm@v.co,tm@v0.co)); v.co=v0.co.copy()
T.data.update()
xs=[c[0].x for c in ch]; ys=[c[0].y for c in ch]
print('F301B terrain verts restored',len(ch),'bbox x',round(min(xs),1),round(max(xs),1),'y',round(min(ys),1),round(max(ys),1),'max up',round(max(c[1].z-c[0].z for c in ch),3))
bpy.data.meshes.remove(M0)
dm=D.matrix_world; di=dm.inverted()
def others(dg):
    return [(o.name,BVHTree.FromObject(o,dg),o.matrix_world) for o in [bpy.data.objects[n] for n in names if n in bpy.data.objects] if o is not T]
def ray(bv,m,x,y):
    mi=m.inverted(); h=bv.ray_cast(mi@Vector((x,y,300.0)),(mi.to_3x3()@Vector((0,0,-1))).normalized())
    return (m@h[0]).z if h[0] else None
def terr_pts(dg):
    e=T.evaluated_get(dg); me=e.to_mesh(); out=[tm@v.co for v in me.vertices]; bvt=BVHTree.FromObject(T,dg); e.to_mesh_clear(); return out,bvt
BOX=(-205,-158,-104,-56)
if MODE=='light':
    for it in range(5):
        dg=bpy.context.evaluated_depsgraph_get(); tp,bvt=terr_pts(dg); bvd=BVHTree.FromObject(D,dg); ob=others(dg)
        need={}  # deck vert index -> required z
        kd=KDTree(len(D.data.vertices))
        for i,v in enumerate(D.data.vertices): kd.insert(dm@v.co,i)
        kd.balance()
        npk=0
        for w in tp:
            if not(BOX[0]<w.x<BOX[1] and BOX[2]<w.y<BOX[3]): continue
            top=None
            for n,bv,m in ob:
                z=ray(bv,m,w.x,w.y)
                if z is not None and (top is None or z>top): top=z
            dz=ray(bvd,dm,w.x,w.y)
            if dz is None or top is None or top>w.z+3: continue
            if w.z>top-0.005: npk+=1
            if dz<top-0.005 and w.z<top-0.005: continue  # under a stair tread, hidden
            if w.z+CLR>dz:
                for co,i,d in kd.find_n(Vector((w.x,w.y,dz)),6):
                    if math.hypot(co.x-w.x,co.y-w.y)<0.75: need[i]=max(need.get(i,-1e9),w.z+CLR)
        # deck verts vs terrain at the same xy
        for i,v in enumerate(D.data.vertices):
            w=dm@v.co
            if not(BOX[0]<w.x<BOX[1] and BOX[2]<w.y<BOX[3]): continue
            mi=tm.inverted(); h=bvt.ray_cast(mi@Vector((w.x,w.y,300.0)),Vector((0,0,-1)))
            cov=[ray(bv,m,w.x,w.y) for n,bv,m in ob if n!=D.name]
            if any(z is not None and w.z+0.005<z<w.z+3 for z in cov): continue  # stair tread above: hidden
            if h[0]:
                tz=(tm@h[0]).z
                if tz+CLR>w.z: need[i]=max(need.get(i,-1e9),tz+CLR)
        if it==0:
            # monotone x profile over the band
            BX=(-199.5,-186.0); BY=(-66.9,-60.5); st=0.25; nb=int((BX[1]-BX[0])/st)+1; Pn=[-1e9]*nb
            for i,z in need.items():
                w=dm@D.data.vertices[i].co
                if BX[0]<=w.x<=BX[1] and BY[0]<=w.y<=BY[1]: k=int((w.x-BX[0])/st); Pn[k]=max(Pn[k],z)
            P=[-1e9]*nb
            for k in range(nb):
                for k2 in range(k,nb):
                    if Pn[k2]>-1e8: P[k]=max(P[k],Pn[k2]-G2*(k2-k)*st)
            for k in range(1,nb): P[k]=max(P[k],P[k-1])
            print('F301B profile',[(round(BX[0]+k*st,2),round(P[k],3)) for k in range(nb) if P[k]>-1e8][::2])
            def prof(x):
                if x<BX[0] or x>BX[1]: return -1e9
                return P[min(nb-1,int((x-BX[0])/st))]
            c=0; mx=0
            for v in D.data.vertices:
                w=dm@v.co; dy=max(0,BY[0]-w.y,w.y-BY[1]); t=prof(w.x)-G2*dy
                if t>w.z+1e-4: mx=max(mx,t-w.z); w.z=t; v.co=di@w; c+=1
            D.data.update(); print('F301B profile raised',c,'max',round(mx,3)); continue
        R={i:z-(dm@D.data.vertices[i].co).z for i,z in need.items() if z-(dm@D.data.vertices[i].co).z>1e-4}
        print('F301B iter',it,'terrain pokes through top surface',npk,'deck verts needing raise',len(R),'max',round(max(R.values()),3) if R else 0)
        if not R: break
        src=[(dm@D.data.vertices[i].co,r) for i,r in R.items()]; rmax=max(R.values()); cnt=0; mx=0
        for v in D.data.vertices:
            w=dm@v.co; best=0
            for p,r in src:
                d=math.hypot(p.x-w.x,p.y-w.y)
                if d<rmax/G+0.01: best=max(best,r-G*d)
            if best>1e-4:
                w.z+=best; v.co=di@w; cnt+=1; mx=max(mx,best)
        D.data.update(); print('F301B iter',it,'raised',cnt,'max',round(mx,3))
    out={'deck':[[i,*tuple(v.co)] for i,v in enumerate(D.data.vertices)],'n':len(D.data.vertices)}
    json.dump(out,open(DIR+'scripts/ws301/f301b.json','w')); print('F301B WROTE json')
else:
    J=json.load(open(DIR+'scripts/ws301/f301b.json')); assert J['n']==len(D.data.vertices)
    old=[dm@v.co for v in D.data.vertices]; c=0; mx=0
    for i,x,y,z in J['deck']:
        v=D.data.vertices[i]; nv=Vector((x,y,z)); d=(di.inverted()@nv).z-(dm@v.co).z if False else (dm@nv).z-(dm@v.co).z
        assert d>-1e-5 and abs(nv.x-v.co.x)<1e-6
        if d>1e-5: c+=1; mx=max(mx,d)
        v.co=nv
    D.data.update(); print('F301B APPLY deck verts raised',c,'max',round(mx,3))
    dg=bpy.context.evaluated_depsgraph_get(); bvd=BVHTree.FromObject(D,dg)
    RB=(-199,-186,-71.5,-60.5)
    for ob in bpy.data.objects:
        if ob.type!='MESH' or ob.hide_render or ob in (D,T): continue
        bb=[ob.matrix_world@Vector(k) for k in ob.bound_box]
        if max(b.x for b in bb)<RB[0] or min(b.x for b in bb)>RB[1] or max(b.y for b in bb)<RB[2] or min(b.y for b in bb)>RB[3] or min(b.z for b in bb)>130.5 or max(b.z for b in bb)<128: continue
        e=ob.evaluated_get(dg); me=e.to_mesh(); m=ob.matrix_world; bur=0; tot=0; deep=0
        for v in me.vertices:
            w=m@v.co
            if RB[0]<w.x<RB[1] and RB[2]<w.y<RB[3]:
                dz=ray(bvd,dm,w.x,w.y)
                if dz is None: continue
                tot+=1
                if w.z<dz-0.01: bur+=1; deep=max(deep,dz-w.z)
        e.to_mesh_clear()
        print('F301B NEAR',ob.name[:60],'verts',tot,'under new deck',bur,'deepest',round(deep,3))
    bpy.ops.wm.save_as_mainfile(filepath=DIR+'montclair_state_ws301b.blend',compress=True,copy=True); print('F301B SAVED')
