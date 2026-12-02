# ws297c: smooth the crease S of the Kasser stair cheek wall (deck feather zone, x -191..-181, y -71.5..-66.8): 8 Laplacian passes on z only, deck object only; then rerun the f297b terrain clamp and save as ws297c.
import bpy, bmesh, os
D=bpy.data.objects['COLE_plaza_deck_bs']; mw=D.matrix_world; mi=mw.inverted()
bm=bmesh.new(); bm.from_mesh(D.data); bm.verts.ensure_lookup_table()
def ins(w): return -191<w.x<-181 and -71.5<w.y<-66.8
sel=[v for v in bm.verts if ins(mw@v.co)]
print('F297C smoothing verts',len(sel))
for it in range(8):
    new={}
    for v in sel:
        nb=[e.other_vert(v) for e in v.link_edges]
        if not nb: continue
        zs=[(mw@n.co).z for n in nb]; w=mw@v.co
        new[v]=0.5*w.z+0.5*sum(zs)/len(zs)
    for v,z in new.items():
        w=mw@v.co; w.z=z; v.co=mi@w
bm.to_mesh(D.data); D.data.update(); bm.free()
src=open('/workspace/nj-scenes/montclair-state/scripts/ws297/f297b.py').read().replace('ws297b.blend','ws297c.blend').replace('F297B','F297C')
exec(compile(src,'f297b','exec'))
