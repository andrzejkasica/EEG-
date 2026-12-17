r"""d4 (iter3b): post-refill thermal-spoke estimate for P-6b (F_GND / F_GND_PRI solid, footprint/pad zone_connect overrides).

Effective connection per same-net F.Cu pad = pad zone_connect -> footprint zone_connect -> zone connect_pads
(KiCad 9 enum: 0 none, 1 thermal, 2 solid, 3 thermal for PTH only).

Model (Verifier's own, extends iter3 c3/c3b):
  Fb  = fresh base3 fill of the pour (user-refilled, solid)
  Fe  = Fb minus work3 foreign-net F.Cu copper (+zone clearance)            -> catches P-10
  K   = union(thermal pad (+) thermal_gap)  over pads whose EFFECTIVE mode is thermal
  Ft  = opening(Fe \ K, min_thickness/2)                                    ~ KiCad testAreas
  per thermal pad, local raster 0.005 mm:
     spoke kept   <=> test point (pad-local bbox edge + gap + 0.04, on the spoke axis) in Ft
     spoke width  = min cross-section of opening(Ft | kept spokes) along the gap; counted if >= min_thickness - 0.01
  global raster 0.025 mm: spokes drawn from pad edge - 0.05 to the test point (NOT through the pad centre, so a pad's
     spokes do not join each other); island test = spoke end in a component of Final|tracks|vias that holds a
     same-net via or touches a same-net THT pad other than this one.
  manual spoke = same-net F.Cu track with one end strictly inside the pad and the other end in the estimated fill.
  connectivity  = every same-net F.Cu pad (solid or thermal): is its component (fill|tracks|vias|pads|spokes) anchored
     (holds a via or a THT pad)?  Compared base3 (fresh fill) vs work3 (estimate).
"""
import sys, json, math, os
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np
import vlib as V

B = V.Board(sys.argv[1]); W = V.Board(sys.argv[2]); OUT = sys.argv[3]
os.makedirs(OUT, exist_ok=True)
LAYER = 'F.Cu'; EPS = 0.04; HR = 0.005
G = V.Grid(res=0.025); res = G.res

def zone(bd, name):
    return [z for z in bd.zones if z['name'] == name][0]

def eff(p, zmode):
    zc = p['zone_connect']  # vlib: pad-level, else footprint-level, else None
    if zc is None:
        return zmode
    return {0: 'none', 1: 'thermal', 2: 'solid', 3: 'thermal' if p['type'] == 'thru_hole' else 'solid'}[zc]

def raw_src(bd, p):
    for fp in bd.fps:
        if fp['ref'] == p['ref']:
            for pn in V.kids(fp['node'], 'pad'):
                if str(pn[1]) == p['num'] and V.kid(pn, 'zone_connect') is not None:
                    return 'pad'
            return 'footprint' if fp['zone_connect'] is not None else 'zone'

def spoke_dirs(p):
    circ = p['shape'] == 'circle'
    tba = p['tba'] if p['tba'] is not None else (45.0 if circ else 90.0)
    return [45, 135, 225, 315] if tba == 45.0 else [0, 90, 180, 270]

def spoke_geom(p, d, gap):
    cx, cy, ang, a, b, r = V.pad_core(p)
    th = math.radians(p['rot'] + d)
    ux, uy = math.cos(th), -math.sin(th)
    e = r if p['shape'] == 'circle' else ((p['w'] / 2) if d in (0, 180) else (p['h'] / 2))
    return cx, cy, ux, uy, e

report = {}
for ZN in ('F_GND', 'F_GND_PRI'):
    zb = zone(B, ZN); zw = zone(W, ZN)
    assert zb['mode'] == 'solid' and zw['mode'] == 'solid', (zb['mode'], zw['mode'])
    net = zw['net']; gap = zw['tgap']; bw = zw['twidth']; mt = zw['min_thickness']; clr = zw['clearance']
    fills = [pts for lay, pts in zb['fills'] if lay == LAYER]
    fbb = [(min(x for x, y in q), min(y for x, y in q), max(x for x, y in q), max(y for x, y in q)) for q in fills]
    same = [p for p in W.pads() if V.pad_on_layer(p, LAYER) and p['net'] == net]
    for p in same:
        p['eff'] = eff(p, zw['mode']); p['src'] = raw_src(W, p)
    foreign_p = [p for p in W.pads() if V.pad_on_layer(p, LAYER) and p['net'] != net]
    foreign_s = [s for s in W.segs if s['layer'] == LAYER and s['net'] != net]
    foreign_v = [v for v in W.vias if v['net'] != net]
    therm = [p for p in same if p['eff'] == 'thermal']

    # ---------- global rasters ----------
    Fb = G.zeros()
    for q in fills:
        G.poly(q, Fb)
    Fe = Fb.copy()
    for p in foreign_p: G.paint_core(Fe, V.pad_core(p), clr, value=False)
    for s in foreign_s: G.paint_core(Fe, V.seg_core(s), clr, value=False)
    for v in foreign_v: G.paint_core(Fe, V.via_core(v), clr, value=False)
    K = G.zeros()
    for p in therm: G.paint_core(K, V.pad_core(p), gap)
    rpx = (mt / 2) / res
    Ft0 = Fe & ~K
    Ft = V.dilate(V.erode(Ft0, rpx), rpx) & Ft0
    T = G.zeros(); Vm = G.zeros(); PADS = G.zeros(); THT = []
    for s in W.segs:
        if s['layer'] == LAYER and s['net'] == net: G.paint_core(T, V.seg_core(s), 0.0)
    for v in W.vias:
        if v['net'] == net: G.paint_core(Vm, V.via_core(v), 0.0)
    for p in same:
        G.paint_core(PADS, V.pad_core(p), 0.0)
        if p['type'] == 'thru_hole':
            M = G.zeros(); G.paint_core(M, V.pad_core(p), res * 1.5); THT.append((p, M))

    # ---------- local high-res spoke test per thermal pad ----------
    rows = []
    Sall = G.zeros()
    for P in therm:
        half = math.hypot(P['w'], P['h']) / 2 + 1.6
        bb = (P['x'] - half, P['y'] - half, P['x'] + half, P['y'] + half)
        L = V.Grid(*bb, HR)
        lFb = L.zeros()
        for q, b in zip(fills, fbb):
            if b[2] < bb[0] or b[0] > bb[2] or b[3] < bb[1] or b[1] > bb[3]: continue
            L.poly(q, lFb)
        lFe = lFb.copy()
        for p in foreign_p:
            if abs(p['x'] - P['x']) < half + 3 and abs(p['y'] - P['y']) < half + 3: L.paint_core(lFe, V.pad_core(p), clr, value=False)
        for s in foreign_s:
            L.paint_core(lFe, V.seg_core(s), clr, value=False)
        for v in foreign_v:
            if abs(v['x'] - P['x']) < half + 1 and abs(v['y'] - P['y']) < half + 1: L.paint_core(lFe, V.via_core(v), clr, value=False)
        lK = L.zeros()
        for p in therm:
            if abs(p['x'] - P['x']) < half + 3 and abs(p['y'] - P['y']) < half + 3: L.paint_core(lK, V.pad_core(p), gap)
        lr = (mt / 2 - 0.001) / HR
        lFt0 = lFe & ~lK
        lFt = V.dilate(V.erode(lFt0, lr), lr) & lFt0
        ys, xs = np.nonzero(lFt)
        sp = []; lS = L.zeros()
        for d in spoke_dirs(P):
            cx, cy, ux, uy, e = spoke_geom(P, d, gap)
            Lt = e + gap + EPS
            tx, ty = cx + ux * Lt, cy + uy * Lt
            i = int((tx - L.x0) / HR); j = int((ty - L.y0) / HR)
            inside = bool(lFt[j, i]) if (0 <= j < L.ny and 0 <= i < L.nx) else False
            dist = float(np.min(np.hypot(L.xs[xs] - tx, L.ys[ys] - ty))) if len(xs) else 99.0
            if inside:
                core = (cx + ux * Lt / 2, cy + uy * Lt / 2, P['rot'] + d, Lt / 2, bw / 2, 0.0)
                M = L.zeros(); L.paint_core(M, core, 0.0); lS |= M & lFe
            sp.append(dict(dir=d, tp=(tx, ty), inside=inside, tp_dist=round(dist, 3), ux=ux, uy=uy, e=e))
        lFin0 = lFt | lS
        lFin = V.dilate(V.erode(lFin0, lr), lr) & lFin0
        for s in sp:
            s['minw'] = 0.0
            if not s['inside']: continue
            ws = []
            for k in range(1, 20):
                t = s['e'] + gap * k / 20.0
                px, py = P['x'] + s['ux'] * t, P['y'] + s['uy'] * t
                n = 0
                for q in np.arange(-bw / 2 - 0.1, bw / 2 + 0.1 + 1e-9, HR):
                    qx, qy = px - s['uy'] * q, py + s['ux'] * q
                    i = int((qx - L.x0) / HR); j = int((qy - L.y0) / HR)
                    n += bool(lFin[j, i])
                ws.append(n * HR)
            s['minw'] = round(min(ws), 3)
            s['wide_ok'] = s['minw'] >= mt - 0.01
            if s['wide_ok']:
                # global outer spoke piece: pad edge - 0.05 .. test point
                d0, d1 = s['e'] - 0.05, s['e'] + gap + EPS
                mid = (d0 + d1) / 2
                core = (P['x'] + s['ux'] * mid, P['y'] + s['uy'] * mid, P['rot'] + s['dir'], (d1 - d0) / 2, bw / 2, 0.0)
                M = G.zeros(); G.paint_core(M, core, 0.0); Sall |= M & (Fe | PADS)
        # nearest base fill to the pad edge (fill contact)
        core = V.pad_core(P)
        if lFb.any():
            YY, XX = np.meshgrid(L.ys, L.xs, indexing='ij')
            dd = V.core_dist(core, XX[lFb], YY[lFb])
            near_fill = float(dd.min())
        else:
            near_fill = 99.0
        rows.append(dict(P=P, sp=sp, near_fill=round(max(near_fill, 0.0), 3)))

    Final0 = Ft | Sall
    Final = V.dilate(V.erode(Final0, rpx), rpx) & Final0
    Final |= Sall & PADS
    L2 = V.label(Final | T | Vm)
    via_labs = set(np.unique(L2[Vm]).tolist()) - {0}
    tht_labs = {id(p): set(np.unique(L2[M]).tolist()) - {0} for p, M in THT}
    out_rows = []
    for r in rows:
        P = r['P']; core = V.pad_core(P)
        anc = set(via_labs)
        for p, M in THT:
            if p is not P: anc |= tht_labs[id(p)]
        n_ok = n_isl = 0
        for s in r['sp']:
            s['anch'] = False
            if s['inside'] and s.get('wide_ok'):
                tx, ty = s['tp']
                i = int((tx - G.x0) / res); j = int((ty - G.y0) / res)
                lab = set(np.unique(L2[j-1:j+2, i-1:i+2]).tolist()) - {0}
                s['anch'] = bool(lab & anc)
                n_ok += s['anch']; n_isl += (not s['anch'])
        manual = []
        for s in W.segs:
            if s['layer'] != LAYER or s['net'] != net: continue
            d0 = float(V.core_dist(core, np.array(s['a'][0]), np.array(s['a'][1])))
            d1 = float(V.core_dist(core, np.array(s['b'][0]), np.array(s['b'][1])))
            if min(d0, d1) < 0 and max(d0, d1) > 0:
                fx, fy = s['b'] if d0 < d1 else s['a']
                i = int((fx - G.x0) / res); j = int((fy - G.y0) / res)
                infill = bool(Final[j, i])
                lab = set(np.unique(L2[j-1:j+2, i-1:i+2]).tolist()) - {0}
                manual.append(dict(uuid=s['uuid'][:8], far=[fx, fy], w=s['w'], in_fill=infill, far_anchored=bool(lab & anc)))
        n_man = sum(1 for m in manual if m['in_fill'])
        out_rows.append(dict(ref=P['ref'], pad=P['num'], net=net, zone=ZN, x=round(P['x'], 3), y=round(P['y'], 3),
                             type=P['type'], shape=P['shape'], src=P['src'], eff=P['eff'],
                             spokes=n_ok, spokes_to_island=n_isl, manual=n_man, total=n_ok + n_man,
                             near_base_fill=r['near_fill'],
                             detail=[dict(dir=s['dir'], tp_in=s['inside'], tp_dist=s['tp_dist'], minw=s['minw'], anch=s['anch']) for s in r['sp']],
                             tracks=manual))

    # ---------- connectivity of every same-net F.Cu pad: base3 vs work3 estimate ----------
    def comp_state(FILL, segs, vias):
        Tm = G.zeros(); Vv = G.zeros()
        for s in segs:
            if s['layer'] == LAYER and s['net'] == net: G.paint_core(Tm, V.seg_core(s), 0.0)
        for v in vias:
            if v['net'] == net: G.paint_core(Vv, V.via_core(v), 0.0)
        C = FILL | Tm | Vv | PADS
        Lc = V.label(C)
        anc = set(np.unique(Lc[Vv]).tolist()) | {l for p, M in THT for l in np.unique(Lc[M]).tolist()}
        anc.discard(0)
        st = {}
        for p in same:
            M = G.zeros(); G.paint_core(M, V.pad_core(p), 0.0)
            labs = set(np.unique(Lc[M]).tolist()) - {0}
            st['%s.%s' % (p['ref'], p['num'])] = bool(labs & anc) or p['type'] == 'thru_hole'
        return st
    base_state = comp_state(Fb, B.segs, B.vias)
    work_state = comp_state(Final, W.segs, W.vias)
    lost = [k for k in base_state if base_state[k] and not work_state.get(k, False)]
    never = [k for k in base_state if not base_state[k]]
    # pixels changed by P-6b around non-thermal pads (sanity: solid pads untouched)
    chg = (Fe & ~Final)
    solid_touched = []
    for p in same:
        if p['eff'] != 'thermal':
            M = G.zeros(); G.paint_core(M, V.pad_core(p), 1.0)
            n = int((M & chg & ~K).sum())   # change outside any thermal knockout (opening artefacts)
            nk = int((M & K).sum())
            if nk or n > 4:
                solid_touched.append(dict(pad='%s.%s' % (p['ref'], p['num']), K_px_within_1mm=nk, other_changed_px=n))
    report[ZN] = dict(net=net, gap=gap, bridge=bw, min_thickness=mt, n_same=len(same),
                      modes={m: sum(1 for p in same if p['eff'] == m) for m in ('thermal', 'solid', 'none')},
                      thermal_pads=out_rows, lost_connection=lost, unanchored_in_base3=never,
                      solid_pads_near_change=solid_touched,
                      solid_list=sorted('%s.%s(%s)' % (p['ref'], p['num'], p['src']) for p in same if p['eff'] == 'solid'))
json.dump(report, open(os.path.join(OUT, 'd4_spokes.json'), 'w'), indent=1, default=str)
for ZN, r in report.items():
    print('==', ZN, r['net'], 'gap', r['gap'], 'bridge', r['bridge'], 'min_th', r['min_thickness'], 'pads', r['n_same'], r['modes'])
    hist = {}
    for x in r['thermal_pads']:
        hist[x['total']] = hist.get(x['total'], 0) + 1
    print('   totals histogram', dict(sorted(hist.items())))
    for x in sorted(r['thermal_pads'], key=lambda q: (q['total'], q['ref'], q['pad'])):
        print('   %-4s %-4s (%7.3f,%7.3f) %-9s src=%-9s spokes=%d isl=%d man=%d TOTAL=%d nearfill=%.3f | %s | %s' % (
            x['ref'], x['pad'], x['x'], x['y'], x['type'], x['src'], x['spokes'], x['spokes_to_island'], x['manual'], x['total'], x['near_base_fill'],
            ' '.join('%d:%s%.3f/w%.3f%s' % (d['dir'], 'T' if d['tp_in'] else '-', d['tp_dist'], d['minw'], '+' if d['anch'] else '') for d in x['detail']),
            ','.join('%s%s' % (t['uuid'], 'F' if t['in_fill'] else 'x') for t in x['tracks'])))
    print('   LOST connection vs base3:', r['lost_connection'])
    print('   unanchored already in base3 (F.Cu only view):', r['unanchored_in_base3'])
    print('   solid pads near thermal knockouts / changed fill:', r['solid_pads_near_change'])
