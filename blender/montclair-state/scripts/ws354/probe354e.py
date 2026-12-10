import bpy
from mathutils import Vector
exec(open('/workspace/nj-scenes/montclair-state/scripts/ws349/common349.py').read())
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
xs=[-240,-237,-234,-232,-230,-228,-226,-224,-221]
print('P x   ',xs)
for y in (-248,-250,-252,-254,-256,-258,-260,-263,-266,-270):
    row=[]
    for x in xs:
        ok,loc,n,i,ob,_=sc.ray_cast(dg,Vector((x,y,300)),Vector((0,0,-1)))
        row.append('%.2f%s'%(loc.z,ob.name[2:6]) if ok else '-')
    print('P y',y,row)
