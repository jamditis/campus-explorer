# ws399 f399a: turn down the stain in the flat-roof shader. Roof_tile_or_membrane (39 objects) and its Kasser copy put a
# thresholded large-scale noise (Noise Texture.001 scale 0.11 -> Map Range.001 0.57..0.66) into Mix.005 as a brown-grey stain,
# x0.45 for the patch and x0.6 for a ring at its edge. The sharp threshold drew hard dark blotches across every flat roof
# (Life Hall, SCM, Morehead, Schmitt, Calcia, Speech; renders/test/20261214-1633). Weights down to 0.08 and a soft ramp
# (0.45..0.80) leave a faint weathering only. No University Hall object uses these materials (insp399a.out).
# Blender-only: the web export flattens these materials to one colour (Mix factors linked -> 0.5), so tiles do not change.
import bpy
W=float(__import__('os').environ.get('STAIN399','0.08'))
for mn in ('Roof_tile_or_membrane','Roof_tile_or_membrane__kasser_cg'):
    m=bpy.data.materials.get(mn)
    if m is None: print('F399A missing',mn,flush=True); continue
    nt=m.node_tree
    a=nt.nodes['Math.034']; b=nt.nodes['Math.029']; r=nt.nodes['Map Range.001']
    old=(a.inputs[1].default_value,b.inputs[0].default_value,r.inputs['From Min'].default_value,r.inputs['From Max'].default_value)
    # the constant sits in whichever input is unlinked
    for nd in (a,b):
        for i in nd.inputs[:2]:
            if not i.is_linked: i.default_value=W
    r.inputs['From Min'].default_value=0.45; r.inputs['From Max'].default_value=0.80
    print('F399A',mn,'old',[round(x,3) for x in old],'->',W,'ramp 0.45..0.80',flush=True)
