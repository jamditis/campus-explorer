# ws305 probe: list collection-instance empties in main (names only via library load), then append the instancing ones
import bpy, os
F = os.environ.get('INF', '/workspace/nj-scenes/montclair-state/montclair_state.blend')
with bpy.data.libraries.load(F, link=False) as (src, dst):
    names = [n for n in src.objects if 'shrub' in n.lower() or 'azalea' in n.lower()]
    print('PROBE305 shrubbish names', len(names))
    for n in names: print('PROBE305 N', n)
    dst.objects = [n for n in names if 'tower bed' in n.lower()]
for o in dst.objects:
    if o is None: continue
    ic = o.instance_collection
    print('PROBE305 O', o.name, o.type, o.instance_type, ic.name if ic else None, tuple(round(v,2) for v in o.matrix_world.translation),
          tuple(round(v,2) for v in o.scale), o.parent.name if o.parent else None, [c.name for c in o.users_collection])
    if ic:
        print('PROBE305 IC', ic.name, tuple(ic.instance_offset), [(c.name, c.type, tuple(round(v,2) for v in c.matrix_world.translation), [m.type for m in c.modifiers]) for c in ic.all_objects])
