import bpy, collections
for nm in ('WS129_Chapin_S_lot_S_curb_LiDARstep_UNVERIFIED','WS129e_Chapin_S_lot_S_curb_E_ext_LiDARstep_UNVERIFIED','WS129f_lot_S_curb_lawn_apron_LiDARcurbtop_UNVERIFIED'):
    o=next(o for o in bpy.data.objects if o.name.startswith(nm[:30]) and nm.split('_')[0]==o.name.split('_')[0]); mw=o.matrix_world
    print('P',o.name,len(o.data.vertices),len(o.data.polygons),[ (m.name) for m in o.data.materials])
    bins=collections.defaultdict(list)
    for v in o.data.vertices:
        w=mw@v.co; bins[int(w.x//2)*2].append((w.z,w.y))
    for k in sorted(bins):
        zs=[z for z,y in bins[k]]; ys=[y for z,y in bins[k]]
        print('P  x',k,'n',len(zs),'zmax %.3f zmin %.3f'%(max(zs),min(zs)),'y %.1f..%.1f'%(min(ys),max(ys)))
