# Step 3 (one Blender process per chunk): append the chunk's objects from the main .blend,
# keep modifiers (except skirt_under*), flatten materials to web-safe PBR (flat average colours;
# only CC0 ambientCG / our own authored textures kept, NEVER ortho/aerial/photo images),
# thin tree leaf cards, export GLB.  env: FILE CHUNK OUT
import json
import os
import random
import re
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

W = os.environ.get("WORK", "/workspace/nj-scenes/web/build/main") + "/"
FILE = os.environ.get("FILE", "/workspace/nj-scenes/montclair-state/montclair_state.blend")
CH = os.environ["CHUNK"]
OUT = os.environ["OUT"]
names = json.load(open(W + "chunks.json"))[CH]["objects"]
bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(FILE) as (a, b):
    have = set(a.objects)
    b.objects = [n for n in names if n in have]
objs = list(b.objects)
# Objects the main file links from other .blend files (Sprague Library and Café Diem live in
# north/sprague_cafe_src.blend) are not local to FILE: append them from their own library.
# objects.json records each object's library; LIBS (colon-separated) is the fallback for older plans.
meta = json.load(open(W + "objects.json")) if os.path.exists(W + "objects.json") else {}
missing = [n for n in names if n not in have]
libs = {}
for n in missing:
    lib = (meta.get(n) or {}).get("lib")
    for p in [lib] if lib else [x for x in os.environ.get("LIBS", "").split(":") if x]:
        libs.setdefault(p, []).append(n)
got = set()
for p, want in libs.items():
    if not os.path.exists(p):
        print("WEB missing library", p, flush=True)
        continue
    with bpy.data.libraries.load(p) as (a, b):
        b.objects = [n for n in want if n in set(a.objects) and n not in got]
    for o in b.objects:
        if o is not None:
            got.add(o.name)
            objs.append(o)
print("WEB from libraries", len(got), "still missing", len(set(missing) - got), flush=True)
sc = bpy.context.scene
for o in objs:
    if o is None:
        continue
    sc.collection.objects.link(o)
    for m in o.modifiers:
        # skirt_under GN pushes the far-field skirt below the campus terrain: keep it for the
        # dedicated 'skirt' chunk, drop it elsewhere (memory)
        if "skirt" in m.name.lower() and m.type == "NODES" and CH != "skirt":
            m.show_render = m.show_viewport = False
        else:
            m.show_viewport = m.show_render
    # The skirt's skirt_under patches each subdivide the whole skirt again: 5.3 M of its 7.0 M
    # triangles have an edge shorter than the 16-bit position step over its 4 km box (about 6 cm)
    # and collapse to zero area once optimize quantizes them. Weld at that step, after the patches
    # and before the web decimation below. SKIRT_WELD=0 leaves it out.
    if CH == "skirt" and o.type == "MESH" and os.environ.get("SKIRT_WELD", "1") != "0":
        dims = o.dimensions
        weld = o.modifiers.new("web_weld_quant_step", "WELD")
        weld.merge_threshold = max(dims.x, dims.y, dims.z) / 65535
        print("WEB skirt weld", o.name, round(weld.merge_threshold, 4), "m", flush=True)
print("WEB appended", len(objs), flush=True)

# ---------- unified campus: trim a merged scene's terrain where the main scene has ground ----------
# Main's ground meshes (exact faces, not boxes) are rasterised at 1 m. North terrain faces well inside
# main's ground are deleted; faces in a 2 m band along main's edge are kept but lowered 12 cm so they
# tuck under main's edge: no cracks to the far-field skirt and no z-fighting.
CLIP = W + "clip.json"
MAIN_FILE = os.environ.get("MAIN_FILE", "")
if os.environ.get("MERGE_WITH") and os.path.exists(CLIP):
    import math

    cj = json.load(open(CLIP))
    TRIM = re.compile(r"terrain|apron", re.I)
    targets = [o for o in sc.objects if o.type == "MESH" and TRIM.search(o.name)]
    if targets and MAIN_FILE and os.path.exists(MAIN_FILE):
        corners = [o.matrix_world @ Vector(c) for o in targets for c in o.bound_box]
        lo = [min(p.x for p in corners) - 3, min(p.y for p in corners) - 3]
        hi = [max(p.x for p in corners) + 3, max(p.y for p in corners) + 3]
        want = [
            n
            for n, (x0, x1, y0, y1) in cj["ground"].items()
            if x1 > lo[0] and x0 < hi[0] and y1 > lo[1] and y0 < hi[1]
        ]
        with bpy.data.libraries.load(MAIN_FILE) as (a, b):
            have = set(a.objects)
            b.objects = [n for n in want if n in have]
        cov = set()
        dg = bpy.context.evaluated_depsgraph_get()
        tmp = bpy.data.collections.new("main_ground_tmp")
        sc.collection.children.link(tmp)
        for g in b.objects:
            if g is None:
                continue
            tmp.objects.link(g)
        dg.update()
        for g in list(tmp.objects):
            me = bpy.data.meshes.new_from_object(g.evaluated_get(dg))
            mw = g.matrix_world
            vs = [mw @ v.co for v in me.vertices]
            me.calc_loop_triangles()
            for t in me.loop_triangles:
                a0, a1, a2 = (vs[i] for i in t.vertices)
                x0 = math.floor(min(a0.x, a1.x, a2.x))
                x1 = math.floor(max(a0.x, a1.x, a2.x))
                y0 = math.floor(min(a0.y, a1.y, a2.y))
                y1 = math.floor(max(a0.y, a1.y, a2.y))
                if x1 < lo[0] or x0 > hi[0] or y1 < lo[1] or y0 > hi[1]:
                    continue
                den = (a1.y - a2.y) * (a0.x - a2.x) + (a2.x - a1.x) * (a0.y - a2.y)
                if abs(den) < 1e-9:
                    continue
                for i in range(x0, x1 + 1):
                    for j in range(y0, y1 + 1):
                        px, py = i + 0.5, j + 0.5
                        l1 = ((a1.y - a2.y) * (px - a2.x) + (a2.x - a1.x) * (py - a2.y)) / den
                        l2 = ((a2.y - a0.y) * (px - a2.x) + (a0.x - a2.x) * (py - a2.y)) / den
                        if l1 >= -0.02 and l2 >= -0.02 and 1 - l1 - l2 >= -0.02:
                            cov.add((i, j))
            bpy.data.meshes.remove(me)
            bpy.data.objects.remove(g)
        bpy.data.collections.remove(tmp)
        # interior = covered with every cell within 2 m covered too
        inner = {
            c
            for c in cov
            if all((c[0] + di, c[1] + dj) in cov for di in range(-2, 3) for dj in range(-2, 3))
        }
        print(
            "WEB main ground cells",
            len(cov),
            "interior",
            len(inner),
            "from",
            len(want),
            "objects",
            flush=True,
        )
        for o in targets:
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
            bm = bmesh.new()
            bm.from_mesh(me)
            mw = o.matrix_world
            imw = mw.inverted()
            kill, band = [], set()
            for f in bm.faces:
                c = mw @ f.calc_center_median()
                k = (math.floor(c.x), math.floor(c.y))
                if k in inner:
                    kill.append(f)
                elif k in cov:
                    band.update(f.verts)
            bmesh.ops.delete(bm, geom=kill, context="FACES")
            drop = imw.to_3x3() @ Vector((0, 0, -0.12))
            for v in band:
                if v.is_valid:
                    v.co += drop
            bm.to_mesh(me)
            bm.free()
            o.modifiers.clear()
            o.data = me
            print(
                "WEB trimmed",
                o.name,
                "faces removed",
                len(kill),
                "tucked verts",
                len(band),
                "left",
                len(me.polygons),
                flush=True,
            )
    elif targets:
        print("WEB WARNING: no MAIN_FILE; terrain not trimmed", flush=True)

# ---------- materials ----------
# CC0 ambientCG sets, the two authored leaf sets, and the paint sheets drawn by blender/scripted/paint.py
ALLOW = re.compile(
    r"(^|/)([A-Z][A-Za-z]+\d{3}[A-Z]?_\dK-(JPG|PNG)_(Color|Opacity)\.(jpg|png))$|SweetgumStar_(Color|Opacity)|TulipPoplar_(Color|Opacity)"
    r"|(^|/)authored_[A-Za-z0-9_]+\.png$"
)
DENY = re.compile(
    r"ortho|naip|aerial|photo|joe|skirt|ground_classes|paving_mask|walk_panel_tone|_far|mask|\.exr",
    re.I,
)
cache_p = W + "img_avg.json"
AV = json.load(open(cache_p)) if os.path.exists(cache_p) else {}


def img_ok(im):
    p = bpy.path.abspath(im.filepath, library=im.library)
    return bool(ALLOW.search(p)) and not DENY.search(p)


def img_avg(im):
    k = im.name_full + "|" + im.filepath
    if k not in AV:
        try:
            px = np.array(im.pixels[:], dtype=np.float32).reshape(-1, im.channels)
            AV[k] = [float(x) for x in px[::7, :3].mean(0)] + [1.0]
        except Exception:
            AV[k] = [0.5, 0.5, 0.5, 1]
    return AV[k]


def lerp(a, b, t):
    return [a[i] * (1 - t) + b[i] * t for i in range(4)]


def ramp_mean(ramp):
    # a Color Ramp's mean colour over a uniform factor in 0..1 (#288): the first stop's colour below it, the last one's
    # above it, and between two stops their mean (linear and the smooth modes) or the left one (constant), each weighted
    # by its span. The plain mean of the stops gave a short span at the end as much weight as a long one.
    e = sorted(ramp.elements, key=lambda x: x.position)
    if not e:
        return [0.5, 0.5, 0.5, 1]
    step = ramp.interpolation == "CONSTANT"
    acc = [e[0].color[i] * e[0].position + e[-1].color[i] * (1 - e[-1].position) for i in range(4)]
    for a, b in zip(e, e[1:], strict=False):
        w = b.position - a.position
        for i in range(4):
            acc[i] += w * (a.color[i] if step else (a.color[i] + b.color[i]) / 2)
    return acc


# world-XY paint tiles (wsNNN_mask_tile_*, and the W72 lot's wsNNN_<place>_paint_tile_* / wsNNN_<place>_hatch_<colour>_tile*,
# ws269 and ws274, #326): paint.py turns them into the viewer's paint layers (look.js), so the colour of the surface
# under the paint is the material's colour without them
PAINT_RX = re.compile(r"(ws\d+[a-z]?)_(?:mask|[a-z0-9]+_(?:paint|hatch_[a-z]+))_tile")


def paint_mask(sock, dep=0):
    # True when a paint tile feeds this socket (a Mix factor that lays the paint over the asphalt)
    if dep > 12 or not sock.is_linked:
        return False
    n = sock.links[0].from_node
    if n.type == "TEX_IMAGE" and n.image:
        return bool(PAINT_RX.search(n.image.name + " " + os.path.basename(n.image.filepath)))
    return any(paint_mask(i, dep + 1) for i in n.inputs if i.enabled)


def sock_col(s, dep=0):
    if s is None:
        return [0.5, 0.5, 0.5, 1]
    if not s.is_linked:
        v = getattr(s, "default_value", None)
        try:
            v = list(v)
            return (v + [1] * 4)[:4] if len(v) >= 3 else [v[0]] * 3 + [1]
        except TypeError:
            return [float(v)] * 3 + [1] if v is not None else [0.5] * 3 + [1]
    if dep > 14:
        return [0.5, 0.5, 0.5, 1]
    l = s.links[0]
    n = l.from_node
    fs = l.from_socket
    t = n.type
    if t == "RGB":
        return list(n.outputs[0].default_value)
    if t == "VALUE":
        return [n.outputs[0].default_value] * 3 + [1]
    if t == "TEX_IMAGE" and n.image:
        return img_avg(n.image)
    if t == "VALTORGB":
        return ramp_mean(n.color_ramp)
    if t in ("MIX", "MIX_RGB"):
        if t == "MIX":
            ins = [i for i in n.inputs if i.enabled]
            fac = ins[0]
            A = ins[1]
            B = ins[2]
        else:
            fac = n.inputs[0]
            A = n.inputs[1]
            B = n.inputs[2]
        f = (
            0.0  # the paint is drawn by the viewer's paint layer: the surface keeps the colour under it
            if fac.is_linked and paint_mask(fac)
            else 0.5
            if fac.is_linked
            else float(
                fac.default_value
                if not hasattr(fac.default_value, "__len__")
                else fac.default_value[0]
            )
        )
        return lerp(sock_col(A, dep + 1), sock_col(B, dep + 1), max(0, min(1, f)))
    if t in (
        "HUE_SAT",
        "BRIGHTCONTRAST",
        "GAMMA",
        "INVERT",
        "CURVE_RGB",
        "SEPARATE_COLOR",
        "MAP_RANGE",
        "CLAMP",
        "REROUTE",
        "MATH",
        "VECT_MATH",
    ):
        for i in n.inputs:
            if i.type in ("RGBA", "VALUE", "VECTOR") and (i.is_linked or i.type == "RGBA"):
                return sock_col(i, dep + 1)
    if t == "GROUP" and n.node_tree:
        go = [x for x in n.node_tree.nodes if x.type == "GROUP_OUTPUT"]
        if go:
            gi = go[0].inputs.get(fs.name)
            if gi and gi.is_linked:
                ln = gi.links[0]
                if ln.from_node.type == "GROUP_INPUT":
                    return sock_col(n.inputs.get(ln.from_socket.name), dep + 1)
                return sock_col(gi, dep + 1)
            if gi:
                return sock_col(gi, dep + 1)
    if t == "GROUP_INPUT":
        return [0.5, 0.5, 0.5, 1]
    if t in ("BSDF_PRINCIPLED", "BSDF_DIFFUSE", "EMISSION"):
        return sock_col(n.inputs[0], dep + 1)
    # textures / attributes: average of their colour inputs if any, else mid grey
    cols = [sock_col(i, dep + 1) for i in n.inputs if i.type == "RGBA"]
    if cols:
        return [sum(c[i] for c in cols) / len(cols) for i in range(4)]
    return [0.45, 0.45, 0.45, 1]


def find_bsdf(nt, dep=0):
    out = [n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output] or [
        n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"
    ]
    if not out or not out[0].inputs["Surface"].is_linked:
        return None
    return bsdf_from(out[0].inputs["Surface"].links[0].from_node)


def bsdf_from(n):
    for _ in range(10):
        if n.type in (
            "BSDF_PRINCIPLED",
            "BSDF_DIFFUSE",
            "EMISSION",
            "BSDF_GLASS",
            "BSDF_TRANSPARENT",
            "BSDF_TRANSLUCENT",
        ):
            return n
        if n.type in ("MIX_SHADER", "ADD_SHADER"):
            ins = [i for i in n.inputs if i.type == "SHADER" and i.is_linked]
            if not ins:
                return None
            n = ins[0].links[0].from_node
            continue
        if n.type == "GROUP" and n.node_tree:
            r = [
                x
                for x in n.node_tree.nodes
                if x.type in ("BSDF_PRINCIPLED", "BSDF_DIFFUSE", "EMISSION")
            ]
            return r[0] if r else None
        return None
    return None


def uv_image(sock):
    # an allowed image texture fed directly (via UV map / no vector) into this socket
    if not sock or not sock.is_linked:
        return None
    n = sock.links[0].from_node
    if n.type == "TEX_IMAGE" and n.image and img_ok(n.image):
        v = n.inputs["Vector"]
        if not v.is_linked:
            return n.image
        f = v.links[0].from_node
        if f.type == "UVMAP" or (f.type == "TEX_COORD" and v.links[0].from_socket.name == "UV"):
            return n.image
        if f.type == "MAPPING" and f.inputs["Vector"].is_linked:
            g = f.inputs["Vector"].links[0]
            if g.from_node.type == "UVMAP" or (
                g.from_node.type == "TEX_COORD" and g.from_socket.name == "UV"
            ):
                return n.image
    return None


# A Principled Alpha linked to anything but an image is a procedural mask, and glTF cannot carry one (#272). Two kinds:
# - a cutout: the mask ends in a hard comparison (Math Greater Than, Less Than, Compare, Round, ...), or a Minimum,
#   Maximum or Multiply of such. Blinds lowered by an Object Info switch, chain-link mesh, the Cafe Diem leaf cards.
#   It stays solid: the part is there, only its holes are lost.
# - every other mask is soft (noise or an attribute through Map Range, Power, Multiply): a decal's stain, drip, worn
#   or soft edge. It exports at its base colour, see-through at DECAL_ALPHA (about a soft mask's mean cover), in
#   category "decal".
# The rule reads the node tree, not the name, so a mask added later is covered; an unknown mask counts as soft.
# It takes effect at each tile's next export: the committed tiles are not regenerated with this rule (the #272 PR
# changes the exporter only, coordinator's choice). The detail levels leave decals out (level_look.mjs).
HARD = {"GREATER_THAN", "LESS_THAN", "COMPARE", "ROUND", "FLOOR", "CEIL", "TRUNC", "SIGN"}
JOIN = {"MINIMUM", "MAXIMUM", "MULTIPLY"}
DECAL_ALPHA = 0.3


def cutout_mask(sock, dep=0):
    # is this socket's value 0 or 1 everywhere: a comparison, or a min/max/product of comparisons and 0/1 constants?
    if not sock.is_linked:
        return getattr(sock, "default_value", 0.5) in (0.0, 1.0)
    if dep > 24:
        return False
    n = sock.links[0].from_node
    if n.type == "REROUTE":
        return cutout_mask(n.inputs[0], dep + 1)
    if n.type != "MATH":
        return False
    if n.operation in HARD:
        return True
    return n.operation in JOIN and all(cutout_mask(i, dep + 1) for i in n.inputs[:2])


# A procedural mask that reads only the mesh UVs (UV Map or Texture Coordinate UV, through math, ramps and procedural
# textures) has the same value at a UV on every object, so it is baked once to an opacity image (#286): the white
# pines' needle cards (a Wave Texture on the card UVs, cut through a Mix Shader with a Transparent BSDF), the Cafe Diem
# leaf cards, UV-mapped drip stains. Cycles bakes the mask as emission on a stand-in plane laid out in UV space. A
# nearly binary result exports as a cutout (MASK); a soft one as a decal with that image as its alpha. A mask that
# reads object or geometry data (Object Info, Generated or Object coordinates, attributes) keeps the rule above. The
# bake covers the UV range the material's meshes use (uv_box), so a mask tiled past 0..1 keeps its period. A baked
# cutout that is not foliage carries the extra `cutout`: the viewer keeps it solid.
PROC_TEX = {
    "TEX_NOISE",
    "TEX_VORONOI",
    "TEX_MUSGRAVE",
    "TEX_WAVE",
    "TEX_GRADIENT",
    "TEX_MAGIC",
    "TEX_WHITE_NOISE",
    "TEX_BRICK",
    "TEX_CHECKER",
}
UV_SAFE = PROC_TEX | {
    "MATH",
    "VECT_MATH",
    "MAP_RANGE",
    "CLAMP",
    "SEPXYZ",
    "COMBXYZ",
    "MAPPING",
    "VALTORGB",
    "REROUTE",
    "VALUE",
    "RGBTOBW",
    "INVERT",
}
MASK_SIZE = 512
MASK_MAX = 2048
MASK_DENSITY = 128  # pixels per UV unit at the least: a range wider than MASK_MAX / MASK_DENSITY units is not baked
FOLIAGE = r"leaf|needle|foliage|crown|canopy|hedge|shrub|grass"
SOFT_SHARE = (
    0.2  # a baked mask with more than this share of its pixels between 0.1 and 0.9 is soft: a decal
)


def mask_socket(nt, bs):
    # (socket, invert, shown node) of a procedural opacity mask: a Principled Alpha not fed by an image (shown None), or
    # the factor of a Mix Shader at the output whose other shader is a Transparent BSDF (shown: the visible shader's
    # node); None when the material has neither
    if bs is not None and bs.type == "BSDF_PRINCIPLED":
        al = bs.inputs["Alpha"]
        if al.is_linked and not uv_image(al):
            return al, False, None
    out = [n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output]
    s = out[0].inputs["Surface"] if out else None
    if s is None or not s.is_linked or s.links[0].from_node.type != "MIX_SHADER":
        return None
    mx = s.links[0].from_node

    def clear(i):
        return i.is_linked and i.links[0].from_node.type == "BSDF_TRANSPARENT"

    if not mx.inputs[0].is_linked or clear(mx.inputs[1]) == clear(mx.inputs[2]):
        return None
    shown = mx.inputs[1] if clear(mx.inputs[2]) else mx.inputs[2]
    if not shown.is_linked:
        return None
    return (
        mx.inputs[0],
        clear(mx.inputs[2]),
        shown.links[0].from_node,
    )  # factor 1 picks the second shader


def uv_only(sock, dep=0):
    # does this socket's value depend on nothing but the mesh UVs?
    if not sock.is_linked:
        return True
    if dep > 32:
        return False
    link = sock.links[0]
    n = link.from_node
    if n.type == "UVMAP":
        return True
    if n.type == "TEX_COORD":
        return link.from_socket.name == "UV"
    if n.type not in UV_SAFE or (
        n.type in PROC_TEX and not n.inputs["Vector"].is_linked
    ):  # unlinked: Generated
        return False
    return all(uv_only(i, dep + 1) for i in n.inputs if i.enabled)


def mask_uv(sock, dep=0):
    # the named UV layer a mask reads through a UV Map node ("" for the active layer): the baked image is sampled
    # with the same layer, which need not be the one glTF exports first (the pines' needle cards read "leafUV")
    if not sock.is_linked or dep > 32:
        return ""
    n = sock.links[0].from_node
    if n.type == "UVMAP":
        return n.uv_map
    return next((u for u in (mask_uv(i, dep + 1) for i in n.inputs if i.enabled) if u), "")


def uv_box(m, layer):
    # (u0, v0, u1, v1): the UV range of every mesh that uses this material, on the mask's layer (else the active one).
    # The bake covers that range, so a mask tiled past the unit square (the field's nets, UVs to 7.4) keeps its period
    # instead of breaking at every integer; (0, 0, 1, 1) when no mesh here gives a range
    lo, hi = [np.inf, np.inf], [-np.inf, -np.inf]
    for me in bpy.data.meshes:
        if m.name not in me.materials:
            continue
        uv = me.uv_layers.get(layer) if layer else me.uv_layers.active
        if uv is None or not len(uv.data):
            continue
        a = np.empty(len(uv.data) * 2, dtype=np.float32)
        uv.data.foreach_get("uv", a)
        a = a.reshape(-1, 2)
        lo, hi = np.minimum(lo, a.min(0)), np.maximum(hi, a.max(0))
    if not np.all(np.isfinite(lo)) or np.any(hi - lo < 1e-4):
        return 0.0, 0.0, 1.0, 1.0
    return float(lo[0]), float(lo[1]), float(hi[0]), float(hi[1])


def bake_mask(m, sock, invert, box):
    # bake the mask feeding `sock` to an image: a copy of the material sends it to an Emission shader on a plane whose
    # positions are its UVs, Cycles bakes EMIT. Returns (image, share of soft pixels), or None when the bake failed.
    scene = bpy.context.scene
    me = bpy.data.meshes.new("_mask_plane")
    u0, v0, u1, v1 = box
    me.from_pydata([(u0, v0, 0), (u1, v0, 0), (u1, v1, 0), (u0, v1, 0)], [], [(0, 1, 2, 3)])
    # the layers the shader reads carry the real UVs (the plane's positions; the first is the render layer, which
    # Texture Coordinate UV reads); Cycles writes the bake through the active layer, which maps the box onto 0..1
    for name in sorted(
        {n.uv_map for n in m.node_tree.nodes if n.type == "UVMAP" and n.uv_map} or {"UVMap"}
    ):
        uv = me.uv_layers.new(name=name)
        for i, loop in enumerate(me.loops):
            uv.data[i].uv = me.vertices[loop.vertex_index].co.xy
    me.uv_layers[0].active_render = True
    target = me.uv_layers.new(name="_bake_target")
    for i, loop in enumerate(me.loops):
        x, y = me.vertices[loop.vertex_index].co.xy
        target.data[i].uv = ((x - u0) / (u1 - u0), (y - v0) / (v1 - v0))
    me.uv_layers.active = target
    tmp = m.copy()
    nt = tmp.node_tree
    fs = sock.links[0].from_socket
    src = next(o for o in nt.nodes[fs.node.name].outputs if o.identifier == fs.identifier)
    if invert:
        inv = nt.nodes.new("ShaderNodeMath")
        inv.operation = "SUBTRACT"
        inv.inputs[0].default_value = 1.0
        nt.links.new(src, inv.inputs[1])
        src = inv.outputs[0]
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(src, em.inputs["Color"])
    for n in nt.nodes:
        if n.type == "OUTPUT_MATERIAL":
            n.is_active_output = False
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    out.is_active_output = True
    # MASK_SIZE pixels per UV unit up to MASK_MAX on a side (fewer per unit past MASK_MAX / MASK_SIZE units)
    w, h = (min(MASK_MAX, max(MASK_SIZE, int(np.ceil(MASK_SIZE * d)))) for d in (u1 - u0, v1 - v0))
    img = bpy.data.images.new(m.name + "_baked_Opacity", w, h, alpha=False)
    img.colorspace_settings.name = "Non-Color"
    tn = nt.nodes.new("ShaderNodeTexImage")
    tn.image = img
    nt.nodes.active = tn
    ob = bpy.data.objects.new("_mask_plane", me)
    scene.collection.objects.link(ob)
    me.materials.append(tmp)
    engine = scene.render.engine
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 4
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    failed = None
    try:
        # the bake takes the context's selected objects: name the plane alone, so no tile object (selected or hidden,
        # with or without UVs) ever joins it
        with bpy.context.temp_override(
            selected_objects=[ob], selected_editable_objects=[ob], active_object=ob, object=ob
        ):
            bpy.ops.object.bake(type="EMIT", margin=0, use_clear=True)
    except RuntimeError as exc:
        failed = exc
    finally:
        scene.render.engine = engine
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(me)
        bpy.data.materials.remove(tmp)
    if (
        failed is not None
    ):  # a bake never stops a tile's export: the material keeps the rule for masks not baked
        bpy.data.images.remove(img)
        stats["bake_failed"] += (
            1  # counted in the WEB materials line, which build_web.sh's log keeps
        )
        print("WEB bake failed", m.name, str(failed).splitlines()[0][:200], flush=True)
        return None
    img.pack()
    px = np.array(img.pixels[:], dtype=np.float32)[0::4]
    return img, float(np.mean((px > 0.1) & (px < 0.9)))


# ---------- material categories (viewer applies CC0 world-space textures per category) ----------
CATS = [
    ("glass", r"glass|glazing|window_pane|curtainwall"),
    ("asphalt", r"asphalt|tarmac|road|street|(?<!s)lot_|parking|drive|carriageway|Asphalt026"),
    ("bark", r"^Bark_|Bark0\d\d"),
    ("brick", r"brick|Bricks066"),
    ("rooftile", r"roof_?tile|clay_tile|terracotta|RoofingTiles|barrel_tile|tile_course|Eave_tile"),
    ("pavers", r"paver|herringbone|PavingStones|cobble|plaza"),
    ("mulch", r"mulch|WoodChips|bed_|planting|soil"),
    ("grass", r"lawn|grass|turf|Grass004|skirt|terrain|ground|meadow|field"),
    ("gravel", r"gravel|Gravel022|ballast"),
    ("plaster", r"stucco|plaster|render|Plaster00"),
    ("stone", r"stone|granite|marble|limestone|Granite|cast_stone"),
    (
        "concrete",
        r"concrete|curb|kerb|sidewalk|walk|pav|slab|step|stair|apron|ramp|Concrete034|deck|wall",
    ),
    ("metal", r"metal|steel|alumin|rail|Metal032|pole|fence"),
    ("wood", r"wood|timber|bench|Wood049"),
]
PAINT = set()
# Materials of the scripted southwest build are named SW_<kind word>_<name> (blender/scripted/kit.py): the
# kind word decides the category, whatever else the name contains.
SW_CAT = {
    "asphalt": "asphalt",
    "concrete": "concrete",
    "brick": "brick",
    "turf": "turf",
    "lawn": "grass",
    "mulch": "mulch",
    "gravel": "gravel",
    "metal": "metal",
    "wood": "wood",
    "stone": "stone",
    "stucco": "plaster",
    "glass": "glass",
    "water": "water",
    "rooftile": "rooftile",
    "pavers": "pavers",
}


def sw_kind(m):
    mm = re.match(r"SW_([a-z]+)_", m.name)
    return mm.group(1) if mm else None


def mat_images(nt, dep=0, acc=None):
    acc = [] if acc is None else acc
    for n in nt.nodes:
        if n.type == "TEX_IMAGE" and n.image:
            acc.append(n.image.name + " " + os.path.basename(n.image.filepath))
        elif n.type == "GROUP" and n.node_tree and dep < 4:
            mat_images(n.node_tree, dep + 1, acc)
    return acc


def category(m, glass, leaf):
    if leaf:
        return "leaf"
    if glass:
        return "glass"
    if sw_kind(m):
        return SW_CAT.get(sw_kind(m), "")
    imgs = mat_images(m.node_tree) if m.use_nodes and m.node_tree else []
    for i in imgs:
        mm = PAINT_RX.search(i)  # paint.py reads data/<prefix>_mask_tiles.json
        if mm:
            PAINT.add(mm.group(1))
    key = m.name + " " + " ".join(imgs)
    for c, rx in CATS:
        if re.search(rx, key, re.I):
            return c
    return ""


# A release copy of the main file has lost its ortho images: the release strip set each Image Texture node's image to
# None and fed a fixed stand-in RGB node at the same place instead, so an export from it would grey those materials.
# published_colours.json (published_colours.mjs, written by build_web.sh before this run) holds the colour each
# material has in the published tiles, exported from the original file. sock_col is affine in a stand-in's value
# (mixes are lerps, the other nodes pass their colour on), so two evaluations give the stand-in value that exports
# that colour. A file that still has its images has no stand-ins: nothing changes.
PUBLISHED = (
    json.load(open(W + "published_colours.json"))
    if os.path.exists(W + "published_colours.json")
    else {}
)


def standins(nt):
    gone = [n.location for n in nt.nodes if n.type == "TEX_IMAGE" and n.image is None]
    return [
        n for n in nt.nodes if n.type == "RGB" and any((n.location - g).length < 1e-3 for g in gone)
    ]


def restore_standins(m, base):
    # the exact name first ('X' and 'X.001' can be different materials); the name without .00N when only that one is
    # published (the release copy made a library material local and renamed it X.001)
    want = PUBLISHED.get(m.name) or PUBLISHED.get(re.sub(r"\.\d{3}$", "", m.name))
    rgbs = standins(m.node_tree) if want else []
    if not rgbs:
        return None
    old = list(rgbs[0].outputs[0].default_value)[:3]

    def at(v):
        for n in rgbs:
            n.outputs[0].default_value = list(v) + [1.0]
        return sock_col(base)

    c0, c1 = at((0, 0, 0)), at((1, 1, 1))
    k = [c1[i] - c0[i] for i in range(3)]
    if all(abs(x) < 1e-4 for x in k):  # the stand-in does not reach the exported colour
        at(old)
        return None
    v = [
        max(0.0, min(1.0, (want[i] - c0[i]) / k[i])) if abs(k[i]) > 1e-4 else old[i]
        for i in range(3)
    ]
    got = at(v)
    print(
        "WEB stand-in",
        m.name,
        "->",
        [round(x, 3) for x in v],
        "exports",
        [round(x, 3) for x in got[:3]],
        "published",
        want[:3],
        flush=True,
    )
    # a stand-in value in 0..1 cannot always reach the published colour: a chain that multiplies the stand-in by
    # something darker needs a value over 1 (WS68's north lawn needed about 90, #278). Then the published colour is
    # the material's colour, as a flat factor, so an export never darkens what is published.
    if max(abs(got[i] - want[i]) for i in range(3)) > 0.01:
        print("WEB stand-in pinned", m.name, "to the published colour", want[:3], flush=True)
        return list(want[:3]) + [1.0]
    return None


LEAFT = {}
RAMPS = {}
done = set()
stats = {"flat": 0, "tex": 0, "glass": 0, "decal": 0, "baked": 0, "bake_failed": 0}


def flatten(m):
    if m is None or m.name in done:
        return
    done.add(m.name)
    col = list(m.diffuse_color)
    rough = 0.8
    metal = 0.0
    alpha = 1.0
    img = None
    aimg = None
    glass = False
    decal = False
    baked = None
    auv = ""
    abox = (0.0, 0.0, 1.0, 1.0)
    if m.use_nodes and m.node_tree:
        bs = find_bsdf(m.node_tree)
        ms = mask_socket(m.node_tree, bs)
        ms = ms if ms and uv_only(ms[0]) else None
        if ms:
            auv = mask_uv(ms[0])
            abox = uv_box(m, auv)
            if max(abox[2] - abox[0], abox[3] - abox[1]) * MASK_DENSITY > MASK_MAX:
                ms = None  # UVs in metres along a long wall: its drips would be under a pixel; the rule above applies
                abox, auv = (0.0, 0.0, 1.0, 1.0), ""
                print("WEB not baked (UV range too wide)", m.name, flush=True)
        if (
            ms and ms[2] is not None
        ):  # a Mix Shader mask: the colour is the visible shader's, never the Transparent's
            bs = bsdf_from(ms[2])
        if bs is not None:
            pinned = restore_standins(
                m, bs.inputs["Base Color"] if bs.type == "BSDF_PRINCIPLED" else bs.inputs[0]
            )
            if bs.type == "BSDF_PRINCIPLED":
                col = sock_col(bs.inputs["Base Color"])
                img = uv_image(bs.inputs["Base Color"])
                aimg = uv_image(bs.inputs["Alpha"])
                r = bs.inputs["Roughness"]
                rough = 0.7 if r.is_linked else r.default_value
                mt = bs.inputs["Metallic"]
                metal = 0 if mt.is_linked else mt.default_value
                tr = bs.inputs.get("Transmission Weight")
                al = bs.inputs["Alpha"]
                if tr and not tr.is_linked and tr.default_value > 0.5:
                    glass = True
                if not al.is_linked and al.default_value < 0.6:
                    glass = True
                    alpha = max(0.2, al.default_value)
                decal = al.is_linked and not aimg and not cutout_mask(al)
            elif bs.type in ("BSDF_GLASS", "BSDF_TRANSPARENT"):
                glass = True
                col = sock_col(bs.inputs[0])
            else:
                col = sock_col(bs.inputs[0])
            if pinned:
                col = pinned
        done_bake = bake_mask(m, ms[0], ms[1], abox) if ms else None
        if done_bake:
            aimg, soft = done_bake
            baked = "decal" if soft > SOFT_SHARE else "cutout"
            if baked == "cutout" and not re.search(FOLIAGE, m.name, re.I):
                m["cutout"] = (
                    1  # a solid part with holes (a screen, a grille): the viewer keeps it solid, not a leaf card
                )
            decal = False
            stats["baked"] += 1
            print("WEB baked", baked, m.name, round(soft, 3), flush=True)
    # leaf/alpha-card materials: allowed *_Opacity image fed from UVs (optionally via Mapping) anywhere in the tree
    leaf = None
    if m.use_nodes and m.node_tree:
        for n in m.node_tree.nodes:
            if n.type == "TEX_IMAGE" and n.image and "pacity" in n.image.name and img_ok(n.image):
                v = n.inputs["Vector"]
                mp = None
                if v.is_linked and v.links[0].from_node.type == "MAPPING":
                    mp = v.links[0].from_node
                cimg = next(
                    (
                        x.image
                        for x in m.node_tree.nodes
                        if x.type == "TEX_IMAGE"
                        and x.image
                        and "Color" in x.image.name
                        and img_ok(x.image)
                    ),
                    None,
                )
                leaf = (
                    n.image,
                    cimg,
                    mp
                    and (
                        tuple(mp.inputs["Location"].default_value),
                        tuple(mp.inputs["Rotation"].default_value),
                        tuple(mp.inputs["Scale"].default_value),
                    ),
                )
                glass = False
                break
    if (glass or decal) and re.search(FOLIAGE, m.name, re.I):
        glass = decal = False
        alpha = 1.0
    if decal and not leaf:
        glass = False
        alpha = DECAL_ALPHA
        stats["decal"] += 1
        print("WEB decal", m.name, flush=True)
    if glass and sw_kind(m) not in (None, "glass"):
        glass = False  # a see-through part that is not glazing (chain-link, netting): keeps its colour and category
    if glass:
        col = [0.55, 0.62, 0.66, 1]
        alpha = 0.35
        rough = 0.08
        metal = 0.0
        stats["glass"] += 1
    if leaf and m.node_tree:
        RAMPS[m.name] = [
            tuple(ramp_mean(x.color_ramp)[:3]) for x in m.node_tree.nodes if x.type == "VALTORGB"
        ]
    m["cat"] = "decal" if (decal or baked == "decal") and not leaf else category(m, glass, leaf)
    nt = m.node_tree if m.use_nodes else None
    if nt is None:
        m.use_nodes = True
        nt = m.node_tree
    nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    p = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(p.outputs[0], o.inputs["Surface"])
    p.inputs["Base Color"].default_value = [max(0, min(1, c)) for c in col[:3]] + [1]
    p.inputs["Roughness"].default_value = max(0.05, min(1, rough))
    p.inputs["Metallic"].default_value = max(0, min(1, metal))
    if leaf:
        oimg, cimg, mp = leaf
        uv = nt.nodes.new("ShaderNodeUVMap")
        src = uv.outputs[0]
        if mp:
            mn = nt.nodes.new("ShaderNodeMapping")
            nt.links.new(uv.outputs[0], mn.inputs["Vector"])
            mn.inputs["Location"].default_value = mp[0]
            mn.inputs["Rotation"].default_value = mp[1]
            mn.inputs["Scale"].default_value = mp[2]
            src = mn.outputs[0]
        # glTF has no tint node: the exporter keeps the CC0 colour+opacity images; the tint goes to leaf_tints.json
        # and tint_leaves.mjs writes it into baseColorFactor before optimisation.
        rr = (
            [x for x in m.node_tree.nodes if x.type == "VALTORGB"]
            if False
            else RAMPS.get(m.name, [])
        )
        base = [sum(e[i] for e in rr) / len(rr) for i in range(3)] if rr else [0.18, 0.28, 0.10]
        tl = sum(img_avg(cimg)[:3]) / 3 if cimg else 1.0
        LEAFT[m.name] = [max(0.03, min(1.0, c / max(0.15, tl))) for c in base]
        if sw_kind(
            m
        ):  # a scripted plant's colour is the plan's (its viewport colour), not a species' hue
            LEAFT[m.name] = [float(c) for c in m.diffuse_color[:3]]
        if cimg:
            tc = nt.nodes.new("ShaderNodeTexImage")
            tc.image = cimg
            nt.links.new(src, tc.inputs["Vector"])
            nt.links.new(tc.outputs[0], p.inputs["Base Color"])
        ta = nt.nodes.new("ShaderNodeTexImage")
        ta.image = oimg
        nt.links.new(src, ta.inputs["Vector"])
        nt.links.new(ta.outputs[0], p.inputs["Alpha"])
        try:
            m.surface_render_method = "DITHERED"
        except Exception:
            pass
        m.alpha_threshold = 0.5
        stats["tex"] += 1
        img = None
        aimg = None
    elif img:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = img
        nt.links.new(t.outputs[0], p.inputs["Base Color"])
        stats["tex"] += 1
    else:
        stats["flat"] += 1
    if aimg:
        ta = nt.nodes.new("ShaderNodeTexImage")
        ta.image = aimg
        if auv or abox != (0.0, 0.0, 1.0, 1.0):
            # a baked mask: sampled with the UV layer it reads, its image laid over the UV range it was baked on
            # (a Mapping node, which the glTF exporter writes as KHR_texture_transform)
            if auv:
                un = nt.nodes.new("ShaderNodeUVMap")
                un.uv_map = auv
                src_uv = un.outputs["UV"]
            else:
                src_uv = nt.nodes.new("ShaderNodeTexCoord").outputs["UV"]
            if abox != (0.0, 0.0, 1.0, 1.0):
                u0, v0, u1, v1 = abox
                mp = nt.nodes.new("ShaderNodeMapping")
                mp.inputs["Scale"].default_value = (1 / (u1 - u0), 1 / (v1 - v0), 1)
                mp.inputs["Location"].default_value = (-u0 / (u1 - u0), -v0 / (v1 - v0), 0)
                nt.links.new(src_uv, mp.inputs["Vector"])
                src_uv = mp.outputs["Vector"]
            nt.links.new(src_uv, ta.inputs["Vector"])
        if (
            baked == "cutout"
        ):  # the glTF exporter writes alphaMode MASK for an alpha that passes a Math Round
            rd = nt.nodes.new("ShaderNodeMath")
            rd.operation = "ROUND"
            nt.links.new(ta.outputs[0], rd.inputs[0])
            nt.links.new(rd.outputs[0], p.inputs["Alpha"])
        else:
            nt.links.new(ta.outputs[0], p.inputs["Alpha"])
        if baked == "decal":  # a soft baked mask: see-through by its image
            m.surface_render_method = "BLENDED"
            m.blend_method = "BLEND"
        else:
            m.blend_method = "CLIP" if hasattr(m, "blend_method") else None
            m.alpha_threshold = 0.5
            try:
                m.surface_render_method = "DITHERED"
            except Exception:
                pass
    elif alpha < 1:
        p.inputs["Alpha"].default_value = alpha
        try:
            m.surface_render_method = "BLENDED"
            m.blend_method = "BLEND"
        except Exception:
            pass


for mat in list(bpy.data.materials):
    flatten(mat)
json.dump(AV, open(cache_p, "w"))
print("WEB materials", stats, flush=True)
json.dump(LEAFT, open(OUT + ".leaf.json", "w"))
json.dump(sorted(PAINT), open(OUT + ".paint.json", "w"))
# the doors this tile carries (#119), one record each (doors_index.py): the DOOR_* leaves' `door`
# and the `doorways` that a main-model doorway cut left on its wall; build_web.sh commits them
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import doors_index  # noqa: E402


def _plain(v):
    return v.to_dict() if hasattr(v, "to_dict") else v.to_list() if hasattr(v, "to_list") else v


_leaves = [
    (o.name, json.loads(json.dumps(_plain(o["door"]), default=_plain)))
    for o in bpy.data.objects
    if o.name.startswith("DOOR_") and "door" in o.keys()
]
_ways = [json.loads(o["doorways"]) for o in bpy.data.objects if "doorways" in o.keys()]
json.dump(doors_index.records(_leaves, _ways), open(OUT + ".doors.json", "w"))
# only material categories go out as glTF extras: drop object/mesh custom properties, except the
# ones the viewer reads from the node's extras to move the part: the `door` of a DOOR_* leaf
# (blender/scripted/building.py door_leaves, #119) and the `clock` of a CLOCK_* hand
# (blender/scripted/clocks/model.py)
MOVES = {"door": "DOOR_", "clock": "CLOCK_"}
for idb in list(bpy.data.objects) + list(bpy.data.meshes):
    for k in list(idb.keys()):
        if k in MOVES and isinstance(idb, bpy.types.Object) and idb.name.startswith(MOVES[k]):
            continue
        try:
            del idb[k]
        except Exception:
            pass

# ---------- tree thinning (shared Tree_* meshes): keep ~1/3 of leaf cards, enlarge them ----------
KEEP = float(os.environ.get("LEAFKEEP", "0.35"))
random.seed(7)
for me in bpy.data.meshes:
    if not me.name.startswith("Tree_") or len(me.polygons) < 6000:
        continue
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    leafmat = set(
        i
        for i, mm in enumerate(me.materials)
        if mm and re.search(r"leaf|foliage|needle|crown|canopy", mm.name, re.I)
    )
    if not leafmat:
        bm.free()
        continue
    seen = set()
    kill = []
    for f in bm.faces:
        if f.index in seen or f.material_index not in leafmat:
            continue
        isl = []
        st = [f]
        seen.add(f.index)
        while st:
            g = st.pop()
            isl.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen and h.material_index in leafmat:
                        seen.add(h.index)
                        st.append(h)
        if random.random() > KEEP:
            kill += isl
        else:
            vs = {v for g in isl for v in g.verts}
            c = sum((v.co for v in vs), Vector()) / len(vs)
            for v in vs:
                v.co = c + (v.co - c) * 1.55
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    bm.to_mesh(me)
    bm.free()
    print("WEB thinned", me.name, len(me.polygons), flush=True)

# ---------- web decimation (Blender-side; gltf-transform simplify would eat leaf cards) ----------
LEAFRE = re.compile(r"leaf|foliage|needle|crown|canopy|card|grass|hedge|shrub", re.I)
DEC = float(os.environ.get("DECIMATE", "0.5"))
for me in bpy.data.meshes:
    if me.name.startswith("WS62_crown_") and len(me.polygons) > 30:
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new("tmp_dec", me)
        sc.collection.objects.link(o)
        d = o.modifiers.new("d", "DECIMATE")
        d.ratio = 0.18
        dg = bpy.context.evaluated_depsgraph_get()
        ev = o.evaluated_get(dg)
        nm = bpy.data.meshes.new_from_object(ev)
        me.clear_geometry()
        bm = bmesh.new()
        bm.from_mesh(nm)
        bm.to_mesh(me)
        bm.free()
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(nm)
        print("WEB crown", me.name, len(me.polygons), flush=True)
ndec = 0
for o in sc.objects:
    if o.type != "MESH" or o.data.name.startswith(("Tree_", "WS62_crown_")):
        continue
    if any(s.material and LEAFRE.search(s.material.name) for s in o.material_slots):
        continue
    n = len(o.data.polygons)
    gn = any(m.type in ("NODES", "SUBSURF") and m.show_render for m in o.modifiers)
    if n > 12000 or (gn and n > 2000):
        d = o.modifiers.new("web_decimate", "DECIMATE")
        d.ratio = DEC
        d.use_collapse_triangulate = True
        ndec += 1
print("WEB decimated objects", ndec, flush=True)
# speed patch: the 4.5 exporter dedups with list.index (O(n^2)); use an identity map instead
import io_scene_gltf2.blender.exp.exporter as _ex

_cls = [
    c
    for c in vars(_ex).values()
    if isinstance(c, type) and hasattr(c, "_" + c.__name__ + "__append_unique_and_get_index")
][0]
_IDX = {}


def _fast(target, obj):
    d = _IDX.setdefault(id(target), {})
    k = id(obj)
    if k in d and d[k] < len(target) and target[d[k]] is obj:
        return d[k]
    d[k] = len(target)
    target.append(obj)
    return d[k]


setattr(_cls, "_" + _cls.__name__ + "__append_unique_and_get_index", staticmethod(_fast))
# The glTF writer reads materials from the evaluated depsgraph. A mask bake (Cycles) evaluates it in the middle of the
# material loop, and a custom property set after that (the 'cat' every material gets) does not tag a material for
# evaluation again, so every material flattened after the first bake went out as its evaluated copy from before
# flatten: original node tree, no category (#294 published 11 tiles so). Right before the write, tag every material
# and evaluate once more, so the file always carries what this script made.
for mat in bpy.data.materials:
    mat.update_tag()
bpy.context.view_layer.update()
bpy.ops.export_scene.gltf(
    filepath=OUT,
    export_format="GLB",
    export_apply=True,
    export_cameras=False,
    export_lights=False,
    export_yup=True,
    export_image_format="WEBP",
    export_texcoords=True,
    export_normals=True,
    export_materials="EXPORT",
    export_gn_mesh=True,
    export_gpu_instances=False,
    export_extras=True,
    export_animations=False,
    export_skins=False,
    export_morph=False,
)
print("WEB WROTE", OUT, os.path.getsize(OUT), flush=True)
# every material flatten made carries 'cat' (possibly empty). One without it went out unflattened (its node tree as
# the model had it): stop, so build_web.sh publishes nothing (the #294 export shipped 11 tiles so before the depsgraph
# refresh above).
with open(OUT, "rb") as _fh:
    _head = _fh.read(20)
    _gj = json.loads(_fh.read(int.from_bytes(_head[12:16], "little")))
_bare = [
    mm.get("name", "?") for mm in _gj.get("materials", []) if "cat" not in mm.get("extras", {})
]
if _bare:
    os.remove(
        OUT
    )  # never left for a resumed build (REUSE_RAW=1 takes any raw tile that exists) to publish
    raise SystemExit(f"WEB unflattened materials in {OUT} (removed): {_bare[:10]}")
for l in open("/proc/self/status"):
    if l.startswith("VmHWM"):
        print("WEB MEM", l.strip(), flush=True)
