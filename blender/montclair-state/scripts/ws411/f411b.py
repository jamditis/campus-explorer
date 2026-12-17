# ws411 f411b (CHAIN): Speech Building roof step walls. After ws410 made the steps vertical, each step wall is a patchwork of
# scan triangles: some carry the stucco wall material, others the roof membrane (its seam stripes run down the wall) or the
# eave materials, each with its own UVs, so from above and from the roofs the walls read as a quilt of light and striped
# triangles. Fix: every near-vertical face on the four step lines takes Wall_stucco_mission (the mesh has no UV map; the
# materials use generated/object coordinates, so only the material changes). No vertex moves.
import bpy, math, bmesh
from mathutils import Vector
o=bpy.data.objects['Speech Building roof (LiDAR, ws410 step lines UNVERIFIED)']; me=o.data; assert me.users==1
A=math.radians(65.4-90); U=Vector((math.cos(A),math.sin(A),0)); V=Vector((-math.sin(A),math.cos(A),0))
mw=o.matrix_world
bm=bmesh.new(); bm.from_mesh(me); uvl=bm.loops.layers.uv.active
MI=[m.name for m in me.materials].index('Wall_stucco_mission')
# stucco density: UV length per metre on existing stucco faces that are not on the step lines
def cls(f):
    if abs(f.normal.z)>=0.3: return None
    c=mw@f.calc_center_median(); u,v=c.dot(U),c.dot(V)
    return 'W' if abs(u-16.5)<0.6 else 'E' if abs(u-39.9)<0.35 else 'N' if abs(v-164.25)<0.6 else 'S' if abs(v-146.9)<0.6 else None
rat=[]
print('F411B uv layer',uvl,flush=True)
for f in (bm.faces if uvl is not None else []):
    if f.material_index==MI and cls(f) is None and abs(f.normal.z)<0.3:
        for l in f.loops:
            l2=l.link_loop_next; dw=(l2.vert.co-l.vert.co).length; du=(l2[uvl].uv-l[uvl].uv).length
            if dw>0.3: rat.append(du/dw)
rat.sort(); k=rat[len(rat)//2] if rat else 0.25
print('F411B stucco uv per m median %.4f from %d edges'%(k,len(rat)),flush=True)
from collections import Counter
n=Counter(); before=Counter()
for f in bm.faces:
    c=cls(f)
    if not c: continue
    before[(c,f.material_index)]+=1
    f.material_index=MI; f.smooth=False
    if uvl is not None:
        for l in f.loops:
            p=mw@l.vert.co
            h=p.dot(V) if c in 'WE' else p.dot(U)
            l[uvl].uv=(h*k, p.z*k)
    n[c]+=1
bm.to_mesh(me); bm.free(); me.update()
print('F411B before',dict(before),flush=True)
print('F411B restyled',dict(n),flush=True)
o['mx_note_ws411b']='ws411: step wall faces all set to Wall_stucco_mission with planar UVs (material of the step walls UNVERIFIED, matched to the building walls)'
