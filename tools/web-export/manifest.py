# writes models/main/manifest.json (one unified campus: tile list with centres for nearest-first loading, sizes,
# paint layers, snapshot labels) for site.sh, or with LABEL_TILES="<tile> ..." only those tiles' snapshot labels
# (labels/<tile>.json) and, for north, the superseded-ground list (hide.json), both committed, for build_web.sh.
# env: OUT, SCENE, FILE, SOURCE_VERSION, SOURCE_SAVED, TILE, LABEL_TILES
import datetime
import glob
import json
import math
import os
import re
import zoneinfo

from glb_refs import ground_box, level_squares, shared_bytes, uri_files

S = os.environ.get("OUT", "/workspace/nj-scenes/web/campus/models/main")
src = os.environ.get("FILE", "/workspace/nj-scenes/montclair-state/montclair_state.blend")
TILE = float(os.environ.get("TILE", "160"))
# what the walk's start does without (start_cut.mjs): its files, and the circle [x, z, radius] they are not needed in
start = (
    json.load(open(S + "/start.json"))
    if os.path.exists(S + "/start.json")
    else dict(clear=None, files=[])
)
# lighter levels of the land's ground (land_levels.mjs): the box of each cell and, for each level, its file and its cells
land = json.load(open(S + "/land/levels.json")) if os.path.exists(S + "/land/levels.json") else {}
tiles = []
for f in sorted(glob.glob(S + "/*.glb")):
    t = dict(file=os.path.basename(f), bytes=os.path.getsize(f))
    # Base tiles: t_ (main), n_t_ (north), sw_t_ (scripted). Dedicated scripted tiles add an area prefix.
    m = re.match(r"((?:[a-z0-9]+_)*)t_(-?\d+)_(-?\d+)\.glb$", t["file"])
    if m:
        # Blender XY tile centre -> three.js XZ (z = -y)
        t["center"] = [(int(m[2]) + 0.5) * TILE, -(int(m[3]) + 0.5) * TILE]
        prefix = m[1]
        if "in" in prefix.split("_"):
            t["interior"] = True
        elif prefix.endswith("rest_"):
            t["overlay"] = (
                True  # a part of its own square's tile (start_cut.mjs), so it goes with that square alone
            )
        elif prefix.startswith("sw_") and prefix != "sw_":
            t["overlay"] = True
        elif prefix == "leaves_":
            # a tile's shrub leaves (leaves.mjs): they follow its square, after every other wanted tile
            t["late"] = True
        if t.get("interior") or (t.get("overlay") and not prefix.endswith("rest_")):
            # These tiles follow the base tiles of every square their geometry reaches (viewer/schedule.js).
            if box := ground_box(f):
                x0, z0, x1, z1 = box
                t["squares"] = [
                    [(i + 0.5) * TILE, -(j + 0.5) * TILE]
                    for i in range(math.floor(x0 / TILE), math.floor(x1 / TILE) + 1)
                    for j in range(math.floor(-z1 / TILE), math.floor(-z0 / TILE) + 1)
                ]
        if t["file"] in start["files"]:
            t["clear"] = start["clear"]
    # light version for the lite profile (site.sh: lite/skirt.glb from skirt_lite.mjs), loaded instead of the tile
    lite = S + "/lite/" + t["file"]
    if os.path.exists(lite):
        t["lite"] = "lite/" + t["file"]
        t["lite_bytes"] = os.path.getsize(lite)
    t |= land.get(t["file"], {})  # `cells` and `levels`
    # shared files the tile refers to (images in tex/, share_tex.mjs; geometry packs in geo/, share_geo.mjs):
    # downloaded once, whichever tile asks first
    if tex := uri_files(S, t["file"]):
        t["tex"] = tex
    tiles.append(t)
# every shared file a tile names, with its size (a missing one stops the export here)
named = {f for t in tiles for f in t.get("tex", [])}
tex_sizes = {f: os.path.getsize(os.path.join(S, f)) for f in sorted(named)}
order = {"skirt.glb": 0} | dict.fromkeys(
    (
        "context.glb",
        "n_context.glb",
        "sw_context.glb",
        "far_houses.glb",
        "lakes.glb",
        "plain.glb",
        "skyline.glb",
    ),
    1,
)
town = "lite/town.glb" if os.path.exists(S + "/lite/town.glb") else None  # town_lite.mjs
tiles.sort(key=lambda t: (order.get(t["file"], 2), t["file"]))
scene = os.environ.get("SCENE", "main")
PREFIX = {
    "main": "",
    "north": "n_",
    "sw": "sw_",
}  # the source a published file comes from, by its name
# Snapshot labels: one small file per published tile, labels/<tile>.json {version, saved}, written by the export
# that wrote the tile (LABEL_TILES), so two export PRs touch the same label only when they touch the same tile (#136).
LABELS = S + "/labels"
SAVED_FMT = "%B %-d, %Y, %-I:%M %p ET"
CAMPUS = zoneinfo.ZoneInfo("America/New_York")  # an export machine keeps its own time, often UTC


def label(key):
    """SOURCE_VERSION_<SCENE> / SOURCE_SAVED_<SCENE> label one source; plain SOURCE_VERSION / SOURCE_SAVED label main
    only, so a value exported for the main run cannot relabel the north model."""
    v = os.environ.get(f"{key}_{scene.upper()}")
    return v if v is not None else (os.environ.get(key, "") if scene == "main" else "")


def source_of(name):
    return next(
        (k for k, p in sorted(PREFIX.items(), key=lambda kv: -len(kv[1])) if name.startswith(p)),
        "main",
    )


def when(saved):
    """A label's saved time as a sortable value (an empty or unreadable one sorts first)."""
    try:
        return datetime.datetime.strptime(saved, "%B %d, %Y, %I:%M %p ET")
    except ValueError:
        return datetime.datetime.min


def compose(labels):
    """One source's label for the viewer from its tiles' labels: the newest saved time, and the version most tiles
    carry followed by the tiles that come from other versions ("ws251b; t_-1_0, t_-3_-2 from ws277b")."""
    if not labels:
        return dict(saved="", version="")
    by = {}
    for name, lab in sorted(labels.items()):
        by.setdefault(lab.get("version", ""), []).append(name)
    base = max(by, key=lambda v: (len(by[v]), v))
    newest = {v: max(when(labels[n].get("saved", "")) for n in names) for v, names in by.items()}
    rest = [
        f"{', '.join(by[v])} from {v}"
        for v in sorted(by, key=lambda v: (newest[v], v))
        if v != base and v
    ]
    saved = max((lab.get("saved", "") for lab in labels.values()), key=when)
    return dict(saved=saved, version="; ".join(([base] if base else []) + rest))


if (
    os.environ.get("LABEL_TILES") is not None
):  # build_web.sh: label the files this run exported, nothing else
    mt = (
        datetime.datetime.fromtimestamp(os.path.getmtime(src), CAMPUS)
        if os.path.exists(src)
        else None
    )
    lab = dict(
        version=label("SOURCE_VERSION"),
        saved=label("SOURCE_SAVED") or (mt.strftime(SAVED_FMT) if mt else ""),
    )
    os.makedirs(LABELS, exist_ok=True)
    names = os.environ["LABEL_TILES"].split()
    for name in names:
        json.dump(lab, open(f"{LABELS}/{name}.json", "w"), indent=1)
    # main ground meshes the north merge superseded (make_chunks writes them into the north work dir's clip.json)
    WN = os.environ.get("WORK_NORTH", "/workspace/nj-scenes/web/build/north")
    if scene == "north" and os.path.exists(WN + "/clip.json"):
        hide = json.load(open(WN + "/clip.json")).get("hide_main", [])
        json.dump(hide, open(S + "/hide.json", "w"), indent=1)
    print("labels", scene, len(names), "tiles:", lab["version"] or lab["saved"])
    raise SystemExit(0)

paint = json.load(open(S + "/paint.json")) if os.path.exists(S + "/paint.json") else []
for p in paint:
    if os.path.exists(S + "/lite/" + p["file"]):
        p["lite"] = "lite/" + p["file"]  # half size, for the lite profile (paint_lite.mjs)
tile_labels = {}
for t in tiles:
    name = t["file"][:-4]
    f = f"{LABELS}/{name}.json"
    tile_labels.setdefault(source_of(name), {})[name] = (
        json.load(open(f)) if os.path.exists(f) else {}
    )
sources = {k: compose(v) for k, v in sorted(tile_labels.items())}
head = sources.get("main", dict(saved="", version=""))
hide = json.load(open(S + "/hide.json")) if os.path.exists(S + "/hide.json") else []

levels = level_squares(S)  # levels.mjs
lamps = json.load(open(S + "/lamps.json")) if os.path.exists(S + "/lamps.json") else None
json.dump(
    dict(
        tiles=tiles,
        paint=paint,
        source_saved=head["saved"],
        source_version=head["version"],
        sources=sources,
        # far-field land cover and trees from tools/web-export/landcover.py and town.py (OpenStreetMap + 3DEP DEM)
        # and the streets past campus from streetmap.py, over the same box
        landcover=dict(file="landcover.webp", half=2000, streets="streetmap.webp")
        if os.path.exists(S + "/landcover.webp")
        else None,
        town=town,
        far_trees="far_trees.bin" if os.path.exists(S + "/far_trees.bin") else None,
        far_trees_lite="lite/far_trees.bin"
        if os.path.exists(S + "/lite/far_trees.bin")
        else None,  # farlite.mjs
        hide=hide,
        levels=levels,
        lamps=lamps,  # every lamp of the campus (lamps.mjs, in the site build)
        exported=datetime.datetime.now(CAMPUS).strftime(SAVED_FMT),
        # the tiles' own bytes and, once each, the shared files (images, geometry) they name (levels are not counted)
        tex=tex_sizes,
        total_bytes=sum(t["bytes"] for t in tiles) + shared_bytes(tiles, tex_sizes),
    ),
    open(S + "/manifest.json", "w"),
    indent=1,
)
print("manifest", len(tiles), sum(t["bytes"] for t in tiles) + shared_bytes(tiles, tex_sizes))
