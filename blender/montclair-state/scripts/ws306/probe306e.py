# ws306 probe E (no save): Segal walkers + Cole arc + cafe furniture near the arc
import bpy
M='/workspace/nj-scenes/montclair-state/montclair_state_ws306b.blend'
with bpy.data.libraries.load(M) as (a,b): b.objects=[n for n in a.objects if n.startswith('WS89_Segal_walker') or n.startswith('Plaza long arched wall ARC') or 'cafe' in n.lower() or 'bistro' in n.lower()]
for o in b.objects:
    bb=[o.matrix_world@__import__('mathutils').Vector(c) for c in o.bound_box]
    print('P306E',o.name[:80],o.type,tuple(round(v,2) for v in o.location),'rotz',round(__import__('math').degrees(o.rotation_euler.z),1),'bb',round(min(v.x for v in bb),1),round(max(v.x for v in bb),1),round(min(v.y for v in bb),1),round(max(v.y for v in bb),1),round(min(v.z for v in bb),2),'hide',o.hide_render, 'par', o.parent.name if o.parent else None)
