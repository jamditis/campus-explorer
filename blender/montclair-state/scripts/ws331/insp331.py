import bpy, math
from mathutils import Vector
from bpy.app.handlers import persistent
@persistent
def _off(*a):
    for o in bpy.data.objects:
        for m in o.modifiers: m.show_viewport=False
bpy.app.handlers.load_post.append(_off)
bpy.ops.wm.open_mainfile(filepath='/workspace/nj-scenes/montclair-state/montclair_state.blend')
C=[(-52.9,69.5),(153.4,237.6),(153.9,238.5),(153.3,236.2),(153.4,235.6),(153.4,234.6),(-178.7,-152.7),(-75.8,-171.9),(-76.3,-236.4),(7.4,135.6),(-164.3,-239.7),(55.6,69.4),(112.4,153.6),(-8.8,183.5),(97.5,448.5),(-81.6,75.4)]
trees=[]
for o in bpy.data.objects:
    nm=o.name+' '+(o.data.name if o.data else '')+' '+(o.instance_collection.name if o.instance_collection else '')
    if 'Tree' in nm or 'tree' in nm:
        t=o.matrix_world.translation
        for (x,y) in C:
            if math.hypot(t.x-x,t.y-y)<3.5:
                bb=[o.matrix_world@Vector(c) for c in o.bound_box]
                print('TREE cand=(%.1f,%.1f) %s | data=%s inst=%s loc=(%.2f,%.2f,%.2f) bbz[%.1f,%.1f] bbx[%.1f,%.1f] bby[%.1f,%.1f] hide=%d type=%s coll=%s par=%s'%(x,y,o.name,o.data.name if o.data else None,o.instance_collection.name if o.instance_collection else None,t.x,t.y,t.z,min(p.z for p in bb),max(p.z for p in bb),min(p.x for p in bb),max(p.x for p in bb),min(p.y for p in bb),max(p.y for p in bb),o.hide_render,o.type,[c.name for c in o.users_collection][:2],o.parent.name if o.parent else None),flush=True)
# nearby non-tree meshes per candidate (bbox within 3 m, size<120)
for (x,y) in C:
    for o in bpy.data.objects:
        if o.type!='MESH' or not o.data.vertices or 'Tree' in o.name or 'grass' in o.name.lower(): continue
        bb=[o.matrix_world@Vector(c) for c in o.bound_box]; xs=[p.x for p in bb]; ys=[p.y for p in bb]; zs=[p.z for p in bb]
        if max(xs)-min(xs)>150 or max(ys)-min(ys)>150: continue
        if min(xs)-3<=x<=max(xs)+3 and min(ys)-3<=y<=max(ys)+3 and max(zs)-min(zs)>2.5:
            print('NEAR cand=(%.1f,%.1f) %-55s x[%.1f,%.1f] y[%.1f,%.1f] z[%.1f,%.1f] hide=%d'%(x,y,o.name,min(xs),max(xs),min(ys),max(ys),min(zs),max(zs),o.hide_render),flush=True)
