# ws294 f294a (merge208 CHAIN, base meshes): the Red Hawk Deck's ground level by the south-west driveway (#257).
# Joe (Nov 30, relayed by the coordinator; https://github.com/jamditis/campus-explorer/issues/257#issuecomment-7299058821):
# keep the east entrance and add the west one. The west driveway is already there: OSM way 287540418
# (service=driveway) from College Avenue at (-328.2, -37.4) to the deck's outline corner (-320.6, -29.0), drawn by the
# scripted west area as W_road_RHD_drive. It runs at grade into the ground level: the slab eu_rhd_ground_slab at 121.5,
# with the ground outside at 121.1..121.7. The ground level is open bays between columns (no glass). It still did not
# read as an entrance: the DTM lawn WS68_RHD_ground_northDTM runs on inside the deck and, as the ground rises to the
# north, stands up to about 1.5 m over the floor, so the bays showed grass hills. Every WS68 face whose centre lies
# under the ground slab (a vertical line through it meets the slab) goes; the floor, columns and ceiling are as they were.
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
TAG = 'F294A'; OB = bpy.data.objects
slab = OB['eu_rhd_ground_slab']
sbm = bmesh.new(); sbm.from_mesh(slab.data); sbm.transform(slab.matrix_world); tree = BVHTree.FromBMesh(sbm)
g = next(o for o in OB if o.name.startswith('WS68_RHD_ground_northDTM'))
bm = bmesh.new(); bm.from_mesh(g.data); mw = g.matrix_world
gone, zs = [], []
for f in bm.faces:
    c = mw @ f.calc_center_median()
    loc, *_ = tree.ray_cast(Vector((c.x, c.y, 200.0)), Vector((0, 0, -1)), 400.0)
    if loc is not None:
        gone.append(f); zs.append(c.z - loc.z)
zs.sort()
print(TAG, g.name[:40], 'faces', len(bm.faces), 'under the slab', len(gone),
      'over the slab by: median %.2f, max %.2f m, %d faces over it' % (zs[len(zs) // 2], zs[-1], sum(1 for z in zs if z > 0)) if zs else '', flush=True)
bmesh.ops.delete(bm, geom=gone, context='FACES'); bm.to_mesh(g.data); bm.free(); sbm.free()
