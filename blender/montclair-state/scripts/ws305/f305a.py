# ws305 f305a (merge208 CHAIN): replace collection-instance empties of the shrub assets (Shrub_*; plus the one Tree_* planter
# tree) with direct copies of the asset's core object at the same world transform. The asset cores sit ~100 m from the origin
# inside their collections ((12..21, -90, 0) for shrubs, (100, 90, 0) for the honey locust), so each empty lives ~100 m from
# where its plant draws: subset renders that cull by the object's own bbox drop the plant and the chunk planner files it by
# the empty. A copy (shared mesh, its own modifiers, as ws304 f304b) draws in the same place and sits where it draws.
# Nothing moves on screen: world = E.matrix_world @ T(-instance_offset) @ core.matrix_world. The copy takes the empty's name,
# collections and custom props; the empty is removed. Empties not in the view layer are only reported.
import bpy
from mathutils import Matrix
TAG = 'F305A'; OB = bpy.data.objects; vl = bpy.context.view_layer
vlo = set(o.name for o in vl.objects)
todo = [o for o in OB if o.type == 'EMPTY' and o.instance_type == 'COLLECTION' and o.instance_collection
        and o.instance_collection.name.split('.')[0].startswith(('Shrub_', 'Tree_'))]
print(TAG, 'candidates', len(todo))
n = 0; moved = []
for e in todo:
    ic = e.instance_collection
    live = e.name in vlo and not e.hide_render
    rend = [c for c in ic.all_objects if not c.hide_render and c.type == 'MESH']
    cores = [c for c in rend if len(c.data.vertices) > 0 and (c.modifiers or c.location.length > 1)]
    print(TAG, 'E', repr(e.name), 'live', live, 'ic', ic.name, 'objs', [(c.name, c.hide_render, len(c.data.vertices) if c.type == 'MESH' else -1,
          tuple(round(v, 1) for v in c.location), [m.type for m in c.modifiers]) for c in ic.all_objects], 'children', [c.name for c in e.children])
    if not live or e.children or len(cores) != 1:
        print(TAG, 'SKIP', repr(e.name), 'live', live, 'cores', len(cores)); continue
    if len(rend) != 1:
        # extra renderable objects (e.g. leaf cards at the origin) would also draw at the empty: report so it is visible
        print(TAG, 'NOTE extra renderable in', ic.name, [c.name for c in rend if c is not cores[0]])
    core = cores[0]
    M = e.matrix_world @ Matrix.Translation(-ic.instance_offset) @ core.matrix_world
    c = core.copy(); c.parent = None; c.matrix_world = M
    for col in e.users_collection: col.objects.link(c)
    for k in e.keys():
        try: c[k] = e[k]
        except Exception: pass
    nm = e.name; old = tuple(round(v, 2) for v in e.matrix_world.translation)
    OB.remove(e, do_unlink=True); c.name = nm
    if '_OFF' in globals():
        for m in c.modifiers:
            if (core.name, m.name) in _OFF: _OFF.append((c.name, m.name))
    moved.append((nm, old, tuple(round(v, 2) for v in c.matrix_world.translation)))
    n += 1
for nm, a, b in moved: print(TAG, 'M', repr(nm), 'empty', a, '-> plant', b)
print(TAG, 'replaced', n)
