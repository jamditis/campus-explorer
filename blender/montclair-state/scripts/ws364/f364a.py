# ws364 f364a: CCIS LiDAR roof, far ridge north of the ws363 ring (photo 09 shows tile to the top of the slope north of the bay as well).
# Slope faces there carried a roofc vertex with alpha < 0.02 (ortho mask at the ridge), so the shader's alpha gate greyed a band below the ridge.
# Root cause (insp364a): OH_gate03 = roofc alpha < 0.02, interpolated per pixel from POINT-domain roofc; a single alpha-0 ridge vertex greys
# part of every slope face that touches it. Fix: slope faces (nz 0.6-0.97) of Roof_tile_or_membrane at v > 21.6, u >= -1 (the east/north slope
# running NW from the bay to the north hip) -> WS363_CCIS_roof_tile_ring (tile path only; identical to the old shading where the gate was 0).
# Flat top (nz > 0.97) keeps the membrane. Old indices in face attr ws364_mi_prev. UNVERIFIED: north extent beyond what photo 09 shows.
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
ro=bpy.data.objects['Center for Computing and Information Science roof (LiDAR)']; me=ro.data; mw=ro.matrix_world
names=[m.name if m else None for m in me.materials]
si=names.index('Roof_tile_or_membrane'); ri=names.index('WS363_CCIS_roof_tile_ring')
a=me.attributes['roofc']
if 'ws364_mi_prev' not in me.attributes: me.attributes.new('ws364_mi_prev','INT','FACE')
pa=me.attributes['ws364_mi_prev']; n=0; ng=0
for f in me.polygons:
    pa.data[f.index].value=f.material_index
    if f.material_index!=si: continue
    u,v,z=uvz(mw@f.center); nz=(mw.to_3x3()@f.normal).normalized().z
    if v>21.6 and u>=-1.0 and 0.6<nz<0.97:
        f.material_index=ri; n+=1; ng+=min(a.data[i].color[3] for i in f.vertices)<0.02
me.update()
print('F364A far-ridge slope faces set',n,'of which touched an alpha<0.02 vertex',ng)
