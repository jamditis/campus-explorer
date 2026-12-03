# ws306 probe C (no save): faces of the Kasser roof mesh in x -187..-178, y -64..-57 by material, with centre, normal, z span
import bpy
with bpy.data.libraries.load('/workspace/nj-scenes/montclair-state/montclair_state_ws306a.blend') as (a,b): b.objects=['Alexander Kasser Theater roof (LiDAR)']
o=b.objects[0]; m=o.matrix_world; me=o.data
for p in me.polygons:
    c=m@p.center
    if -187<c.x<-178 and -64<c.y<-57 and o.material_slots[p.material_index].name!='Arcade_concrete_floor_ck':
        zs=[(m@me.vertices[v].co).z for v in p.vertices]; xs=[(m@me.vertices[v].co).x for v in p.vertices]; ys=[(m@me.vertices[v].co).y for v in p.vertices]
        print('P306C',o.material_slots[p.material_index].name[:24],p.index,'c',tuple(round(v,2) for v in c),'n',tuple(round(v,2) for v in p.normal),'x',round(min(xs),2),round(max(xs),2),'y',round(min(ys),2),round(max(ys),2),'z',round(min(zs),2),round(max(zs),2))
