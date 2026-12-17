r"""c3b: high-resolution local re-run of the KiCad-like spoke model for every thermal pad.
Per pad, window ±(pad half-diag + 1.6 mm), raster res 0.005 mm.
  Fe   = base3 fill (fresh, solid) minus work3 foreign copper ⊕ 0.25
  Ft   = opening(Fe \ ⋃(same-net pad ⊕ gap), min_thickness/2)          ~ KiCad testAreas
  keep = spoke test point (pad bbox edge + gap + 0.04, on the spoke axis) inside Ft
  Fin  = opening(Ft ∪ (kept spoke rects ∩ Fe))                         ~ final fill
  count= kept spoke whose cross-section in Fin is >= min_thickness all along the gap
Also reports the distance from each test point to the nearest Ft pixel (how marginal a miss/hit is).
"""
import sys, json, math, os
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np
import vlib as V

B = V.Board(sys.argv[1]); W = V.Board(sys.argv[2]); OUT = sys.argv[3]

# --- P-6b patch (Fixer): F_GND/F_GND_PRI are solid again; a pad without its own or a
# footprint-level zone_connect inherits the zone's solid connection (KiCad 9 rule).
for _fp in W.fps:
    for _p in _fp['pads']:
        if _p['zone_connect'] is None:
            _p['zone_connect'] = 2
RES = float(sys.argv[4]) if len(sys.argv) > 4 else 0.005
only = set(sys.argv[5].split(',')) if len(sys.argv) > 5 else None
LAYER = 'F.Cu'; EPS = 0.04

def zone(bd, name):
    return [z for z in bd.zones if z['name'] == name][0]

def disc_erode(M, rpx):
    # separable-ish: erode via repeated small discs (r=1 cross+diag) is not exact; use exact offsets on window
    return V.erode(M, rpx)

rows = []
for ZN in ('F_GND', 'F_GND_PRI'):
    zb = zone(B, ZN); zw = zone(W, ZN)
    net = zw['net']; gap = zw['tgap']; bw = zw['twidth']; mt = zw['min_thickness']; clr = zw['clearance']
    fills = [pts for lay, pts in zb['fills'] if lay == LAYER]
    fbb = [(min(x for x, y in p), min(y for x, y in p), max(x for x, y in p), max(y for x, y in p)) for p in fills]
    same = [p for p in W.pads() if V.pad_on_layer(p, LAYER) and p['net'] == net]
    foreign_p = [p for p in W.pads() if V.pad_on_layer(p, LAYER) and p['net'] != net]
    foreign_s = [s for s in W.segs if s['layer'] == LAYER and s['net'] != net]
    foreign_v = [v for v in W.vias if v['net'] != net]
    for P in same:
        if only and '%s.%s' % (P['ref'], P['num']) not in only:
            continue
        zc = P['zone_connect']
        if zc == 2 or zc == 0:
            continue
        half = math.hypot(P['w'], P['h']) / 2 + 1.6
        G = V.Grid(P['x'] - half, P['y'] - half, P['x'] + half, P['y'] + half, RES)
        bb = (P['x'] - half, P['y'] - half, P['x'] + half, P['y'] + half)
        Fb = G.zeros()
        for pts, b in zip(fills, fbb):
            if b[2] < bb[0] or b[0] > bb[2] or b[3] < bb[1] or b[1] > bb[3]:
                continue
            G.poly(pts, Fb)
        if not Fb.any():
            rows.append(dict(zone=ZN, ref=P['ref'], pad=P['num'], x=P['x'], y=P['y'], spokes=0, note='no base fill within window'))
            continue
        Fe = Fb.copy()
        for p in foreign_p:
            G.paint_core(Fe, V.pad_core(p), clr, value=False)
        for s in foreign_s:
            G.paint_core(Fe, V.seg_core(s), clr, value=False)
        for v in foreign_v:
            G.paint_core(Fe, V.via_core(v), clr, value=False)
        K = G.zeros()
        for p in same:
            if p['zone_connect'] in (None, 1, 3):
                G.paint_core(K, V.pad_core(p), gap)
        rpx = (mt / 2 - 0.001) / RES
        Ft0 = Fe & ~K
        Ft = V.dilate(V.erode(Ft0, rpx), rpx) & Ft0
        # spokes of THIS pad and of neighbours (neighbour spokes add copper too; only matters for spoke-to-spoke)
        cx, cy, ang, a, b, r = V.pad_core(P)
        circ = P['shape'] == 'circle'
        tba = P['tba'] if P['tba'] is not None else (45.0 if circ else 90.0)
        dirs = [45, 135, 225, 315] if tba == 45.0 else [0, 90, 180, 270]
        sp = []
        S = G.zeros()
        ys, xs = np.nonzero(Ft)
        for d in dirs:
            th = math.radians(P['rot'] + d)
            ux, uy = math.cos(th), -math.sin(th)
            e = r if circ else ((P['w'] / 2) if d in (0, 180) else (P['h'] / 2))
            L = e + gap + EPS
            tx, ty = cx + ux * L, cy + uy * L
            i = int((tx - G.x0) / RES); j = int((ty - G.y0) / RES)
            inside = bool(Ft[j, i]) if 0 <= j < G.ny and 0 <= i < G.nx else False
            if len(xs):
                dist = float(np.min(np.hypot(G.xs[xs] - tx, G.ys[ys] - ty)))
            else:
                dist = 99.0
            core = (cx + ux * L / 2, cy + uy * L / 2, P['rot'] + d, L / 2, bw / 2, 0.0)
            M = G.zeros(); G.paint_core(M, core, 0.0)
            if inside:
                S |= M & Fe
            sp.append(dict(dir=d, inside=inside, dist_to_fill=round(dist, 3), ux=ux, uy=uy, e=e))
        Fin0 = Ft | S
        Fin = V.dilate(V.erode(Fin0, rpx), rpx) & Fin0
        cnt = 0
        for s in sp:
            s['minw'] = 0.0
            if not s['inside']:
                continue
            ws = []
            for k in range(1, 20):
                t = s['e'] + gap * k / 20.0
                px, py = P['x'] + s['ux'] * t, P['y'] + s['uy'] * t
                n = 0
                qs = np.arange(-bw / 2 - 0.1, bw / 2 + 0.1 + 1e-9, RES)
                for q in qs:
                    qx, qy = px - s['uy'] * q, py + s['ux'] * q
                    i = int((qx - G.x0) / RES); j = int((qy - G.y0) / RES)
                    n += bool(Fin[j, i])
                ws.append(n * RES)
            s['minw'] = round(min(ws), 3)
            if s['minw'] >= mt - 0.01:
                cnt += 1
        rows.append(dict(zone=ZN, ref=P['ref'], pad=P['num'], x=round(P['x'], 3), y=round(P['y'], 3), shape=P['shape'],
                         type=P['type'], spokes=cnt,
                         detail=[dict(dir=s['dir'], tp_in=s['inside'], tp_dist=s['dist_to_fill'], minw=s['minw']) for s in sp]))
json.dump(rows, open(OUT, 'w'), indent=1)
for r in sorted(rows, key=lambda q: (q['spokes'], q['ref'], q['pad'])):
    print('%-9s %-5s %-4s (%8.3f,%8.3f) spokes=%d  %s %s' % (r['zone'], r['ref'], r['pad'], r['x'], r['y'], r['spokes'],
          ' '.join('%d:%s d%.3f w%.2f' % (d['dir'], 'IN' if d['tp_in'] else '--', d['tp_dist'], d['minw']) for d in r.get('detail', [])), r.get('note', '')))
