# ws405 section probe (no save): faces crossing a section line across the N pavilion west eave (v=VS) and north eave (u=US).
import bpy, os
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
U=(0.9777832367586061,-0.20961856290382183); V=(0.20961856290382183,0.9777832367586061)
for nm in ['Life Hall roof (LiDAR)','Life Hall eave soffit + fascia + rafter tails','Life Hall walls','Life Hall window reveals + sills']:
    ob=bpy.data.objects[nm]; M=ob.matrix_world; me=ob.data
    for p in me.polygons:
        c=M@p.center; u=c.x*U[0]+c.y*U[1]; v=c.x*V[0]+c.y*V[1]
        vs=[M@me.vertices[i].co for i in p.vertices]
        vv=[w.x*V[0]+w.y*V[1] for w in vs]; uu=[w.x*U[0]+w.y*U[1] for w in vs]
        if min(vv)<=float(os.environ['VS'])<=max(vv) and -11<u<-5 and c.z>143:
            print('SECW',nm[10:25],p.material_index,'u %.2f..%.2f z %.2f..%.2f nz %.2f'%(min(uu),max(uu),min(w.z for w in vs),max(w.z for w in vs),(M.to_3x3()@p.normal).z))
        if min(uu)<=float(os.environ['US'])<=max(uu) and 103<v<110 and c.z>143:
            print('SECN',nm[10:25],p.material_index,'v %.2f..%.2f z %.2f..%.2f nz %.2f'%(min(vv),max(vv),min(w.z for w in vs),max(w.z for w in vs),(M.to_3x3()@p.normal).z))
