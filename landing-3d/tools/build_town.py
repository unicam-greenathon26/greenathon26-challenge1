"""Build the walkable town from OpenStreetMap: real street layout, real building footprints, and
the race route traced through the official list of streets. Everything is converted to metres
around the start of the route (x = east, z = south).
usage: build_town.py <streets.json> <buildings.json> <route.json> <out town.json>"""
import json, math, sys, zlib
streets_f, bld_f, route_f, out = sys.argv[1:5]
route = json.load(open(route_f)); hw = json.load(open(streets_f)); bd = json.load(open(bld_f))
lon0, lat0 = route['coords'][0]
KX, KZ = 111320 * math.cos(math.radians(lat0)), 110540
xz = lambda lon, lat: (round((lon - lon0) * KX, 2), round(-(lat - lat0) * KZ, 2))
rpts = [xz(lo, la) for lo, la in route['coords']]
cum = [0.0]
for a, b in zip(rpts, rpts[1:]): cum.append(round(cum[-1] + math.hypot(b[0] - a[0], b[1] - a[1]), 2))
scale = cum[-1] / route['length_m']
near = lambda p, r: any((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 < r * r for q in rpts)
num = lambda v: (lambda s: float(s) if s.replace('.', '', 1).isdigit() else None)(str(v or '').replace('m', '').replace(',', '.').strip())

PLACES = {'basilica': (43.13762, 13.07396), 'palazzo': (43.13557, 13.0685), 'santamaria': (43.13181, 13.06361), 'rocca': (43.13081, 13.06343)}
place_xz = {k: xz(lo, la) for k, (la, lo) in PLACES.items()}

buildings = []
for e in bd['elements']:
    t = e.get('tags', {})
    rings = []
    if e['type'] == 'way' and e.get('geometry'): rings = [e['geometry']]
    elif e['type'] == 'relation': rings = [m['geometry'] for m in e.get('members', []) if m.get('role') == 'outer' and m.get('geometry')]
    for g in rings:
        p = [xz(q['lon'], q['lat']) for q in g]
        if len(p) < 4 or p[0] != p[-1]: continue
        p = p[:-1]
        if not any(near(q, 120) for q in p): continue
        h = zlib.crc32(f"{e['type']}{e['id']}".encode())
        known = num(t.get('height')) or (num(t.get('building:levels')) or 0) * 3.2
        height = known or 6.5 + (h >> 4) % 6                       # no height recorded: a 2-3 storey estimate
        if t.get('building') in ('church', 'cathedral', 'chapel') and not num(t.get('height')): height = max(height, 15)
        cx, cz = sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p)
        buildings.append({'p': p, 'h': round(height, 1), 'k': h % 6, 'real': bool(known), 'c': (cx, cz), 'name': t.get('name')})
# which footprint is each named place: the one whose centre is nearest to the place's coordinates
marks = {}
for key, (px, pz) in place_xz.items():
    i = min(range(len(buildings)), key=lambda j: (buildings[j]['c'][0] - px) ** 2 + (buildings[j]['c'][1] - pz) ** 2)
    buildings[i]['mark'] = key; marks[key] = buildings[i].get('name')
for b in buildings: b.pop('c'); b.pop('name', None)

WIDTH = {'primary': 7, 'secondary': 7, 'tertiary': 6.5, 'residential': 4.6, 'living_street': 4.6, 'unclassified': 4.6, 'pedestrian': 4.6, 'service': 3.4, 'construction': 4.2, 'footway': 2.2, 'path': 2.0, 'steps': 2.4}
roads, squares = [], []
for e in hw['elements']:
    t = e.get('tags', {})
    if e['type'] != 'way' or 'geometry' not in e or not t.get('highway'): continue
    p = [xz(q['lon'], q['lat']) for q in e['geometry']]
    if not any(near(q, 150) for q in p): continue
    if p[0] == p[-1] and len(p) > 3 and (t.get('area') == 'yes' or t['highway'] == 'pedestrian'):
        squares.append(p[:-1])
    roads.append({'p': p, 'w': WIDTH.get(t['highway'], 3.4), 'steps': t['highway'] == 'steps'})

streets = [{'name': s['name'], 'from': round(s['from'] * scale, 1), 'to': round(s['to'] * scale, 1)} for s in route['streets']]
if streets[0]['name'] != 'Piazza San Venanzio':
    streets = [{'name': 'Piazza San Venanzio', 'from': 0, 'to': 22}] + [dict(streets[0], **{'from': 22})] + streets[1:]
json.dump({'origin': [lon0, lat0], 'route': rpts, 'cum': cum, 'length': cum[-1], 'streets': streets, 'places': place_xz,
           'buildings': buildings, 'roads': roads, 'squares': squares,
           'credit': 'Street layout and building footprints © OpenStreetMap contributors (ODbL). Building heights are estimates unless recorded.'},
          open(out, 'w'), separators=(',', ':'))
import os
print(f"route {cum[-1]:.0f} m | buildings near the route: {len(buildings)} ({sum(b['real'] for b in buildings)} with a recorded height) | street segments: {len(roads)} | squares: {len(squares)} | file {os.path.getsize(out)//1024} KB")
print('named places matched to footprints named:', marks)
