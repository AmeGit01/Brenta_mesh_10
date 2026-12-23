# ponti23.py  (2026-12-23; uses the river-cross-sections skill scripts; next: write3.py of the skill, then the checks)
# Purpose: one section on the upstream face of every bridge (user request of 2026-12-23).
#   * Bridges P13, P17, P20, P27, Filippini: the nearest section is moved onto the line of the upstream nodestring (P*_monte,
#     Ponte_Filippini_monte). Centre = crossing of the nodestring with the B centerline; direction = the nodestring itself; width =
#     usual bankpoints (method of the skill: toe/top from the planar graph, then next_bed.py / obst.py / bank.py along that line).
#     The section lies on the nodestring (its two vertices on it), like B16550 with idrometro_Borgo.
#   * Ponte Bordignon: B16230 becomes a 4-vertex section from the outer node of the left wall end to the outer node of the right wall
#     end, through the two inner nodes (the ends of the wall strips just upstream of the bridge). Bankpoints = outer nodes, kind muro.
#   Names do not change; spacing tolerances were widened by the user (50 +- 25, 20 +- 10 m).
# Subcommands
#   prep     <layers> <WDP> : WDP = working folder for the bankpoint scripts (layers/ with a boundary copy WITHOUT the five upstream
#                             nodestrings, so that they are not obstacles along their own line). Writes WDP/work/graph.pkl and sec_in.json.
#   assemble <layers> <WD> <WDP> : reads WDP/work/bank_out.json; writes WD/work/ponti_payload.json (bd = new geometry of the six sections,
#                             cl/cp/bp rebuilt), WD/work/secs_new.json + near_nodes.json (inputs of regions2.py).
#   vtx      <layers> <WD>  : AFTER writing ponti_payload.json: inserts the section ends as vertices of the upstream nodestrings and of
#                             the breaklines under them; writes WD/work/ponti_vtx.json (bl, bd) for write3.py.
#   regions  <layers> <WD>  : adds reg_drop / reg_new from WD/work/regions2.json for faces touched by the moved sections (old or new
#                             place), plus the drop of the duplicated pier points (DROP_EXTRA).
# Run    : ~/anaconda3/bin/python3 scripts/ponti23.py prep layers <WDP>
import sys, os, json, pickle, numpy as np, geopandas as gpd, shapely, warnings; warnings.filterwarnings('ignore')
from shapely.geometry import LineString, Point
from shapely.ops import unary_union, polygonize
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'skills', 'river-cross-sections', 'scripts'))
import common, geom
CMD, L = sys.argv[1], sys.argv[2]
BRIDGES = [('B03850', 'P13_monte_idrometro_Ponte_Cervia'), ('B07050', 'P17_monte'), ('B09850', 'P20_monte'),
           ('B11500', 'P27_monte'), ('B33150', 'Ponte_Filippini_monte')]
BORD = 'B16230'
BORD_COORDS = [[689966.132, 5102939.964], [689966.369, 5102938.447], [689970.006, 5102925.302], [689970.224, 5102923.785]]
DROP_EXTRA = [1117, 1119]   # second pilone-borgo point in each pier: B16470 no longer cuts the piers (split by the user)
rd = lambda n: gpd.read_file(f'{L}/{n}.gpkg', fid_as_index=True)
co = lambda g: shapely.get_coordinates(g)[:, :2]
bd, cp, bp, cl = rd('boundary_50m'), rd('centerpoints_50m'), rd('bankpoints_50m'), rd('centerline_50m')
Bline = cl[cl.ramo == 'B'].geometry.iloc[0]
MONTE = {m for _, m in BRIDGES}

def snap_exact(coords_ref):
    """exact vertices of the existing lines (the 4 Bordignon nodes were read rounded to 1 mm)."""
    bl = rd('breaklines_50m'); V = np.vstack([co(g) for g in bl.geometry if g is not None and not g.is_empty])
    out = []
    for p in coords_ref:
        d = np.hypot(*(V - p).T); j = int(np.argmin(d)); assert d[j] < 2e-3, (p, d[j]); out.append(V[j].tolist())
    return out

if CMD == 'prep':
    WDP = sys.argv[3]; cfg = common.Config(os.path.join(WDP, 'rcs_config.json'))
    bl = rd('breaklines_50m'); bl = bl[~(bl.geometry.is_empty | bl.geometry.isna())]
    rg = rd('regioni_ponti_50m'); rg = rg[rg.geometry.notna()]
    NS = [LineString(co(g)) for n, g in zip(bd.nome, bd.geometry) if not cfg.is_section(n) and n not in MONTE]
    # each upstream nodestring has a breakline laid on it (bl1421, 1113, 1115, 1117, 1417): both are left out, otherwise the rays
    # run exactly on a line and the faces on its two sides alternate
    MG = [bd[bd.nome == m].geometry.iloc[0] for m in MONTE]
    UNDER = {int(f) for f, g in bl.geometry.items() for m in MG if g.intersection(m.buffer(0.05)).length > 0.9 * m.length}
    print('breaklines laid on the upstream nodestrings (left out of the graph):', sorted(UNDER))
    lines = [LineString(co(g)) for f, g in bl.geometry.items() if int(f) not in UNDER] + NS + cfg.extra_lines()
    fc = list(polygonize(unary_union(lines))); t = shapely.STRtree(fc); ix = t.query(rg.geometry.values, predicate='within')
    fN, fM = cfg.f('regions', 'name'), cfg.f('regions', 'mat_id')
    fr = {}; rows = []
    for p, f in zip(*ix): fr.setdefault(int(f), []).append(int(p))
    for f, ps in fr.items():
        rows.append(dict(face=f, fid=[int(rg.index[p]) for p in ps], nome=rg[fN].iloc[ps[0]], mat=int(rg[fM].iloc[ps[0]]), area=fc[f].area))
    pickle.dump(dict(faces=fc, fr=fr, rows=rows), open(os.path.join(WDP, 'work', 'graph.pkl'), 'wb'))
    PR = cfg['params']['placement']
    Rb = geom.Rays(geom.boundary_segs(fc, rows, lambda n: cfg.face_class(n) in set(PR['toe_classes'])))
    Rc = geom.Rays(geom.boundary_segs(fc, rows, lambda n: cfg.face_class(n) in set(PR['top_classes'])))
    H, RAY = PR['tangent_half'], PR['ray_range']
    out = []
    for sec, m in BRIDGES:
        g = LineString(co(bd[bd.nome == m].geometry.iloc[0])); x = g.intersection(Bline); assert x.geom_type == 'Point', (m, x.geom_type)
        s = float(Bline.project(x)); P = co(x)[0]
        a = co(Bline.interpolate(s - H))[0]; b = co(Bline.interpolate(s + H))[0]; d = (b - a) / np.hypot(*(b - a)); nl = np.array([-d[1], d[0]])
        c = co(g); u = (c[-1] - c[0]) / np.hypot(*(c[-1] - c[0])); n = u if u @ nl > 0 else -u   # along the nodestring, towards the left bank
        hb = Rb.hits(P, n, RAY); hc = Rc.hits(P, n, RAY)
        tL = hb[hb > 0].min(); tR = -hb[hb < 0].max(); c1 = hc[hc > tL - 1e-6]; c2 = hc[hc < -tR + 1e-6]
        ang = np.degrees(np.arccos(abs(n @ nl)))
        out.append(dict(stream='B', tag='B', name=sec, s=s, x=float(P[0]), y=float(P[1]), nx=float(n[0]), ny=float(n[1]), tL=float(tL), tR=float(tR),
                        cL=float(c1.min()), cR=float(-c2.max()), nodestring=m,
                        endL=float(max((q - P) @ n for q in c)), endR=float(max(-(q - P) @ n for q in c))))   # nodestring length left/right of the centre
        print(f'{sec} -> {m}: s {s:.2f} (now {float(cp.set_index("nome").at[sec, "s_m"]):.2f}); skew to the normal {ang:.1f} deg; toe {tL:.2f}/{tR:.2f} top {c1.min():.2f}/{-c2.max():.2f}; nodestring {np.hypot(*(c[0]-P)):.1f}+{np.hypot(*(c[-1]-P)):.1f} m')
    json.dump(out, open(os.path.join(WDP, 'work', 'sec_in.json'), 'w'))

elif CMD == 'assemble':
    WD, WDP = sys.argv[3], sys.argv[4]; cfg = common.Config(os.path.join(WD, 'rcs_config.json'))
    S = json.load(open(os.path.join(WDP, 'work', 'sec_in.json'))); O = json.load(open(os.path.join(WDP, 'work', 'bank_out.json')))
    BV = cfg['bankpoint_values']; BPi = bp.set_index('nome'); CPi = cp.set_index('nome')
    new = {}
    for s, o in zip(S, O):
        c = np.array([s['x'], s['y']]); n = np.array([s['nx'], s['ny']])
        if o['L']['z'] is None or o['R']['z'] is None: raise SystemExit(f"{s['name']}: bankpoint without DTM value")
        tl, tr = min(o['L']['t'], s['endL']), min(o['R']['t'], s['endR'])   # never beyond the ends of the nodestring
        new[s['name']] = dict(s=s['s'], c=c, coords=[(c + n * tl).tolist(), (c - n * tr).tolist()],
                              q=[dict(t=tl, kind=o['L']['kind'], rule=o['L']['rule'], prom=o['L']['prom']), dict(t=tr, kind=o['R']['kind'], rule=o['R']['rule'], prom=o['R']['prom'])])
        print(s['name'], 'L %.2f %s/%s' % (tl, o['L']['kind'], o['L']['rule']), '| R %.2f %s/%s' % (tr, o['R']['kind'], o['R']['rule']),
              '| old width %.1f new %.1f' % (shapely.length(bd[bd.nome == s['name']].geometry.iloc[0]), tl + tr))
    bc = snap_exact(BORD_COORDS); G = LineString(bc); x = G.intersection(Bline); sB = float(Bline.project(x))
    new[BORD] = dict(s=sB, c=co(x)[0], coords=bc, q=[dict(t=float(np.hypot(*(np.array(bc[0]) - co(x)[0]))), kind=BV['wall'], rule=BV['wall'], prom=None),
                                                       dict(t=float(np.hypot(*(np.array(bc[-1]) - co(x)[0]))), kind=BV['wall'], rule=BV['wall'], prom=None)])
    print(BORD, 's %.2f' % sB, 'ends %.2f / %.2f m from the centre' % (new[BORD]['q'][0]['t'], new[BORD]['q'][1]['t']))
    fid = {n: int(f) for f, n in zip(bd.index, bd.nome)}
    P = dict(bd={str(fid[k]): v['coords'] for k, v in new.items()})
    # cp / bp: all current records, the six sections replaced; reach order by chainage
    cpo, bpo = [], []
    for n, r in CPi.iterrows():
        if n in new:
            v = new[n]; cpo.append(dict(name=n, reach='B', s=float(v['s']), x=float(v['c'][0]), y=float(v['c'][1])))
            for side, k, p in ((BV['left'], 0, v['coords'][0]), (BV['right'], 1, v['coords'][-1])):
                q = v['q'][k]; bpo.append(dict(name=f'{n}_{side}', section=n, s=float(v['s']), x=float(p[0]), y=float(p[1]), z=None,
                                               dist_cp=float(q['t']), kind=q['kind'], rule=q['rule'], prom=q['prom']))
        else:
            cpo.append(dict(name=n, reach=r.stream, s=float(r.s_m), x=r.geometry.x, y=r.geometry.y))
            for side in (BV['left'], BV['right']):
                q = BPi.loc[f'{n}_{side}']; prom = None if q.prom != q.prom else float(q.prom)
                bpo.append(dict(name=f'{n}_{side}', section=n, s=float(q.s_m), x=q.geometry.x, y=q.geometry.y, z=float(q.z_dtm),
                                dist_cp=float(q.dist_cp), kind=q.tipo, rule=q.regola, prom=prom))
    cpo.sort(key=lambda r: (r['reach'] != 'V', r['s']))
    for reach in ('V', 'B'):
        lst = [r for r in cpo if r['reach'] == reach]
        for i, r in enumerate(lst): r['dist_next'] = lst[i + 1]['s'] - r['s'] if i + 1 < len(lst) else None
    P['cl'] = [dict(name=r.nome, reach=r.ramo, coords=co(r.geometry).tolist(), s0=None if r.s0_asta != r.s0_asta else float(r.s0_asta)) for _, r in cl.iterrows()]
    P['cp'], P['bp'] = cpo, bpo
    json.dump(P, open(os.path.join(WD, 'work', 'ponti_payload.json'), 'w'))
    # regions2 inputs: all sections with the new geometry (composite parts are nodestrings of the layer, read by regions2 itself)
    secs = [dict(nome=n, coords=new[n]['coords'] if n in new else co(g).tolist()) for n, g in zip(bd.nome, bd.geometry) if cfg.is_section(n)]
    bl = rd('breaklines_50m'); bl = bl[~(bl.geometry.is_empty | bl.geometry.isna())]
    json.dump(dict(F={str(f): co(g).tolist() for f, g in bl.geometry.items()}), open(os.path.join(WD, 'work', 'near_nodes.json'), 'w'))
    json.dump(secs, open(os.path.join(WD, 'work', 'secs_new.json'), 'w'))
    nm = {r['name']: r for r in cpo}
    order = [r['name'] for r in cpo if r['reach'] == 'B']
    for k in list(new):
        i = order.index(k); a, b = order[i - 1], order[i + 1]
        print(f'spacing {a}-{k}-{b}: {nm[k]["s"] - nm[a]["s"]:.2f} / {nm[b]["s"] - nm[k]["s"]:.2f} m')
    print('written', os.path.join(WD, 'work', 'ponti_payload.json'), 'cp', len(cpo), 'bp', len(bpo))

elif CMD == 'regions':
    WD = sys.argv[3]; cfg = common.Config(os.path.join(WD, 'rcs_config.json'))
    R = json.load(open(os.path.join(WD, 'work', 'regions2.json'))); P = json.load(open(os.path.join(WD, 'work', 'ponti_payload.json')))
    rg = rd('regioni_ponti_50m')
    moved = set([s for s, _ in BRIDGES] + [BORD])
    CH = unary_union([LineString(c) for f, c in P['bd'].items()] + [LineString(co(g)) for n, g in zip(bd.nome, bd.geometry) if n in moved])
    near = lambda x, y: Point(x, y).distance(CH) < 60
    # originals 61/62 (piers) stay: in each pier the duplicate added on 2026-12-14 (DROP_EXTRA) is the one to go
    keep_drop = [f for f in R['drop'] if near(rg.at[f, 'geometry'].x, rg.at[f, 'geometry'].y) and f not in (61, 62)]
    # faces of zero area between a section and the nodestring/breakline it lies on (floating point) get no point
    keep_new = [p for p in R['new'] if near(p['x'], p['y']) and p.get('clear', 1) >= 0.01]
    skipped = [('drop', f, rg.at[f, 'nome']) for f in R['drop'] if f not in keep_drop] + [('new', p['name'], round(p['x'], 1), round(p['y'], 1)) for p in R['new'] if p not in keep_new]
    P['reg_drop'] = sorted(set(keep_drop) | set(DROP_EXTRA))
    P['reg_new'] = [dict(x=p['x'], y=p['y'], name=p['name'], mat_id=p['mat_id'], max_area=p['max_area'], hole=p['hole']) for p in keep_new]
    json.dump(P, open(os.path.join(WD, 'work', 'ponti_payload.json'), 'w'))
    print('regions: drop', P['reg_drop'], [(f, rg.at[f, 'nome']) for f in P['reg_drop']])
    print('new', len(keep_new), [(p['name'], round(p['x'], 1), round(p['y'], 1)) for p in keep_new])
    print('not caused by the move, left alone:', skipped)

elif CMD == 'vtx':
    # After writing ponti_payload.json: insert the two ends of each bridge section as vertices of the upstream nodestring and of the
    # breakline under it (UNDER), so that section, nodestring and breakline coincide exactly. Without this the ends sit ~1e-10 m off the
    # lines and the planar graph gets zero-area faces. Geometry is unchanged (Hausdorff distance < 1e-8 m, checked).
    WD = sys.argv[3]; blr = rd('breaklines_50m'); out = {'bl': {}, 'bd': {}}
    def insert(C, pts):
        C = [list(map(float, c)) for c in C]
        for p in pts:
            if min(np.hypot(c[0] - p[0], c[1] - p[1]) for c in C) < 1e-6: continue
            s = LineString(C).project(Point(p)); acc = 0
            for i in range(len(C) - 1):
                seg = np.hypot(C[i + 1][0] - C[i][0], C[i + 1][1] - C[i][1])
                if acc + seg >= s: break
                acc += seg
            C.insert(i + 1, list(map(float, p)))
        return C
    blr = blr[blr.geometry.notna() & ~blr.geometry.is_empty]
    for sec, ns in BRIDGES:
        S = co(bd[bd.nome == sec].geometry.iloc[0]); mf = int(bd.index[bd.nome == ns][0]); m = bd.at[mf, 'geometry']
        # the breakline laid on the nodestring (same test as in prep)
        b = [int(f) for f, g in blr.geometry.items() if g.intersection(m.buffer(0.05)).length > 0.9 * m.length]
        assert len(b) == 1, (ns, b); b = b[0]
        for key, fid, g in (('bl', b, blr.at[b, 'geometry']), ('bd', mf, bd.at[mf, 'geometry'])):
            new = insert(co(g), S)
            assert LineString(new).hausdorff_distance(g) < 1e-8
            if len(new) > len(co(g)): out[key][str(fid)] = new
        print(sec, ns, 'breakline', b)
    json.dump(out, open(os.path.join(WD, 'work', 'ponti_vtx.json'), 'w'))
    print('written', os.path.join(WD, 'work', 'ponti_vtx.json'), 'bl', len(out['bl']), 'bd', len(out['bd']))
