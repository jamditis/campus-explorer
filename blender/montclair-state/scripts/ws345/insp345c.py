import bpy
from mathutils import Vector
OB=bpy.data.objects
Wn=Vector((0.9733,-0.2303)); W0=Vector((-96.94,-79.7)); tt=Vector((0.2303,0.9733))
for n in ['WS330_Cole_east_block_wall_pebble_strip_UNVERIFIED','WS339_Cole_addition_E_plinth_UNVERIFIED','WS339_Cole_addition_E_service_panel_UNVERIFIED','TZ_Cole_north_addition_UNVERIFIED']:
    o=OB[n]; me=o.data
    for p in me.polygons:
        c=o.matrix_world@p.center; d=c.xy-W0; s=d.dot(tt); oo=d.dot(Wn)
        if -2.2<s<-0.8 and -0.6<oo<0.7 and c.z<133.3:
            print('F',n[:14],p.index,p.material_index,'s%.2f o%.3f z%.3f nz%.2f no%.2f'%(s,oo,c.z,p.normal.z,p.normal.xy.dot(Wn)))
