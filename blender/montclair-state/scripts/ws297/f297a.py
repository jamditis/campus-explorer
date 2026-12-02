# ws297 (#313): COLE_plaza_deck_bs regraded to the 2023 LiDAR at the Kasser plaza stair.
# Evidence: 2023 USGS LiDAR classes 1+2 (scripts/ws297/las297.py, grid297.py): lower plaza ~128.6-128.8 m W of x -191,
# a ~1.4 m rise over x -191..-188 (y -67..-61), upper plaza ~130.1-130.2 m E of it. The model's deck was a smooth ramp
# (0.3-0.4 m high W of the stair, 0.4-0.7 m low E of it), so the LiDAR-fitted Kasser stair (Kasser_step_concrete_cm) met nothing.
# Edit: deck verts in x -198..-178, y -70.5..-61.2 move to the 3x3-median LiDAR; under the stair (x -192..-188.3) to 128.75;
# feathered over 2 m at the S and E edges. No other object edited. DRY=1 reports only.
import bpy, numpy as np, os
DRY=os.environ.get('DRY')=='1'
d=np.load('/workspace/nj-scenes/montclair-state/data/ws297_grid.npz'); g=d['g']; X0=float(d['X0']); Y0=float(d['Y0']); S=float(d['S'])
def L(x,y):
    i=int((y-Y0)/S); j=int((x-X0)/S)
    w=g[max(i-1,0):i+2, max(j-1,0):j+2]; w=w[np.isfinite(w)]
    return float(np.median(w)) if w.size else None
o=bpy.data.objects['COLE_plaza_deck_bs']; mw=o.matrix_world; mi=mw.inverted()
def wt(x,y):
    if x<-198 or x>-176 or y<-70.5 or y>-61.2: return 0.0
    a=min(1.0,(y+70.5)/2.0); b=min(1.0,(-176-x)/2.0) ; c=min(1.0,(-61.2-y)/0.3)
    return max(0.0,min(a,b,c))
moved=0; dzs=[]
for v in o.data.vertices:
    w=mw@v.co; k=wt(w.x,w.y)
    if k<=0: continue
    if -192.0<=w.x<=-188.3 and w.y>-67.2: t=128.75
    else:
        t=L(w.x,w.y)
        if t is None: continue
        if w.x>-188.3: t=min(t,130.25)
    nz=w.z+(t-w.z)*k
    dzs.append(nz-w.z)
    if not DRY:
        w2=w.copy(); w2.z=nz; v.co=mi@w2
    moved+=1
dzs=np.array(dzs); print('F297 moved',moved,'dz min %.2f max %.2f mean %.2f'%(dzs.min(),dzs.max(),dzs.mean()))
# poke check: other ground-ish meshes above the new deck in the W lower plaza
for ob in bpy.data.objects:
    if ob.type!='MESH' or ob.hide_render or ob is o: continue
    if not any(s in ob.name.lower() for s in ('terrain','ground','lawn','grass','soil','bed','mulch','paving')): continue
    m=ob.matrix_world; c=0
    for v in ob.data.vertices:
        w=m@v.co
        if -197<w.x<-192 and -68<w.y<-61.5 and w.z>128.95: c+=1
    if c: print('F297 POKE?',ob.name,c)

# ws297 terrain clamp under the lowered W plaza: DTM verts that would stand above the deck go 8 cm under it
T=bpy.data.objects.get('Terrain_LiDAR_DTM_1m'); tm=T.matrix_world; ti=tm.inverted(); tc=0
print('F297 terrain mods',[ (m.type,m.show_render) for m in T.modifiers])
for v in T.data.vertices:
    w=tm@v.co
    if -198<w.x<-191.8 and -69<w.y<-61.2:
        t=L(w.x,w.y)
        if t is not None and w.z>t-0.04:
            if not DRY:
                w2=w.copy(); w2.z=t-0.08; v.co=ti@w2
            tc+=1
print('F297 terrain verts clamped',tc)
if not DRY: T.data.update()
dg=bpy.context.evaluated_depsgraph_get(); Te=T.evaluated_get(dg); me=Te.to_mesh(); c=0
for v in me.vertices:
    w=tm@v.co
    if -197<w.x<-192 and -68<w.y<-61.5:
        t=L(w.x,w.y)
        if t is not None and w.z>t-0.02: c+=1
print('F297 evaluated terrain verts above deck',c); Te.to_mesh_clear()
if not DRY:
    o.data.update()
    out='/workspace/nj-scenes/montclair-state/montclair_state_ws297a.blend'
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True, copy=True); print('F297 SAVED',out)
