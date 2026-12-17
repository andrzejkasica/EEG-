r"""d4c (iter3b copy of iter3 c3c, thermal set = effective thermal pads only): vector-exact margin of each spoke test point against testAreas = opening(Fe \ K, r).
depth(p) = max_{|c-p|<=r} D(c) - r, with D(c) = distance from c to the complement of (Fe \ K):
   min( dist to base-fill boundary [if inside fill, else negative],
        core_dist(foreign item) - 0.25, core_dist(same-net thermal pad) - gap )
depth > 0: test point inside testAreas (spoke kept), depth < 0: outside (spoke dropped).
"""
import sys, os, math, json
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np
import vlib as V

B = V.Board(sys.argv[1]); W = V.Board(sys.argv[2])
rows = json.load(open(sys.argv[3]))
sel = sys.argv[4].split(',') if len(sys.argv) > 4 and sys.argv[4] != 'all' else None
OUT = sys.argv[5] if len(sys.argv) > 5 else None
LAYER = 'F.Cu'; EPS = 0.04 + 0.005  # KiCad: epsilon = maxError + 0.038 ~ 0.043; use 0.045 (also report 0.04 / 0.005)

def zone(bd, name):
    return [z for z in bd.zones if z['name'] == name][0]

results = []
for ZN in ('F_GND', 'F_GND_PRI'):
    zb = zone(B, ZN); zw = zone(W, ZN)
    net = zw['net']; gap = zw['tgap']; mt = zw['min_thickness']; clr = zw['clearance']
    r_open = mt / 2 - 0.001
    fills = [np.array(pts) for lay, pts in zb['fills'] if lay == LAYER]
    same = [p for p in W.pads() if V.pad_on_layer(p, LAYER) and p['net'] == net]
    foreign = [V.pad_core(p) for p in W.pads() if V.pad_on_layer(p, LAYER) and p['net'] != net] + \
              [V.seg_core(s) for s in W.segs if s['layer'] == LAYER and s['net'] != net] + \
              [V.via_core(v) for v in W.vias if v['net'] != net]
    def D(X, Y, cx, cy):
        # restrict items to a 2 mm neighbourhood
        out = np.full(X.shape, 9.0)
        for core in foreign:
            if abs(core[0] - cx) > 3 or abs(core[1] - cy) > 3: continue
            out = np.minimum(out, V.core_dist(core, X, Y) - clr)
        for p in same:
            if abs(p['x'] - cx) > 3 or abs(p['y'] - cy) > 3: continue
            if p['zone_connect'] in (1, 3):   # iter3b: zones solid, only fp/pad-level thermal pads are knocked out
                out = np.minimum(out, V.core_dist(V.pad_core(p), X, Y) - gap)
        # fill boundary: signed distance (positive inside)
        best = np.full(X.shape, 9.0); inside = np.zeros(X.shape, bool)
        for P in fills:
            if P[:, 0].min() > cx + 2 or P[:, 0].max() < cx - 2 or P[:, 1].min() > cy + 2 or P[:, 1].max() < cy - 2: continue
            A = P; Bp = np.roll(P, -1, axis=0)
            # even-odd inside
            for k in range(len(A)):
                pass
            ax, ay, bx, by = A[:, 0], A[:, 1], Bp[:, 0], Bp[:, 1]
            near = (np.minimum(ax, bx) < cx + 1.5) & (np.maximum(ax, bx) > cx - 1.5) & (np.minimum(ay, by) < cy + 1.5) & (np.maximum(ay, by) > cy - 1.5)
            # inside test uses all edges
            Xf, Yf = X.ravel(), Y.ravel()
            ins = np.zeros(Xf.shape, bool)
            cross_mask = (ay[None, :] <= Yf[:, None]) != (by[None, :] <= Yf[:, None])
            with np.errstate(divide='ignore', invalid='ignore'):
                xi = ax[None, :] + (Yf[:, None] - ay[None, :]) * (bx - ax)[None, :] / (by - ay)[None, :]
            ins = ((xi > Xf[:, None]) & cross_mask).sum(axis=1) % 2 == 1
            inside |= ins.reshape(X.shape)
            ex, ey, fx, fy = ax[near], ay[near], bx[near], by[near]
            if len(ex):
                dx, dy = fx - ex, fy - ey
                L2 = dx * dx + dy * dy
                t = np.clip(((Xf[:, None] - ex) * dx + (Yf[:, None] - ey) * dy) / np.where(L2 == 0, 1, L2), 0, 1)
                dd = np.hypot(Xf[:, None] - ex - t * dx, Yf[:, None] - ey - t * dy).min(axis=1)
                best = np.minimum(best, dd.reshape(X.shape))
        sd = np.where(inside, best, -best)
        return np.minimum(out, sd)
    for r in rows:
        if r['zone'] != ZN or 'detail' not in r: continue
        key = '%s.%s' % (r['ref'], r['pad'])
        if sel and key not in sel: continue
        P = [p for p in same if p['ref'] == r['ref'] and p['num'] == r['pad']][0]
        cx_, cy_, ang, a, b, rr = V.pad_core(P)
        circ = P['shape'] == 'circle'
        for d in r['detail']:
            th = math.radians(P['rot'] + d['dir'])
            ux, uy = math.cos(th), -math.sin(th)
            e = rr if circ else ((P['w'] / 2) if d['dir'] in (0, 180) else (P['h'] / 2))
            res = {}
            for eps in (0.005, 0.04, 0.045):
                L = e + gap + eps
                tx, ty = P['x'] + ux * L, P['y'] + uy * L
                g = np.linspace(-r_open, r_open, 41)
                GX, GY = np.meshgrid(tx + g, ty + g)
                m = np.hypot(GX - tx, GY - ty) <= r_open + 1e-9
                Dv = D(GX, GY, tx, ty)
                depth = float((Dv[m]).max() - r_open)
                res[eps] = round(depth, 4)
            results.append(dict(zone=ZN, pad=key, dir=d['dir'], raster_in=d['tp_in'], raster_dist=d['tp_dist'],
                                depth_eps005=res[0.005], depth_eps040=res[0.04], depth_eps045=res[0.045]))
            print('%-9s %-7s dir %3d raster %s d%.3f | depth eps0.005 %+.4f eps0.040 %+.4f eps0.045 %+.4f' % (
                ZN, key, d['dir'], 'IN' if d['tp_in'] else '--', d['tp_dist'], res[0.005], res[0.04], res[0.045]))
if OUT:
    json.dump(results, open(OUT, 'w'), indent=1)
