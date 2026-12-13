import bpy
from mathutils import Vector
FILE='/workspace/nj-scenes/montclair-state/montclair_state_ws375a.blend'
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
with bpy.data.libraries.load(FILE) as (a,b):
    b.objects=[n for n in a.objects if n.startswith('WS368_CCIS') or n.startswith('WS365_CCIS') or n.startswith('WS370') or n.startswith('WS374_CCIS_high_block_E_roof')]
for o in b.objects:
    mw=o.matrix_world; pts=[uvz(mw@v.co) for v in o.data.vertices]
    print('OBJ',o.name,len(pts),'u %.2f..%.2f v %.2f..%.2f z %.2f..%.2f'%(min(p[0] for p in pts),max(p[0] for p in pts),min(p[1] for p in pts),max(p[1] for p in pts),min(p[2] for p in pts),max(p[2] for p in pts)),[m.name for m in o.data.materials])
    if o.name.startswith('WS368'):
        sel=sorted(set((round(p[0],2),round(p[1],2),round(p[2],2)) for p in pts if p[0]>2 and p[1]>48))
        for s in sel[:80]: print('  ',s)
