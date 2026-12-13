import bpy
from mathutils import Vector
FILE='/workspace/nj-scenes/montclair-state/montclair_state.blend'
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
N=['WS368_CCIS_N_end_hip_tile_ORTHO_UNVERIFIED','WS374_CCIS_high_block_E_roof_slope_hip_LIDAR_UNVERIFIED','WS368_CCIS_deck_north_end_ORTHO_UNVERIFIED','WS370_CCIS_N_stair_tower_top_wall_UNVERIFIED','WS374_CCIS_high_block_E_N_walls_LIDAR_UNVERIFIED']
with bpy.data.libraries.load(FILE) as (a,b): b.objects=N
for o in b.objects:
    mw=o.matrix_world
    print('OBJ',o.name,len(o.data.vertices),len(o.data.polygons),[m.name for m in o.data.materials],'parent',o.parent)
    if len(o.data.polygons)<80:
      for f in o.data.polygons:
        print('  F%d mat%d '%(f.index,f.material_index)+' '.join('(%.2f,%.2f,%.2f)'%uvz(mw@o.data.vertices[i].co) for i in f.vertices))
    else:
      us=[uvz(mw@v.co) for v in o.data.vertices]
      print('  u %.2f..%.2f v %.2f..%.2f z %.2f..%.2f'%(min(p[0] for p in us),max(p[0] for p in us),min(p[1] for p in us),max(p[1] for p in us),min(p[2] for p in us),max(p[2] for p in us)))
      e=[p for p in us if p[0]>5]
      for p in sorted(e,key=lambda p:p[1]): print('   E %.2f %.2f %.2f'%p)
