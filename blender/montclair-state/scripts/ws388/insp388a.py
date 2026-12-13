# ws388 insp388a (read-only): what sits along the CCIS high block east eave (wall u ~17.25, fascia outer face u ~18.10) and just
# outside it (u up to 18.8), z 152.5..158, to plan deepening the east eave like the north (~1.1 m) and west eaves.
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
for ob in bpy.data.objects:
    if ob.type!='MESH' or 'University' in ob.name: continue
    mw=ob.matrix_world; me=ob.data
    if len(me.vertices)>400000: continue
    hits=[]
    for vt in me.vertices:
        p=mw@vt.co
        if not (152.0<p.z<158.5): continue
        u,v,z=uvz(p)
        if 17.0<u<18.8 and 19.0<v<59.0: hits.append((u,v,z))
    if not hits: continue
    out=[h for h in hits if h[0]>17.85]
    print('INSP388A %s n %d u %.2f..%.2f v %.2f..%.2f z %.2f..%.2f | u>17.85: %d%s'%(ob.name[:60],len(hits),min(h[0] for h in hits),max(h[0] for h in hits),
          min(h[1] for h in hits),max(h[1] for h in hits),min(h[2] for h in hits),max(h[2] for h in hits),len(out),
          (' u %.2f..%.2f v %.2f..%.2f z %.2f..%.2f'%(min(h[0] for h in out),max(h[0] for h in out),min(h[1] for h in out),max(h[1] for h in out),min(h[2] for h in out),max(h[2] for h in out)) if out else '')),flush=True)
    # distinct u values of outer verts
    if out:
        from collections import Counter
        c=Counter(round(h[0],2) for h in out); print('INSP388A   outer u values',sorted(c.items())[:20],flush=True)
