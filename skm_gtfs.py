#!/usr/bin/env python3
"""Pobiera rozkład GTFS PKP SKM i zapisuje kompaktowy skm.json dla aplikacji (ten sam format co import ZIP w aplikacji)."""
import csv, io, json, sys, unicodedata, re, urllib.request, zipfile, datetime
URL = 'https://www.skm.pkp.pl/gtfs-mi-kpd.zip'
def norm(x):
    x = unicodedata.normalize('NFD', x.lower()); x = ''.join(c for c in x if not unicodedata.combining(c)).replace('ł', 'l')
    return re.sub(r'[^a-z0-9]', '', x)
def sec(x):
    if not x: return None
    a = x.split(':'); return int(a[0]) * 3600 + int(a[1]) * 60 + int(a[2] if len(a) > 2 else 0)
def rows(z, n):
    names = {i.lower().split('/')[-1]: i for i in z.namelist()}
    if n not in names: return []
    return list(csv.DictReader(io.TextIOWrapper(z.open(names[n]), encoding='utf-8-sig')))
def main(src=None, out='skm.json'):
    data = open(src, 'rb').read() if src else urllib.request.urlopen(urllib.request.Request(URL, headers={'User-Agent': 'Mozilla/5.0'}), timeout=120).read()
    z = zipfile.ZipFile(io.BytesIO(data))
    names, nidx, smap = [], {}, {}
    for s in rows(z, 'stops.txt'):
        nm = (s.get('stop_name') or '').strip(); k = norm(nm)
        if k not in nidx: nidx[k] = len(names); names.append(nm)
        smap[s['stop_id']] = nidx[k]
    svc = {}
    for c in rows(z, 'calendar.txt'):
        svc[c['service_id']] = [c['start_date'], c['end_date'], ''.join(c.get(d, '0') for d in ['monday','tuesday','wednesday','thursday','friday','saturday','sunday']), [], []]
    for c in rows(z, 'calendar_dates.txt'):
        v = svc.setdefault(c['service_id'], ['99999999', '00000000', '0000000', [], []])
        (v[3] if c['exception_type'] == '1' else v[4]).append(c['date'])
    tr = {}
    for t in rows(z, 'trips.txt'):
        tr[t['trip_id']] = {'n': (t.get('trip_short_name') or t['trip_id']).strip(), 'h': (t.get('trip_headsign') or '').strip(), 's': t['service_id'], 'st': []}
    for x in rows(z, 'stop_times.txt'):
        t = tr.get(x['trip_id'])
        if t: t['st'].append((int(x['stop_sequence']), smap.get(x['stop_id']), sec(x.get('arrival_time')), sec(x.get('departure_time'))))
    trips = []
    for t in tr.values():
        if len(t['st']) < 2: continue
        t['st'].sort()
        trips.append([t['n'], t['h'] or names[t['st'][-1][1]], t['s'], [a[1] for a in t['st']], [a[2] for a in t['st']], [a[3] for a in t['st']]])
    ds = []
    for v in svc.values():
        ds += v[3]
        if v[2] != '0000000': ds += [v[0], v[1]]
    res = {'src': 'PKP SKM (GTFS)', 'from': min(ds), 'to': max(ds), 'made': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 'names': names, 'svc': svc, 'trips': trips}
    json.dump(res, open(out, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('ok', len(trips), 'kursów', res['from'], res['to'])
if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else None, sys.argv[2] if len(sys.argv) > 2 else 'skm.json')
