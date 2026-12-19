# sbx-cesouth S15 (merge208 CHAIN): the Kasser Theater's stair tower is capped by a wide, low roof of dark maroon metal
# over its band of clerestory windows (Wikimedia Commons, "commons-theater-with-freestanding-mission-arch-oblique",
# campus-refs/alexander-kasser-theater). In the model that cap's five roof faces carried the terracotta tile of the
# main roofs, so the tower read as one more tiled hip. They take the tower's own maroon (Kasser_window_frame_maroon_cj,
# already on its soffit and window frames). No faces added, no new material.
import bpy


def _s15():
    tag = 'FSOUTH15'
    kas = bpy.data.objects.get('Alexander Kasser Theater roof (LiDAR)')
    if kas is None:
        raise SystemExit(tag + ' missing Kasser object')
    me = kas.data
    names = [m.name if m else '' for m in me.materials]
    for need in ('Roof_tile_or_membrane__kasser_cg', 'Kasser_window_frame_maroon_cj'):
        if need not in names:
            raise SystemExit(tag + ' missing slot ' + need)
    tile = names.index('Roof_tile_or_membrane__kasser_cg'); maroon = names.index('Kasser_window_frame_maroon_cj')
    mw = kas.matrix_world
    hit = []
    for poly in me.polygons:
        if poly.material_index != tile:
            continue
        c = mw @ poly.center
        if c.z > 148.7 and -204.0 < c.x < -188.5 and -55.5 < c.y < -39.5:   # the stair tower's cap only
            hit.append(poly)
    if not 3 <= len(hit) <= 8:
        raise SystemExit(tag + ' expected the tower cap (about 5 faces), found ' + str(len(hit)))
    for poly in hit:
        poly.material_index = maroon
    me.update()
    print(tag, 'tower cap faces to maroon', len(hit), 'area', round(sum(p.area for p in hit), 1), flush=True)


_s15()
