# ws301 f301a (#354 rule-6 route): drop the ws297/ws298 terrain clamp under the Kasser lower plaza and raise the paving instead.
# 1. Terrain_LiDAR_DTM_1m vertices go back to the pre-ws297 file (montclair_state_ws296.blend = release model-20261202), so the
#    published DTM is the LiDAR DTM again (AGENTS.md rule 6).
# 2. COLE_plaza_deck_bs vertices rise to clear the evaluated terrain (all GN modifiers on) by CLR, with a G-grade feather
#    (R'(v) = max_u R(u) - G*|uv|), never lowered. Where the 1 m DTM smooths the stair's 1.4 m rise, the deck covers the lowest treads.
# MODE=light: run in an empty file with the needed objects appended and write the deck coords to f301a.json.
# MODE=apply: run on main, apply f301a.json + the terrain restore, report what now sits under the raised deck, save ws301a.
import bpy, json, os, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
MODE=os.environ.get('MODE','light'); CLR=0.03; G=0.08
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
print('F301A terrain verts restored',len(ch),'bbox x',round(min(xs),1),round(max(xs),1),'y',round(min(ys),1),round(max(ys),1),'max up',round(max(c[1].z-c[0].z for c in ch),3))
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
    for it in range(4):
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
        R={i:z-(dm@D.data.vertices[i].co).z for i,z in need.items() if z-(dm@D.data.vertices[i].co).z>1e-4}
        print('F301A iter',it,'terrain pokes through top surface',npk,'deck verts needing raise',len(R),'max',round(max(R.values()),3) if R else 0)
        if not R: break
        src=[(dm@D.data.vertices[i].co,r) for i,r in R.items()]; rmax=max(R.values()); cnt=0; mx=0
        for v in D.data.vertices:
            w=dm@v.co; best=0
            for p,r in src:
                d=math.hypot(p.x-w.x,p.y-w.y)
                if d<rmax/G+0.01: best=max(best,r-G*d)
            if best>1e-4:
                w.z+=best; v.co=di@w; cnt+=1; mx=max(mx,best)
        D.data.update(); print('F301A iter',it,'raised',cnt,'max',round(mx,3))
    out={'deck':[[i,*tuple(v.co)] for i,v in enumerate(D.data.vertices)],'n':len(D.data.vertices)}
    json.dump(out,open(DIR+'scripts/ws301/f301a.json','w')); print('F301A WROTE json')
else:
    J=json.load(open(DIR+'scripts/ws301/f301a.json')); assert J['n']==len(D.data.vertices)
    old=[dm@v.co for v in D.data.vertices]; c=0; mx=0
    for i,x,y,z in J['deck']:
        v=D.data.vertices[i]; nv=Vector((x,y,z)); d=(di.inverted()@nv).z-(dm@v.co).z if False else (dm@nv).z-(dm@v.co).z
        assert d>-1e-5 and abs(nv.x-v.co.x)<1e-6
        if d>1e-5: c+=1; mx=max(mx,d)
        v.co=nv
    D.data.update(); print('F301A APPLY deck verts raised',c,'max',round(mx,3))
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
        print('F301A NEAR',ob.name[:60],'verts',tot,'under new deck',bur,'deepest',round(deep,3))
    bpy.ops.wm.save_as_mainfile(filepath=DIR+'montclair_state_ws301a.blend',compress=True,copy=True); print('F301A SAVED')
