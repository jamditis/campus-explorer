import bpy,re
from mathutils import Vector
F='/workspace/nj-scenes/montclair-state/montclair_state.blend'
N=['TZ_Cole_north_addition_UNVERIFIED','TZ_Cole_windows_EN_UNVERIFIED','Cole Hall 2020 north addition (LiDAR footprint/eave/ridge ME','WS15_Cole_addition_junction_filler_wall_UNVERIFIED','Susan A. Cole Hall walls','WS330_Cole_north_bed_east_recess_UNVERIFIED','WS330_Cole_east_block_wall_pebble_strip_UNVERIFIED','TZ_Cole_sill_drips_EN_UNVERIFIED']
with bpy.data.libraries.load(F) as (a,b):
    b.objects=[n for n in a.objects if n in N or n.startswith('Cole Hall 2020')]
for o in b.objects: bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update()
for o in b.objects:
    if o.name.startswith(('WS330','TZ_Cole_sill')): 
        me=o.data; print('B339',o.name[:30],'verts',[(round(v.co.x,1),round(v.co.y,1),round(v.co.z,2)) for v in me.vertices][:80]); continue
    me=o.data; M=o.matrix_world
    print('O339',o.name[:30],o.matrix_world.translation,len(me.polygons),'f')
    # east-facing faces in x -101..-88, y -90..-58
    rows=[]
    for p in me.polygons:
        c=M@p.center; n=(M.to_3x3()@p.normal)
        if -101<c.x<-88 and -90<c.y<-58 and 132<c.z<150:
            vs=[M@me.vertices[i].co for i in p.vertices]
            rows.append((round(c.y,1),round(c.z,2),round(c.x,2),me.materials[p.material_index].name[:14] if me.materials else '',tuple(round(x,2) for x in n),len(vs),(round(min(v.y for v in vs),2),round(max(v.y for v in vs),2),round(min(v.z for v in vs),2),round(max(v.z for v in vs),2)),(round(min(v.x for v in vs),2),round(max(v.x for v in vs),2))))
    rows.sort()
    for r in rows[:260]: print('F339',o.name[:12],r)
