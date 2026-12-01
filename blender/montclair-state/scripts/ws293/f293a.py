# ws293 f293a (merge208 CHAIN, base meshes): Cole Hall's north beds (#245).
# COLE_planting_beds_smooth_bu was three blobs about 20 m across (x -165..-78, y -78..-56), 130.4..134.9 m: traced from the
# 2020 ortho, which shows the north side as a construction site, mostly under the lawn and the building and poking up in
# lumps across the walks (Joe's shots 2-4). It goes. The beds from the post-2020 photos (Joe's aerial from the north-west;
# usgbc.org/projects/susan-cole-hall, day aerial): a planted bed along the east block's north facade with a pebble strip at
# the wall, and a strip bed along the west wing's north wall. Both are bands along the facade line both wings share
# (y = -0.2335 x - 100.72, fitted to 'Susan A. Cole Hall walls', 0.1 m), 0.6 m out from the wall (the pebble strip) to
# 6.6 m (east, x -99.5..-60.5) and 3.1 m (west, x -159.5..-134.5), their tops 6 cm over the lawn with a 10 cm edge face.
# Their depths and ends are read from the photos: UNVERIFIED. The beds beside the string-light walk east of the round
# plaza are not drawn (their outline is not readable from the photos). The meshes come from ws293/beds293.json, made
# from the published tiles' lawn heights (tools: lgn-ce247's beds293.mjs, kept with the session).
import bpy, json, os
TAG = 'F293A'; OB = bpy.data.objects
old = OB.get('COLE_planting_beds_smooth_bu')
print(TAG, 'old beds', bool(old), old and len(old.data.polygons), flush=True)
mat = bpy.data.materials['WS3_Mulch_bark_dark_brown']
coll = old.users_collection[0] if old else bpy.context.scene.collection
if old:
    # merge208 restores every modifier it switched off, by object name: the old bed's Solidify goes with it
    _OFF[:] = [(on, mn) for on, mn in _OFF if on != old.name]
    bpy.data.objects.remove(old, do_unlink=True)
beds = json.load(open(os.path.join(os.path.dirname(os.environ.get('INF', '')), 'scripts/ws293/beds293.json')))
for b in beds:
    me = bpy.data.meshes.new(f"WS293_Cole_north_bed_{b['name']}_UNVERIFIED")
    me.from_pydata([tuple(v) for v in b['V']], [], [tuple(f) for f in b['F']]); me.update()
    me.materials.append(mat)
    o = OB.new(me.name, me); coll.objects.link(o)
    print(TAG, o.name, len(me.vertices), 'verts', len(me.polygons), 'faces', b['area'], 'm2', flush=True)
