# ws292 f292b (merge208 CHAIN): the rest of the campus-wide Roof_coping over Calcia Hall goes: a ring at 148.87..148.95
# (and 149.0) over the north block, 1.5 m over Calcia's roof (147.37) with nothing under it (#246). Every Roof_coping
# face with its centre in Calcia's outline box (x -108.7..-74.8, y 141.8..220.9) above 148.0, the same box and level as
# blender/scripted/calciacoping's volume.
import bpy, bmesh
rc = bpy.data.objects['Roof_coping']; bm = bmesh.new(); bm.from_mesh(rc.data); mw = rc.matrix_world
def inbox(c): return -108.7 <= c.x <= -74.8 and 141.8 <= c.y <= 220.9 and c.z > 148.0
gone = [f for f in bm.faces if inbox(mw @ f.calc_center_median())]
zs = sorted({round((mw @ v.co).z, 2) for f in gone for v in f.verts})
bmesh.ops.delete(bm, geom=gone, context='FACES'); bm.to_mesh(rc.data); bm.free()
print('F292B Roof_coping faces gone', len(gone), 'z', zs, flush=True)
