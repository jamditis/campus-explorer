# ws305 probe b: append every shrub-like object; report which are collection-instance empties, their local location and
# the instanced collection's core location / instance_offset (matrix_world is not evaluated for appended, unlinked objects)
import bpy, os
F = os.environ.get('INF', '/workspace/nj-scenes/montclair-state/montclair_state.blend')
with bpy.data.libraries.load(F, link=False) as (src, dst):
    dst.objects = [n for n in src.objects if any(k in n.lower() for k in ('shrub', 'azalea', 'yew', 'boxwood', 'planter'))]
sc = bpy.context.scene
for o in dst.objects:
    if o and not o.users_collection: sc.collection.objects.link(o)
bpy.context.view_layer.update()
cores = {}
for o in dst.objects:
    if o is None: continue
    if o.instance_type == 'COLLECTION' and o.instance_collection:
        ic = o.instance_collection
        print('PROBE305B EMPTY', repr(o.name), tuple(round(v, 2) for v in o.location), tuple(round(v, 2) for v in o.matrix_world.translation),
              'par', o.parent.name if o.parent else None, 'ic', ic.name, tuple(round(v, 2) for v in ic.instance_offset),
              [(c.name, tuple(round(v, 2) for v in c.location), c.parent.name if c.parent else None) for c in ic.all_objects])
print('PROBE305B done', sum(1 for o in dst.objects if o and o.instance_type == 'COLLECTION'))
