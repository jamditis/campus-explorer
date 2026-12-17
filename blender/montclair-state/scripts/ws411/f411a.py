# ws411 f411a (CHAIN for run411.sh): Codex P1 on PR #472. ws410 moved the Speech Building roof step faces onto inferred straight
# lines (fitted within the ~1 m scan wander) but left the object named 'Speech Building roof (LiDAR)'. Rename the object and its
# mesh to mark the step lines UNVERIFIED, and note it. The straight step parapet boxes f410c added to the scene-wide
# 'Roof_parapet' object are inferred too, so move them (unchanged) into their own object whose name says UNVERIFIED.
# The coping strips object already carries UNVERIFIED in its name; its mesh name (which repeated the roof name) is updated.
# No geometry change.
import bpy, math, bmesh
from mathutils import Vector
OLD='Speech Building roof (LiDAR)'; NEW='Speech Building roof (LiDAR, ws410 step lines UNVERIFIED)'
o=bpy.data.objects[OLD]; assert NEW not in bpy.data.objects
o.name=NEW
if o.data.users==1: o.data.name=NEW
o['mx_note_ws410']='ws410: step faces between the three roof levels moved onto straight lines (west u 16.5, north v 164.25, south v 146.9, east u 39.9) fitted to the coping and parapet pieces within the ~1 m scan wander; positions inferred, UNVERIFIED'
o['mx_note_ws411']='ws411: renamed to mark the ws410 inferred step lines UNVERIFIED (Codex P1 on PR #472)'
print('F411A renamed to',o.name,'mesh',o.data.name,flush=True)
c=bpy.data.objects['el coping strips Speech Building (generic, UNVERIFIED profile)']
if c.data.users==1: c.data.name='el_coping_Speech Building roof (ws410 lines UNVERIFIED)'
c['mx_note_ws410']='ws410: straight 0.36 m coping strips on the inferred step lines (width and positions UNVERIFIED)'
print('F411A coping mesh',c.data.name,flush=True)
# split the two f410c step parapet boxes out of Roof_parapet
A=math.radians(65.4-90); U=Vector((math.cos(A),math.sin(A),0)); V=Vector((-math.sin(A),math.cos(A),0))
p=bpy.data.objects['Roof_parapet']; me=p.data; assert me.users==1
mw=p.matrix_world.copy()
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
seen=set(); hits=[]
for v in bm.verts:
    if v.index in seen: continue
    st=[v]; comp=[]; seen.add(v.index)
    while st:
        a=st.pop(); comp.append(a)
        for e in a.link_edges:
            b=e.other_vert(a)
            if b.index not in seen: seen.add(b.index); st.append(b)
    if len(comp)!=8: continue
    W=[mw@c_.co for c_ in comp]; us=[w.dot(U) for w in W]; vs=[w.dot(V) for w in W]
    u0,u1=min(us),max(us)
    if (abs(u0-16.5)<0.02 and abs(u1-29.47)<0.05 and 146.5<min(vs)<148.5) or (abs(u0-39.9)<0.02 and abs(u1-40.27)<0.02):
        hits.append((comp,round(u0,2),round(u1,2),round(min(vs),2),round(max(vs),2)))
print('F411A parapet boxes',[h[1:] for h in hits],flush=True)
assert len(hits)==2, len(hits)
keep=set(v.index for h in hits for v in h[0])
bm.free()
q=p.copy(); q.data=me.copy(); q.name='WS410_Speech_step_parapets_UNVERIFIED'; q.data.name=q.name
for col in p.users_collection: col.objects.link(q)
for k in list(q.keys()):
    if k.startswith('mx_note'): del q[k]
q['mx_note_ws410']='ws410: straight step parapet boxes (south step u 16.5-29.47, east edge u 39.9-40.27) rebuilt on inferred step lines; positions UNVERIFIED'
q['mx_note_ws411']='ws411: moved out of Roof_parapet unchanged so the name can carry UNVERIFIED (Codex P1 on PR #472)'
for obj,inside in ((q,False),(p,True)):
    b=bmesh.new(); b.from_mesh(obj.data); b.verts.ensure_lookup_table()
    dl=[v for v in b.verts if (v.index in keep)==inside]
    bmesh.ops.delete(b,geom=dl,context='VERTS'); b.to_mesh(obj.data); b.free(); obj.data.update()
    print('F411A',obj.name,'verts',len(obj.data.vertices),'faces',len(obj.data.polygons),flush=True)
