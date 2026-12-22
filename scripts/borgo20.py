# borgo20.py  (2026-12-14; uses the river-cross-sections skill scripts; next: write3.py of the skill, then the checks)
# Purpose: re-section Borgo at 20 m. Between B16150 and B16750 the 50 m sections are replaced by sections every ~20 m.
#   * B16150, B16550 (contains the nodestring idrometro_Borgo) and B16750 are kept unchanged (geometry, centre and bankpoints).
#   * B16150..B16550: 20 equal intervals (402.915 m / 20 = 20.146 m); B16550..B16750: 10 equal intervals (201.812 / 10 = 20.181 m).
#     Names B16170, B16190, ... (16150 + 20 k).
#   * Skipped stations: inside the keep_clear zone of the config (Ponte Bordignon: 5 m upstream to 20 m downstream), or whose section
#     would cross a hole face (region with hole = 1: piers of the paratoie building, bridge deck).
#   * Centre on the B centerline, direction perpendicular to the chord s-1..s+1 m (method of the skill). Ends, side by side, with the
#     convention of the Borgo sections drawn by hand: walking outward from the centre, the section ends
#       1. on the first non-section nodestring it meets (edificio_*, a building facade);
#       2. or where it leaves the first wall band (face class of a 'muro' region) it crosses (holes, i.e. piers, are crossed);
#       -> bankpoint kind = rule = 'muro' (verify3: a 'nodestring' bankpoint must be a vertex of the nodestring);
#       3. otherwise (no wall or building within SEARCH m) at the distance from the centre interpolated linearly in s between the
#          hand-drawn sections: kind = rule = 'manuale'.
# Subcommands
#   prep     <layers> <WD>   : writes WD/work/graph.pkl (graph of the derived layers WITHOUT sections, format of graph.py) and
#                              WD/work/borgo_ends.json (new stations with their two ends); prints stations, skipped ones and ends.
#   assemble <layers> <WD>   : writes WD/work/borgo_payload.json (all sections in order + cl/cp/bp; z null = DTM cell read by write3),
#                              WD/work/secs_new.json + near_nodes.json (inputs of regions2.py).
#   insert   <layers> <WD>   : (after a 'prep only=...') inserts the stations of WD/work/borgo_ends.json into the CURRENT sections
#                              (kept as they are, also those added by hand without centerpoint); every reach ordered by chainage;
#                              cp/bp of a section without them: centre = crossing with its centerline, ends kind 'manuale' (or
#                              'nodestring' on a nodestring), z null. Writes WD/work/borgo_payload.json, secs_new.json, near_nodes.json.
#   regions  <layers> <WD>   : adds reg_drop / reg_new from WD/work/regions2.json, only for faces touched by removed/new sections.
# WD = working folder of the skill (rcs_config.json + layers/ + work/).
# Run    : ~/anaconda3/bin/python3 scripts/borgo20.py prep layers WD   (Anaconda python3; read-only on the layers)
import sys, os, json, pickle, numpy as np, geopandas as gpd, shapely, warnings; warnings.filterwarnings('ignore')
from shapely.geometry import LineString, Point
from shapely.ops import unary_union, polygonize
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'skills', 'river-cross-sections', 'scripts'))
import common, geom
CMD, L, WD = sys.argv[1], sys.argv[2], sys.argv[3]
# options (prep): only=N1,N2 (compute only these stations), allow_hole=N (keep even if it crosses a hole), allow_clear=N (ignore
# keep_clear for it; it must still not cross a hole)  -- used on 2026-12-14 to add B16230 (bridge) and B16470 (piers) on request
OPT = dict(a.split('=', 1) for a in sys.argv[4:]); OPTL = {k: set(v.split(',')) for k, v in OPT.items()}
cfg = common.Config(os.path.join(WD, 'rcs_config.json'))
rd = lambda n: gpd.read_file(f'{L}/{n}.gpkg', fid_as_index=True)
co = lambda g: shapely.get_coordinates(g)[:, :2]
issec = lambda n: cfg.is_section(n)
work = lambda f: os.path.join(WD, 'work', f)
A0, GAUGE, A1 = 'B16150', 'B16550', 'B16750'          # kept sections: start, gauge, end
STEP = 20
bd, cp, bp, cl = rd('boundary_50m'), rd('centerpoints_50m'), rd('bankpoints_50m'), rd('centerline_50m')
Bline = cl[cl.ramo == 'B'].geometry.iloc[0]
CP = cp.set_index('nome'); s_of = lambda n: float(CP.at[n, 's_m'])
OLD = [n for n in cp[cp.stream == 'B'].sort_values('s_m').nome if s_of(A0) < s_of(n) < s_of(A1) and n != GAUGE]   # 50 m sections removed (the gauge section stays)

def keep_clear():
    """Chainage intervals of reach B where no section may lie (cfg params.placement.keep_clear)."""
    out = []
    for k in cfg['params']['placement'].get('keep_clear', []):
        if 'B' not in k.get('reach', []): continue
        x = bd[bd.nome == k['nodestring']].geometry.iloc[0].intersection(Bline)
        s = Bline.project(x if x.geom_type == 'Point' else list(shapely.get_parts(x))[0])
        out.append((s - k['before'], s + k['after'], k['nodestring']))
    return out

def stations():
    """New stations: (name, s). Equal intervals A0..GAUGE and GAUGE..A1; stations in a keep_clear zone are skipped."""
    out, skip = [], []
    KC = keep_clear()
    for a, b in ((A0, GAUGE), (GAUGE, A1)):
        ka, kb = int(a[1:]), int(b[1:]); n = (kb - ka) // STEP
        for k in range(1, n):
            nm, s = cfg.section_name('B', ka + k * STEP), s_of(a) + k * (s_of(b) - s_of(a)) / n
            z = [z for z in KC if z[0] <= s <= z[1]] if nm not in OPTL.get('allow_clear', set()) else []
            (skip if z else out).append((nm, s) if not z else (nm, s, z[0][2]))
    return out, skip

SEARCH, STEPT = 20.0, 0.01

if CMD == 'prep':
    bl = rd('breaklines_50m'); bl = bl[~(bl.geometry.is_empty | bl.geometry.isna())]
    rg = rd('regioni_ponti_50m'); rg = rg[rg.geometry.notna()]
    NS = [(n, LineString(co(g))) for n, g in zip(bd.nome, bd.geometry) if not issec(n)]
    lines = [LineString(co(g)) for g in bl.geometry] + [g for _, g in NS]
    fc = list(polygonize(unary_union(lines))); t = shapely.STRtree(fc); ix = t.query(rg.geometry.values, predicate='within')
    fN, fM, fH = cfg.f('regions', 'name'), cfg.f('regions', 'mat_id'), cfg.f('regions', 'hole')
    fr = {}; rows = []
    for p, f in zip(*ix): fr.setdefault(int(f), []).append(int(p))
    for f, ps in fr.items():
        rows.append(dict(face=f, fid=[int(rg.index[p]) for p in ps], nome=rg[fN].iloc[ps[0]], mat=int(rg[fM].iloc[ps[0]]), area=fc[f].area))
    pickle.dump(dict(faces=fc, fr=fr, rows=rows), open(work('graph.pkl'), 'wb'))   # same format as graph.py, without sections
    name_of = {r['face']: r['nome'] for r in rows}
    hole_f = {f for f, ps in fr.items() if rg[fH].iloc[ps[0]] == 1}; holes = [fc[f] for f in hole_f]
    T = shapely.STRtree(fc)
    def cls(p):
        """face class at p; 'hole' for a hole face (piers: crossed, not a wall), None outside every face"""
        i = T.query(Point(p), predicate='within')
        if not len(i): return None
        return 'hole' if int(i[0]) in hole_f else cfg.face_class(name_of.get(int(i[0]), ''))
    H = cfg['params']['placement']['tangent_half']
    BLs = [(f'bl{f}', LineString(co(g))) for f, g in bl.geometry.items()]
    def on_line(p, src):
        return [n for n, g in src if g.distance(Point(p)) < 1e-6]
    # hand-drawn distances (centre -> end) of the old sections and of the kept ones, per side, for rule 3
    ref = sorted([A0, GAUGE, A1] + OLD, key=s_of)
    RS = np.array([s_of(n) for n in ref])
    RD = {k: np.array([np.hypot(*(co(bd[bd.nome == n].geometry.iloc[0])[i] - co(CP.at[n, 'geometry'])[0])) for n in ref]) for k, i in (('L', 0), ('R', -1))}
    def end(c, d, side, s):
        """distance, kind, rule of one end; d = unit direction from the centre outward."""
        r = LineString([c, c + d * SEARCH])
        ev = []
        for n, g in NS:   # rule 1: first non-section nodestring
            for p in shapely.get_parts(r.intersection(g)):
                if p.geom_type == 'Point': ev.append((float(np.hypot(*(co(p)[0] - c))), 'nodestring', n))
        tn = min([e for e in ev], default=None)
        # rule 2: walk outward, find the exit of the first wall band
        tw = None; inwall = False
        for t in np.arange(0.0, SEARCH, STEPT):
            k = cls(c + d * t)
            if k == 'hole': continue
            if k == 'wall': inwall = True
            elif inwall and k is not None:
                # exact crossing: the breakline crossed between t-STEPT and t
                seg = LineString([c + d * (t - STEPT), c + d * t]); best = None
                for n, g in BLs:
                    x = seg.intersection(g)
                    for p in shapely.get_parts(x):
                        if p.geom_type == 'Point':
                            q = float(np.hypot(*(co(p)[0] - c)))
                            if best is None or q > best[0]: best = (q, n)
                tw = (best[0], 'muro', best[1]); break
        cand = [e for e in (tn, tw) if e is not None]
        if cand:
            e = min(cand)
            # wall or building facade (a nodestring end in its interior, not a vertex): kind = rule = 'muro' (verify3 convention)
            return dict(t=e[0], kind=cfg['bankpoint_values']['wall'], rule=cfg['bankpoint_values']['wall'])
        return dict(t=float(np.interp(s, RS, RD[side])), kind=cfg['bankpoint_values']['manual'], rule=cfg['bankpoint_values']['manual'])
    ST, SK = stations(); out = []
    if 'only' in OPTL: ST = [x for x in ST if x[0] in OPTL['only']]; SK = [x for x in SK if x[0] in OPTL['only']]
    for nm, s in ST:
        c = co(Bline.interpolate(s))[0]; a = co(Bline.interpolate(s - H))[0]; b = co(Bline.interpolate(s + H))[0]
        dd = (b - a) / np.hypot(*(b - a)); n = np.array([-dd[1], dd[0]])
        eL, eR = end(c, n, 'L', s), end(c, -n, 'R', s)
        seg = LineString([c + n * eL['t'], c - n * eR['t']])
        hit = [h for h in holes if seg.intersects(h) and seg.intersection(h).length > 1e-6]
        if hit and nm not in OPTL.get('allow_hole', set()): SK.append((nm, s, 'hole crossed')); continue
        if hit: print(nm, 'crosses', len(hit), 'hole face(s): kept on request (allow_hole)')
        out.append(dict(name=nm, s=float(s), x=float(c[0]), y=float(c[1]), nx=float(n[0]), ny=float(n[1]), L=eL, R=eR))
    json.dump(out, open(work('borgo_ends.json'), 'w'))
    print(f'faces {len(fc)}; kept {A0} {s_of(A0):.3f}, {GAUGE} {s_of(GAUGE):.3f}, {A1} {s_of(A1):.3f}; keep_clear {keep_clear()}')
    print('skipped', [(x[0], round(x[1], 3), x[2]) for x in SK])
    print('removed 50 m sections', OLD)
    for r in out:
        print(r['name'], f"{r['s']:.3f}", 'L %.2f %s %s' % (r['L']['t'], r['L']['kind'], r['L']['rule']), '| R %.2f %s %s' % (r['R']['t'], r['R']['kind'], r['R']['rule']))

elif CMD == 'assemble':
    E = json.load(open(work('borgo_ends.json')))
    BPi = bp.set_index('nome')
    new = {}
    for e in E:
        c = np.array([e['x'], e['y']]); n = np.array([e['nx'], e['ny']])
        new[e['name']] = dict(s=e['s'], c=c, p=(c + n * e['L']['t'], c - n * e['R']['t']), q=(e['L'], e['R']))
    # sections in the current layer order (by fid), the removed ones replaced by the new ones at the place of the first removed one
    secs_cur = [(n, co(g)) for f, n, g in sorted(zip(bd.index, bd.nome, bd.geometry)) if issec(n) and f >= cfg['sections']['first_fid']]
    secs = []; done = False
    for n, c in secs_cur:
        if n in OLD or n == GAUGE:   # block A0..A1 rewritten in chainage order: new sections + the gauge section
            if not done:
                blk = [(v['s'], dict(name=k, coords=[v['p'][0].tolist(), v['p'][1].tolist()])) for k, v in new.items()]
                blk.append((s_of(GAUGE), dict(name=GAUGE, coords=co(bd[bd.nome == GAUGE].geometry.iloc[0]).tolist())))
                secs += [d for _, d in sorted(blk, key=lambda x: x[0])]; done = True
            continue
        secs.append(dict(name=n, coords=c.tolist()))
    # centerpoints and bankpoints: current records for the kept sections, new ones for the new sections; order by reach and s
    cpo = []; bpo = []
    for n, r in CP.iterrows():
        if n in OLD: continue
        cpo.append(dict(name=n, reach=r.stream, s=float(r.s_m), x=r.geometry.x, y=r.geometry.y))
    for k, v in new.items(): cpo.append(dict(name=k, reach='B', s=v['s'], x=float(v['c'][0]), y=float(v['c'][1])))
    cpo.sort(key=lambda r: (r['reach'] != 'V', r['s']))
    for r in cpo:
        if r['name'] in new:
            v = new[r['name']]
            for side, p, q in zip(('sx', 'dx'), v['p'], v['q']):
                bpo.append(dict(name=f"{r['name']}_{side}", section=r['name'], s=v['s'], x=float(p[0]), y=float(p[1]), z=None,
                                dist_cp=float(q['t']), kind=q['kind'], rule=q['rule'], prom=None))
        else:
            for side in ('sx', 'dx'):
                q = BPi.loc[f"{r['name']}_{side}"]; prom = None if q.prom != q.prom else float(q.prom)
                bpo.append(dict(name=f"{r['name']}_{side}", section=r['name'], s=float(q.s_m), x=q.geometry.x, y=q.geometry.y,
                                z=float(q.z_dtm), dist_cp=float(q.dist_cp), kind=q.tipo, rule=q.regola, prom=prom))
    for reach in ('V', 'B'):
        lst = [r for r in cpo if r['reach'] == reach]
        for i, r in enumerate(lst): r['dist_next'] = lst[i + 1]['s'] - r['s'] if i + 1 < len(lst) else None
    clo = [dict(name=r.nome, reach=r.ramo, coords=co(r.geometry).tolist(), s0=None if r.s0_asta != r.s0_asta else float(r.s0_asta))
           for _, r in cl.iterrows()]
    json.dump(dict(secs=secs, cl=clo, cp=cpo, bp=bpo), open(work('borgo_payload.json'), 'w'))
    bl = rd('breaklines_50m'); bl = bl[~(bl.geometry.is_empty | bl.geometry.isna())]
    json.dump(dict(F={str(f): co(g).tolist() for f, g in bl.geometry.items()}), open(work('near_nodes.json'), 'w'))
    json.dump([dict(nome=s['name'], coords=s['coords']) for s in secs], open(work('secs_new.json'), 'w'))
    b = [r for r in cpo if r['reach'] == 'B' and s_of(A0) - 1 <= r['s'] <= s_of(A1) + 1]
    print('Borgo spacing', [(b[i]['name'], b[i + 1]['name'], round(b[i + 1]['s'] - b[i]['s'], 3)) for i in range(len(b) - 1)])
    kinds = {}
    for r in bpo:
        if r['section'] in new: kinds[r['kind']] = kinds.get(r['kind'], 0) + 1
    print('kinds of the new bankpoints', kinds)
    print('written', work('borgo_payload.json'), 'sections', len(secs), 'cp', len(cpo), 'bp', len(bpo))

elif CMD == 'insert':
    E = json.load(open(work('borgo_ends.json'))); BPi = bp.set_index('nome'); BV = cfg['bankpoint_values']
    NSg = [(n, g) for n, g in zip(bd.nome, bd.geometry) if not issec(n)]
    lines_by_reach = {r.ramo: r.geometry for _, r in cl.iterrows()}
    F0 = cfg['sections']['first_fid']
    cur = [(n, co(g)) for f, n, g in sorted(zip(bd.index, bd.nome, bd.geometry)) if issec(n) and f >= F0]
    have = {n for n, _ in cur}
    allsec = [dict(name=n, coords=c.tolist()) for n, c in cur] + \
             [dict(name=e['name'], coords=[(np.array([e['x'], e['y']]) + np.array([e['nx'], e['ny']]) * e['L']['t']).tolist(),
                                           (np.array([e['x'], e['y']]) - np.array([e['nx'], e['ny']]) * e['R']['t']).tolist()]) for e in E if e['name'] not in have]
    Ei = {e['name']: e for e in E}
    cpo, bpo = [], []
    for sct in allsec:
        n = sct['name']; r = cfg.reach_of(n); line = lines_by_reach[r]; g = LineString(sct['coords'])
        if n in Ei:
            e = Ei[n]; c = np.array([e['x'], e['y']]); sv = e['s']; q = (e['L'], e['R'])
            ends = [dict(t=q[0]['t'], kind=q[0]['kind'], rule=q[0]['rule']), dict(t=q[1]['t'], kind=q[1]['kind'], rule=q[1]['rule'])]
        elif n in CP.index:
            c = co(CP.at[n, 'geometry'])[0]; sv = s_of(n); ends = None
        else:   # section drawn by hand without centerpoint
            x = g.intersection(line); assert x.geom_type == 'Point', (n, x.geom_type); c = co(x)[0]; sv = float(line.project(x))
            ends = []
            for p in (co(g)[0], co(g)[-1]):
                on = [m for m, h in NSg if h.distance(Point(p)) < 1e-6]
                ends.append(dict(t=float(np.hypot(*(p - c))), kind=BV['wall'] if on else BV['manual'], rule=BV['wall'] if on else BV['manual']))
        cpo.append(dict(name=n, reach=r, s=float(sv), x=float(c[0]), y=float(c[1])))
        for side, k, p in ((BV['left'], 0, co(g)[0]), (BV['right'], 1, co(g)[-1])):
            if ends is None:
                q = BPi.loc[f'{n}_{side}']; prom = None if q.prom != q.prom else float(q.prom)
                bpo.append(dict(name=f'{n}_{side}', section=n, s=float(q.s_m), x=q.geometry.x, y=q.geometry.y, z=float(q.z_dtm),
                                dist_cp=float(q.dist_cp), kind=q.tipo, rule=q.regola, prom=prom))
            else:
                bpo.append(dict(name=f'{n}_{side}', section=n, s=float(sv), x=float(p[0]), y=float(p[1]), z=None,
                                dist_cp=float(ends[k]['t']), kind=ends[k]['kind'], rule=ends[k]['rule'], prom=None))
    order = {r['code']: i for i, r in enumerate(cfg.reaches())}
    key = {r['name']: (order[r['reach']], r['s']) for r in cpo}
    allsec.sort(key=lambda d: key[d['name']]); cpo.sort(key=lambda r: key[r['name']])
    rank = {d['name']: i for i, d in enumerate(allsec)}
    bpo.sort(key=lambda r: (key.get(r['section'], (-1, 0)), r['name']))
    for reach in order:
        lst = [r for r in cpo if r['reach'] == reach]
        for i, r in enumerate(lst): r['dist_next'] = lst[i + 1]['s'] - r['s'] if i + 1 < len(lst) else None
    # V00000 (fid below first_fid) keeps its record: it is a nodestring of the boundary layer, not in allsec
    for n in CP.index:
        if n not in key:
            r0 = CP.loc[n]; cpo.insert(0, dict(name=n, reach=r0.stream, s=float(r0.s_m), x=r0.geometry.x, y=r0.geometry.y, dist_next=float(r0.dist_next)))
            for side in (BV['left'], BV['right']):
                q = BPi.loc[f'{n}_{side}']; prom = None if q.prom != q.prom else float(q.prom)
                bpo.insert(0, dict(name=f'{n}_{side}', section=n, s=float(q.s_m), x=q.geometry.x, y=q.geometry.y, z=None if q.z_dtm != q.z_dtm else float(q.z_dtm),
                                   dist_cp=float(q.dist_cp), kind=q.tipo, rule=q.regola, prom=prom))
    clo = [dict(name=r.nome, reach=r.ramo, coords=co(r.geometry).tolist(), s0=None if r.s0_asta != r.s0_asta else float(r.s0_asta)) for _, r in cl.iterrows()]
    json.dump(dict(secs=allsec, cl=clo, cp=cpo, bp=bpo), open(work('borgo_payload.json'), 'w'))
    bl = rd('breaklines_50m'); bl = bl[~(bl.geometry.is_empty | bl.geometry.isna())]
    json.dump(dict(F={str(f): co(g).tolist() for f, g in bl.geometry.items()}), open(work('near_nodes.json'), 'w'))
    json.dump([dict(nome=d['name'], coords=d['coords']) for d in allsec], open(work('secs_new.json'), 'w'))
    b = [r for r in cpo if r['reach'] == 'B' and s_of(A0) - 1 <= r['s'] <= s_of(A1) + 1]
    print('Borgo', [(r['name'], round(r['s'], 2)) for r in b])
    print('spacing', [round(b[i + 1]['s'] - b[i]['s'], 2) for i in range(len(b) - 1)])
    print('new/hand bp', [(r['name'], round(r['dist_cp'], 2), r['kind'], r['rule']) for r in bpo if r['z'] is None])
    print('written sections', len(allsec), 'cp', len(cpo), 'bp', len(bpo))

elif CMD == 'regions':
    # Only region changes CAUSED by the re-sectioning: a point is dropped/added only if its face (final graph) is bounded by a new
    # section or its old face was bounded by a removed section. Other proposals of regions2.py are listed and left alone.
    R = json.load(open(work('regions2.json'))); P = json.load(open(work('borgo_payload.json')))
    rg = rd('regioni_ponti_50m'); bl = rd('breaklines_50m'); bl = bl[~(bl.geometry.is_empty | bl.geometry.isna())]
    newn = {e['name'] for e in json.load(open(work('borgo_ends.json')))} | OPTL.get('changed', set())
    if 'bl' in P:   # breaklines moved by snap_near_nodes (merged into the payload)
        for f, c in P['bl'].items(): bl.at[int(f), 'geometry'] = LineString(c)
    CH = unary_union([LineString(s['coords']) for s in P['secs'] if s['name'] in newn] +
                     [LineString(co(g)) for n, g in zip(bd.nome, bd.geometry) if n in set(OLD)])
    lines = [LineString(co(g)) for g in bl.geometry] + [LineString(co(g)) for n, g in zip(bd.nome, bd.geometry) if not issec(n)] + \
            [LineString(s['coords']) for s in P['secs']]
    fc = list(polygonize(unary_union(lines))); T = shapely.STRtree(fc)
    def caused(x, y):
        i = T.query(Point(x, y), predicate='within')
        return len(i) > 0 and fc[int(i[0])].exterior.distance(CH) < 1e-6 or Point(x, y).distance(CH) < 60
    keep_drop = [f for f in R['drop'] if caused(rg.at[f, 'geometry'].x, rg.at[f, 'geometry'].y)]
    keep_new = [p for p in R['new'] if caused(p['x'], p['y'])]
    skipped = [('drop', f, rg.at[f, 'nome']) for f in R['drop'] if f not in keep_drop] + \
              [('new', p['name'], round(p['x'], 1), round(p['y'], 1)) for p in R['new'] if p not in keep_new]
    P['reg_drop'] = keep_drop
    P['reg_new'] = [dict(x=p['x'], y=p['y'], name=p['name'], mat_id=p['mat_id'], max_area=p['max_area'], hole=p['hole']) for p in keep_new]
    json.dump(P, open(work('borgo_payload.json'), 'w'))
    print('regions: drop', len(keep_drop), [(f, rg.at[f, 'nome']) for f in keep_drop])
    print('new', len(keep_new), [(p['name'], round(p['x'], 1), round(p['y'], 1)) for p in keep_new])
    print('not caused by the re-sectioning, left alone:', skipped)
