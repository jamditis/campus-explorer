# ws299d: the white sawtooth along the SW edge of the Kasser lower plaza is WS40_Cole_deck_cut_fascia_concrete_UNVERIFIED, a 0.3 m vertical
# fascia that followed the deck's old 0.5 x 1 m staircase outline (ray-cast probe299f). After f299a straightened the deck edge to
# y = -73.5 - 2(x + 198.5), the staircase fascia faces (centroid x < -194.5, y < -72.5) are replaced by one straight fascia along the new
# edge from (-199,-72.5) to (-194.5,-81.5) and down to (-194.5,-82). Top: the old fascia tops, interpolated along the line (it stays the
# retaining edge to the higher College Ave verge); bottom: deck z at the edge - 5 cm. Same material.
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
F=bpy.data.objects['WS40_Cole_deck_cut_fascia_concrete_UNVERIFIED']; fm=F.matrix_world; fi=fm.inverted(); me=F.data
D=bpy.data.objects['COLE_plaza_deck_bs']; dg=bpy.context.evaluated_depsgraph_get(); bv=BVHTree.FromObject(D,dg); dm=D.matrix_world; di=dm.inverted()
def dz(x,y):
    h=bv.ray_cast(di@Vector((x,y,200)),Vector((0,0,-1))); return (dm@h[0]).z if h[0] else None
bm=bmesh.new(); bm.from_mesh(me)
dead=[f for f in bm.faces if (lambda c:c.x<-194.5 and c.y<-72.5)(fm@f.calc_center_median())]
U=Vector((4.5,-9.0,0)).normalized(); A=Vector((-199.0,-72.5,0)); L=Vector((4.5,-9.0,0)).length
tops=sorted({(round((fm@v.co-A).to_2d().dot(U.to_2d()),3),(fm@v.co).z) for f in dead for v in f.verts if (fm@v.co).z>=max((fm@w.co).z for w in f.verts)-1e-3})
print('F299D dead faces',len(dead),'top samples',len(tops))
bmesh.ops.delete(bm,geom=dead,context='FACES')
def topz(s):
    if s<=tops[0][0]: return tops[0][1]
    for (s0,z0),(s1,z1) in zip(tops,tops[1:]):
        if s0<=s<=s1: return z0+(z1-z0)*((s-s0)/(s1-s0) if s1>s0 else 0)
    return tops[-1][1]
N=Vector((2,1,0)).normalized()  # inward (deck side)
pts=[A+U*(L*i/18) for i in range(19)]+[Vector((-194.5,-82.0,0))]
mat=0
ring=[]
for i,p in enumerate(pts):
    s=(p-A).to_2d().dot(U.to_2d()); q=p+N*0.06 if i<19 else p+Vector((0.06,0,0))
    d=dz(q.x,q.y) or dz(q.x+0.1,q.y+0.1); t=max(topz(min(s,L)),d+0.02); b=d-0.05
    ring.append((bm.verts.new(fi@Vector((p.x,p.y,t))),bm.verts.new(fi@Vector((p.x,p.y,b)))))
for (t0,b0),(t1,b1) in zip(ring,ring[1:]):
    f=bm.faces.new((t0,t1,b1,b0)); f.material_index=mat
bm.normal_update(); bm.to_mesh(me); me.update(); bm.free()
print('F299D new fascia quads',len(ring)-1,'tops %.2f..%.2f'%(min(tops)[1] if False else min(z for _,z in tops),max(z for _,z in tops)))
bpy.ops.wm.save_as_mainfile(filepath='/workspace/nj-scenes/montclair-state/montclair_state_ws299d.blend', compress=True, copy=True); print('F299D SAVED')
