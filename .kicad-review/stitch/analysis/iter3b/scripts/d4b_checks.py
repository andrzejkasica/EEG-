"""d4b (iter3b): (a) the 6 pads P-6 broke: effective mode in work3 and distance to the nearest P-6b thermal knockout;
(b) solid pads within 1 mm of a thermal knockout: F fill contact base3 vs estimate;
(c) U7.2 / U7.4: fill contact per copper layer (fresh base3 fills, all inner/bottom zones already thermal) + tracks/vias."""
import sys, json, math, os
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np
import vlib as V

B = V.Board(sys.argv[1]); W = V.Board(sys.argv[2]); OUT = sys.argv[3]
res = 0.005
zones = {z['name']: z for z in W.zones}
zmode = {'F_GND': 'solid', 'F_GND_PRI': 'solid'}
def eff(p):
    zc = p['zone_connect']
    if zc is None: return 'zone(solid on F)'
    return {0: 'none', 1: 'thermal', 2: 'solid', 3: 'thermal-PTH'}[zc]
pads = {('%s.%s' % (p['ref'], p['num'])): p for p in W.pads()}
fpads = [p for p in W.pads() if V.pad_on_layer(p, 'F.Cu') and p['net'] in ('GND', 'GND_PRI')]
therm = [p for p in fpads if p['zone_connect'] in (1, 3)]
out = {}
# (a)
a = []
for k in ('U1.18', 'C4.2', 'C3.2', 'C8.2', 'C14.2', 'U9.15', 'C6.2'):
    p = pads[k]
    core = V.pad_core(p)
    dmin = 99; who = None
    for t in therm:
        if t['net'] != p['net']: continue
        # edge-to-edge distance between pad and thermal pad knockout (t (+) 0.4): sample p outline
        cx, cy, ang, aa, bb, r = core
        th = np.linspace(0, 2 * math.pi, 720)
        # points on p's outline: approximate by sampling a box grid and keeping |dist|<res
        xs = np.arange(p['x'] - 2, p['x'] + 2, 0.01); ys = np.arange(p['y'] - 2, p['y'] + 2, 0.01)
        X, Y = np.meshgrid(xs, ys)
        inP = V.core_dist(core, X, Y) <= 0
        d = V.core_dist(V.pad_core(t), X[inP], Y[inP]) - 0.4
        if d.min() < dmin: dmin = float(d.min()); who = '%s.%s' % (t['ref'], t['num'])
    a.append(dict(pad=k, net=p['net'], fp_zone_connect=[f for f in W.fps if f['ref'] == p['ref']][0]['zone_connect'],
                  pad_zone_connect=p['zone_connect'], effective=eff(p), nearest_thermal_knockout=who,
                  dist_to_knockout_mm=round(dmin, 3) if who else None))
out['a_previously_broken'] = a

# (b) fill contact ring of solid pads near knockouts: ring = pad (+) 0.03 minus pad
def ring_contact(p, FILL, G):
    M1 = G.zeros(); G.paint_core(M1, V.pad_core(p), 0.03); M0 = G.zeros(); G.paint_core(M0, V.pad_core(p), 0.0)
    ring = M1 & ~M0
    return float((ring & FILL).sum() / max(ring.sum(), 1))
b = []
for k in ('C7.2', 'C22.2', 'U3.51', 'Y1.4', 'U1.18', 'C4.2', 'C3.2', 'C8.2', 'C14.2', 'U9.15'):
    p = pads[k]
    zn = 'F_GND' if p['net'] == 'GND' else 'F_GND_PRI'
    zb = [z for z in B.zones if z['name'] == zn][0]; zw = zones[zn]
    half = 2.5
    G = V.Grid(p['x'] - half, p['y'] - half, p['x'] + half, p['y'] + half, res)
    Fb = G.zeros()
    for lay, pts in zb['fills']:
        if lay == 'F.Cu': G.poly(pts, Fb)
    Fe = Fb.copy()
    for q in W.pads():
        if V.pad_on_layer(q, 'F.Cu') and q['net'] != p['net'] and abs(q['x'] - p['x']) < 6 and abs(q['y'] - p['y']) < 6:
            G.paint_core(Fe, V.pad_core(q), zw['clearance'], value=False)
    for s in W.segs:
        if s['layer'] == 'F.Cu' and s['net'] != p['net']: G.paint_core(Fe, V.seg_core(s), zw['clearance'], value=False)
    for v in W.vias:
        if v['net'] != p['net'] and abs(v['x'] - p['x']) < 4 and abs(v['y'] - p['y']) < 4: G.paint_core(Fe, V.via_core(v), zw['clearance'], value=False)
    K = G.zeros()
    for t in therm:
        if t['net'] == p['net'] and abs(t['x'] - p['x']) < 6 and abs(t['y'] - p['y']) < 6: G.paint_core(K, V.pad_core(t), zw['tgap'])
    r = (zw['min_thickness'] / 2 - 0.001) / res
    F0 = Fe & ~K
    Ft = V.dilate(V.erode(F0, r), r) & F0
    b.append(dict(pad=k, effective=eff(p), ring_fill_base3=round(ring_contact(p, Fb, G), 3), ring_fill_est=round(ring_contact(p, Ft | (Fe & ~K & False), G), 3),
                  ring_knocked_out=round(ring_contact(p, K, G), 3)))
out['b_solid_near_knockout'] = b

# (c) U7.2 / U7.4 per layer
c = []
for k in ('U7.2', 'U7.4'):
    p = pads[k]
    row = dict(pad=k, net=p['net'], type=p['type'], layers=p['layers'], size=[p['w'], p['h']], shape=p['shape'], drill=p['drill'], per_layer={})
    half = 2.5
    G = V.Grid(p['x'] - half, p['y'] - half, p['x'] + half, p['y'] + half, res)
    core = V.pad_core(p)
    for lay in ('F.Cu', 'In1.Cu', 'In2.Cu', 'B.Cu'):
        zs = [z for z in B.zones if not z['keepout'] and z['net'] == p['net'] and lay in z['layers']]
        F = G.zeros()
        for z in zs:
            for l2, pts in z['fills']:
                if l2 == lay: G.poly(pts, F)
        # contact ring just outside the pad
        M1 = G.zeros(); G.paint_core(M1, core, 0.03); M0 = G.zeros(); G.paint_core(M0, core, 0.0)
        ring = M1 & ~M0
        # number of separate contact arcs on the ring (angular runs)
        jj, ii = np.nonzero(ring & F)
        ang = np.sort(np.degrees(np.arctan2(-(G.ys[jj] - p['y']), G.xs[ii] - p['x'])) % 360) if len(jj) else np.array([])
        arcs = 0
        if len(ang):
            gaps = np.diff(np.concatenate([ang, [ang[0] + 360]]))
            arcs = int((gaps > 5).sum()) or 1
        # nearest fill to pad edge
        if F.any():
            YY, XX = np.meshgrid(G.ys, G.xs, indexing='ij')
            nd = float(max(V.core_dist(core, XX[F], YY[F]).min(), 0))
        else:
            nd = None
        trk = [s['uuid'][:8] for s in W.segs if s['layer'] == lay and s['net'] == p['net'] and
               min(V.core_dist(core, np.array(s['a'][0]), np.array(s['a'][1])), V.core_dist(core, np.array(s['b'][0]), np.array(s['b'][1]))) < 0]
        row['per_layer'][lay] = dict(zones=[(z['name'], z['mode'], z['tgap'], z['twidth']) for z in zs], ring_contact_frac=round(float((ring & F).sum() / ring.sum()), 3),
                                     contact_arcs=arcs, nearest_fill_mm=None if nd is None else round(nd, 3), tracks=trk)
    row['vias_in_pad'] = [v['uuid'][:8] for v in W.vias if v['net'] == p['net'] and V.core_dist(core, np.array(v['x']), np.array(v['y'])) < 0]
    c.append(row)
out['c_U7'] = c
json.dump(out, open(os.path.join(OUT, 'd4b_checks.json'), 'w'), indent=1, default=str)
print(json.dumps(out, indent=1, default=str))
