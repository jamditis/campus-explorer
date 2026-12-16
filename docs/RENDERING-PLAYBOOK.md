# Campus Explorer rendering playbook

Use this reference to turn a description such as “the sidewalk floats” into a specific modeling task. The goal is a recognizable campus that people can explore on ordinary hardware. A technique belongs in the viewer only when it solves an observed problem and passes a before/after check.

## Start with roads and sidewalks

Do not start with a new renderer or a campus-wide rebuild. Trace the visible defect to the road plan, the vertical profile, the material, the export, or the walking route. Fix the smallest complete segment, from one reliable tie-in to the next.

| What you see | Terms to use | What to inspect or change |
| --- | --- | --- |
| “The curb wiggles, veers, or looks jagged from above.” | Horizontal alignment, centerline, tangent, circular arc, stationing, lateral offset | Fit the plan from the ortho and photos. In the street generator, `s` is distance along the centerline and `t` is offset to its right. Derive both edges from the same frame instead of smoothing each edge separately. |
| “The sidewalk floats, dips, or disappears as I walk.” | Vertical profile, longitudinal grade, grade break, terrain seam, tie-in | Compare the exported walk surface with evaluated terrain and LiDAR heights. Sample the center and both edges. Match the adjoining end section, and check where the walker meets it. Do not hide a hole with a darker material. |
| “The road looks like one flat sheet.” | Corridor, typical cross section, crossfall, crown, curb reveal, verge, profile sweep | Check whether the photo actually shows a crown, gutter, curb and verge. Sweep the appropriate cross section along the fitted alignment where useful. Vary the section only where the evidence shows it changes. |
| “The corner or driveway looks pasted on.” | Junction union, curb return, driveway apron, curb cut, ramp landing, shared edge | Give the junction one pavement surface. Join the curb to the adjacent curb line, preserve tangent continuity where appropriate, and tie a driveway or ramp back to the actual sidewalk. Verify crossings and slope changes from eye level. |
| “The line paint or curb shimmers.” | Z-fighting, overlapping faces, antialiasing, mipmapping, projected or baked paint | Inspect for competing surfaces first. Use the existing pavement paint pipeline for road markings; don't put another mesh strip on top of the road. Compare in motion and at distance before changing antialiasing. |
| “The sidewalk looks right but the route cuts across the lawn.” | Routing graph, graph edge, nav snap, walkable surface, collision mesh | Compare the visible surface, the walker's ground sampling and the separate route graph. A mesh change alone does not update route topology. |

**Useful request:** “Make the sidewalk meet the curb ramp cleanly at this corner. Keep the real grade, remove the visible gap, and show the same walk before and after.” A shared Explorer link helps but is not required. The modeler can choose the matching technique.

## Use the pipeline already in the repository

The [scripted build guide](../blender/scripted/README.md) identifies which area owns each surface. The public street network uses [`network.py`](../blender/scripted/network.py) and [`network.json`](../blender/scripted/streets/network.json) for the Valley Road corridor and Normal Avenue junction. It lays out tangent runs and circular arcs, unions the pavement, fits curb returns, and places walks and paint in the same street frame. Its generated plan files are not the source. Other areas have their own plan files; identify the owner before moving a boundary or routing an edit through this generator. For terminology and authoring tools, see [FHWA's alignment discussion](https://www.fhwa.dot.gov/policy/23cpr/chap4.cfm) and [Blender 4.5 LTS: Curve to Mesh](https://docs.blender.org/manual/en/4.5/modeling/geometry_nodes/curve/operations/curve_to_mesh.html). A Blender profile sweep is an option for discrete meshes, not a reason to replace the existing generator.

Use campus photos first. Use the ortho for plan edges and LiDAR DTM for grades. Use OpenStreetMap as a starting point, not a curb survey. Mark inferred widths, heights, radii and slopes UNVERIFIED. A model view cannot establish accessibility compliance.

For an initial pass, inspect the Student Center plaza findings in [the existing terrain and pavement issue](https://github.com/jamditis/campus-explorer/issues/241) before picking a segment. Use the Valley Road and Normal Avenue junction as a comparison for the newer generator, not as proof that the entire road network is fixed. Keep the existing modeling ownership. Do not overwrite the main or north Blender files, hand-edit GLBs, or weaken tile and source guards.

### What counts as better

1. Capture a top-down view for alignment, an eye-level view at each tie-in, and a short walk through the defect. Use the same camera pose, date, light, quality and viewport for both builds. Include a phone/lite view and see whether walk mode follows the intended surface. Use [the repository screenshot tool](../tools/viewer-test/README.md).
2. Record the source evidence and a small set of measurable differences: edge offset, gap or overlap, height jump at the seam, and the change in exported triangles, draw calls and bytes where applicable. Keep modeled slope distinct from surveyed slope.
3. Check shadows and markings at a grazing angle and in motion. Compare the same device and quality tier for timing; a cloud software-renderer result does not establish mobile GPU performance. Keep the known-good default if an optional effect costs more than the visual gain.

## Pick the technique that fits the next problem

| If the problem is… | Start here | Avoid by default |
| --- | --- | --- |
| Forms look flat or float | Existing sun/sky lighting and shadow settings; fix mesh contact first; compare High GTAO with the normal tier | Always-on ambient occlusion, live GI or broad baked shadows that contradict the time-of-day sun |
| Brick, glass or concrete looks interchangeable | PBR base color, roughness, normal or bump scale, and sky-only reflection response; test one material group | Added geometry or a reflection pass for a problem that roughness, scale or tone can solve |
| Foliage shimmers or crowds the camera | Existing instancing, impostors and LOD; check the silhouette and alpha overdraw at eye level | More leaf cards, full-time wind or a density increase before measuring |
| The far campus looks harsh or foggy | Existing aerial perspective, exposure and value hierarchy; check landmarks at walking and overview scales | Cinematic fog, bloom, motion blur, or depth of field that obscures navigation |
| Walking or loading feels sluggish | Measure frame times, draw calls, tile bytes and first usable view. Reuse streaming, LOD, culling and adaptive resolution | Hardware ray tracing, path tracing, frame generation or an engine rewrite without a demonstrated need |

[Viewer architecture](VIEWER.md) describes the current features. [Roadmap](ROADMAP.md) tracks remaining work. [Integration rules](../AGENTS.md) cover the source, screenshots and review gates.
