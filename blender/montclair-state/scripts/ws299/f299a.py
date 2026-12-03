# ws299a: straighten the SW edge of COLE_plaza_deck_bs (Kasser lower plaza) where it meets the berm lawn. The deck is a 0.5 m grid
# and its edge from (-199,-73.5) to (-195,-82) is a staircase of 0.5 x 1 m teeth, read as a sawtooth in the oblique (ws298 self-review).
# Cut the deck along the straight line through the staircase's inner corners, y = -73.5 - 2(x + 198.5), on faces with x < -194.5 and
# y > -82.2 only, and drop the part outside (SW). Every tooth loses its outer half-triangle; no gaps open. Then the f297b clamp
# (DTM 8 cm under the deck wherever it stands within 4 cm of it) over the edge box, and the poke report.
import bpy, bmesh
from mathutils import Vector
D=bpy.data.objects['COLE_plaza_deck_bs']; me=D.data; mw=D.matrix_world; mi=mw.inverted()
bm=bmesh.new(); bm.from_mesh(me)
sel=[f for f in bm.faces if (lambda c:(c.x<-194.5 and c.y>-82.2))(mw@f.calc_center_median())]
geom=list({v for f in sel for v in f.verts})+list({e for f in sel for e in f.edges})+sel
# plane in world: n.(p - p0) = 0, outside = SW side; world->object (deck has identity-like transform but do it properly)
p0=Vector((-198.5,-73.5,0)); n=Vector((2.0,1.0,0)).normalized()  # gradient of y + 2x: increases to NE (deck side)
po=mi@p0; no=(mi.to_3x3().transposed().inverted()@n).normalized() if False else (mw.to_3x3().transposed()@n).normalized()
nf=len(bm.faces)
bmesh.ops.bisect_plane(bm,geom=geom,plane_co=po,plane_no=no,dist=1e-4)  # split only; shared edges just gain a vertex
bm.faces.ensure_lookup_table()
out=[f for f in bm.faces if (lambda c:(c.x<-194.5 and c.y>-82.2 and (c.y+2*c.x)<-470.5-1e-4))(mw@f.calc_center_median())]
bmesh.ops.delete(bm,geom=out,context='FACES')
print('F299A removed',len(out),'outer pieces')
bm.to_mesh(me); me.update(); bm.free()
print('F299A deck faces',nf,'->',len(me.polygons))
src=open('/workspace/nj-scenes/montclair-state/scripts/ws297/f297b.py').read().replace('ws297b.blend','ws299a.blend').replace('F297B','F299A').replace('BOX=(-199,-175,-71.5,-60.6)','BOX=(-201,-192,-84,-71)')
assert 'BOX=(-201,-192,-84,-71)' in src
exec(compile(src,'f297b','exec'))
