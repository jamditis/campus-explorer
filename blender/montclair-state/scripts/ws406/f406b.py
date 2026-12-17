# ws406 f406b (CHAIN for run406.sh): School of Communication and Media south face. One long soffit face (index 10 in ws405c) ran
# diagonally 32 m across the south wall from the main eave (z 146.5, x -12) down to the lower east wing's eave (z 143.1, x 19): a
# dark sloping band across the stucco from every southern view. Remove soffit faces that slope more than 1.0 m over more than 8 m
# in plan (only that one on SCM). Same test printed (not changed) for every other "eave soffit" object, for the record.
import bpy, bmesh
def slivers(o):
    me=o.data; M=o.matrix_world; out=[]
    for p in me.polygons:
        P=[M@me.vertices[i].co for i in p.vertices]
        zs=[q.z for q in P]; L=max((a-b).to_2d().length for a in P for b in P)
        if max(zs)-min(zs)>1.0 and L>8.0: out.append((p.index,round(min(zs),2),round(max(zs),2),round(L,1)))
    return out
for o in bpy.data.objects:
    if o.type=='MESH' and 'eave soffit' in o.name and not o.name.startswith(('School of Communication','University Hall')):
        s=slivers(o)
        if s: print('F406 other (not changed)',o.name[:50],s[:6],flush=True)
o=[x for x in bpy.data.objects if x.name.startswith('School of Communication and Media eave soffit')][0]
assert o.data.users==1
s=slivers(o); print('F406 SCM soffit slivers',s,flush=True)
bm=bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
ids={i for i,*_ in s}
bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.index in ids],context='FACES')
bm.to_mesh(o.data); bm.free(); o.data.update()
o['mx_note_ws406']='ws406: diagonal soffit sliver across the south wall removed'
print('F406 SCM done faces',len(o.data.polygons),flush=True)
