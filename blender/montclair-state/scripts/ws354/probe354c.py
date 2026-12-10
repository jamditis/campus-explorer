import bpy
from mathutils import Vector
exec(open('/workspace/nj-scenes/montclair-state/scripts/ws349/common349.py').read())
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
for y in (-244,-248,-252,-255,-257.5,-259,-261):
    row=[]
    for x in (-206,-205,-204.2,-203.6,-203,-202.5,-202,-201.5,-201,-200,-198):
        ok,loc,n,i,ob,_=sc.ray_cast(dg,Vector((x,y,300)),Vector((0,0,-1)))
        row.append('%.3f%s'%(loc.z,ob.name[3:8]) if ok else '-')
    print('P y',y,row)
