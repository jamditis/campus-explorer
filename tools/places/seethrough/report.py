# Joins the pieces in found/ into one list: one row per hole, ranked by size and by how many walk spots see it.
# python3 -I report.py [top] -> all.json, top.json, list.md
import glob, json, math, sys
KIND = {'hole': 'ground or floor missing', 'back': 'face turned the wrong way, or the inside seen through a crack', 'slit': 'walls do not meet'}
NEAR = 3.0  # metres: sights this near each other, on one part, are one fault
rows = []
for f in sorted(glob.glob('found/*.json')):
    j = json.load(open(f))
    for r in j['found']:
        r['place'] = j['place']
        # the town below 2 m is tools/town/gaps.py's, except what is seen from a deck, a bridge or a station platform
        if r['place'] == 'bloomfield' and r['over'] <= 2 and r['up'] <= 1.5 and r['sort'] != 'station':
            continue
        rows.append(r)
part = lambda r: r['by'].split(' [')[0].split(' < ')[0]
rows.sort(key=lambda r: -r['size'])
groups = []
for r in rows:
    for g in groups:
        if g['place'] == r['place'] and math.dist(g['at'], r['at']) < (NEAR if part(g) == part(r) else 1.5):
            g['seen'] += r['seen']; g['kinds'].add(r['type']); break
    else:
        groups.append({**r, 'kinds': {r['type']}})
for g in groups:
    g['kinds'] = sorted(g['kinds']); g['score'] = round(min(g['size'], 20) * math.sqrt(g['seen']), 3)
    g['certain'] = g['seen'] >= 2 and g['size'] >= 0.01
groups.sort(key=lambda g: (-g['certain'], -g['score']))
for i, g in enumerate(groups, 1):
    g['id'] = f'{g["place"][0]}{i:04d}'
json.dump(groups, open('all.json', 'w'))
top = int(sys.argv[1]) if len(sys.argv) > 1 else 20
json.dump(groups[:top], open('top.json', 'w'))
with open('list.md', 'w') as out:
    out.write('| Id | Place | At [x, height, z] | Size m2 | Spots | Kind | Part [material] |\n|---|---|---|---|---|---|---|\n')
    for g in groups:
        out.write(f'| {g["id"]} | {g["place"]} | {g["at"]} | {g["size"]:.2f} | {g["seen"]} | {"; ".join(KIND[k] for k in g["kinds"])} | {g["by"].replace("|", "/")} |\n')
print(len(rows), 'sights,', len(groups), 'places,', sum(g['certain'] for g in groups), 'seen from two spots or more')
