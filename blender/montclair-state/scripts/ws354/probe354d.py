import bpy
for pre in ('WS129_Chapin_S_lot_asphalt','WS129e_Chapin_S_lot_E_part','WS129_Chapin_S_lot_S_curb','WS129e_Chapin_S_lot_S_curb'):
    o=next(o for o in bpy.data.objects if o.name.startswith(pre)); mw=o.matrix_world
    print('P',o.name[:40],len(o.data.vertices))
    vs=sorted(((round((mw@v.co).x,2),round((mw@v.co).y,2),round((mw@v.co).z,3)) for v in o.data.vertices if -205.5<(mw@v.co).x<-200.5 and (mw@v.co).y<-256.2))
    for t in vs[:60]: print('P ',t)
