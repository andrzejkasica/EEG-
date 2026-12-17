"""c5: P-10 geometry/clearance checks + P-9 via check (base3 vs work3)."""
import sys, os, math, json, fnmatch
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np
import vlib as V
import gerber as GB

B = V.Board(sys.argv[1]); W = V.Board(sys.argv[2]); pro = json.load(open(sys.argv[3]))
ns = pro['net_settings']
cls = {c['name']: c for c in ns['classes']}
def clr(net):
    m = [p['netclass'] for p in ns['netclass_patterns'] if fnmatch.fnmatchcase(net, p['pattern'])]
    vals = [cls[c]['clearance'] for c in m if cls[c].get('clearance') is not None]
    return max(vals) if vals else cls['Default']['clearance']

NETS = ['SPI1_SCK', 'SPI1_MISO', 'SPI1_MOSI', 'GND']
def endpoints_report(bd, net):
    segs = [s for s in bd.segs if s['net'] == net]
    vias = [v for v in bd.vias if v['net'] == net]
    pads = [p for p in bd.pads() if p['net'] == net]
    dang = []; tj = []
    for s in segs:
        for e in (s['a'], s['b']):
            ok = False
            for o in segs:
                if o is s or o['layer'] != s['layer']: continue
                if math.hypot(e[0] - o['a'][0], e[1] - o['a'][1]) < 1e-4 or math.hypot(e[0] - o['b'][0], e[1] - o['b'][1]) < 1e-4:
                    ok = True; break
            if not ok:
                for v in vias:
                    if math.hypot(e[0] - v['x'], e[1] - v['y']) < 1e-4:
                        ok = True; break
            if not ok:
                for p in pads:
                    if V.pad_on_layer(p, s['layer']) and V.core_dist(V.pad_core(p), np.array(e[0]), np.array(e[1])) <= 1e-6:
                        ok = True; break
            if not ok:
                on_mid = [o['uuid'][:8] for o in segs if o is not s and o['layer'] == s['layer'] and GB.pt_seg(e[0], e[1], *o['a'], *o['b']) < 1e-4]
                (tj if on_mid else dang).append((s['layer'], e, s['uuid'][:8], on_mid))
    short = [(s['layer'], s['a'], s['b'], round(math.hypot(s['b'][0] - s['a'][0], s['b'][1] - s['a'][1]), 4), s['uuid'][:8]) for s in segs
             if math.hypot(s['b'][0] - s['a'][0], s['b'][1] - s['a'][1]) < 0.1]
    return dict(n_segs=len(segs), dangling=dang, t_junction=tj, short=short)

out = {}
for net in NETS:
    rb, rw = endpoints_report(B, net), endpoints_report(W, net)
    out[net] = dict(base=rb, work=rw)
    print('==', net, 'segs %d -> %d' % (rb['n_segs'], rw['n_segs']))
    print('   dangling base:', rb['dangling']); print('   dangling work:', rw['dangling'])
    print('   T-junction base:', rb['t_junction']); print('   T-junction work:', rw['t_junction'])
    print('   short(<0.1) base:', rb['short']); print('   short(<0.1) work:', rw['short'])

# clearance of changed copper
def item_clear(bd, core, layer_set, net, exclude_uuid=()):
    """min (edge distance - required) to other-net copper on layers in layer_set."""
    res = []
    c_me = clr(net)
    cx, cy = core[0], core[1]
    for p in bd.pads():
        if p['net'] == net: continue
        lays = [l for l in layer_set if V.pad_on_layer(p, l)]
        if not lays: continue
        if math.hypot(p['x'] - cx, p['y'] - cy) > 4: continue
        # sample my core outline: distance from my core centre-line points to pad, minus my radius
        d = core_core(core, V.pad_core(p))
        res.append((round(d, 3), round(d - max(c_me, clr(p['net'])), 3), 'pad %s.%s [%s] %s' % (p['ref'], p['num'], p['net'], lays)))
    for s in bd.segs:
        if s['net'] == net or s['layer'] not in layer_set or s['uuid'] in exclude_uuid: continue
        if GB.pt_seg(cx, cy, *s['a'], *s['b']) > 4: continue
        d = core_core(core, V.seg_core(s))
        res.append((round(d, 3), round(d - max(c_me, clr(s['net'])), 3), 'seg %s [%s] %s %s-%s w%.2f' % (s['uuid'][:8], s['net'], s['layer'], s['a'], s['b'], s['w'])))
    for v in bd.vias:
        if v['net'] == net: continue
        if math.hypot(v['x'] - cx, v['y'] - cy) > 4: continue
        d = core_core(core, V.via_core(v))
        res.append((round(d, 3), round(d - max(c_me, clr(v['net'])), 3), 'via (%.3f,%.3f) [%s] %.2f' % (v['x'], v['y'], v['net'], v['size'])))
    res.sort(key=lambda r: r[1])
    return res[:6]

def core_pts(core, n=200):
    cx, cy, ang, a, b, r = core
    t = math.radians(ang); c, s = math.cos(t), math.sin(t)
    pts = []
    # points on the core (segment or rect) centre set: grid over the rect
    for i in range(n + 1):
        for j in range(3 if b > 0 else 1):
            u = -a + 2 * a * i / n; v = (-b + 2 * b * j / 2) if b > 0 else 0.0
            pts.append((cx + u * c + v * s, cy - u * s + v * c))
    return np.array(pts), r

def core_core(c1, c2):
    P, r1 = core_pts(c1)
    d = V.core_dist(c2, P[:, 0], P[:, 1])
    return float(d.min()) - r1

segs_by = {s['uuid']: s for s in W.segs}
vias_by = {v['uuid']: v for v in W.vias}
print('\n== clearances of changed copper (work3): (edge distance, margin vs max netclass clearance, item)')
sck = segs_by['69fdc362-cf87-4f63-a10d-7b9c0a93ad2c']
print('SCK seg', sck['net'], sck['layer'], sck['a'], sck['b'], 'w', sck['w'])
for r in item_clear(W, V.seg_core(sck), [sck['layer']], sck['net']): print('   ', r)
miso_v = vias_by['d0c2f636-1b12-4ce5-ba16-19887140888d']
print('MISO via', miso_v['net'], miso_v['x'], miso_v['y'], miso_v['size'], miso_v['drill'], miso_v['layers'])
for r in item_clear(W, V.via_core(miso_v), ['F.Cu', 'In1.Cu', 'In2.Cu', 'B.Cu'], miso_v['net']): print('   ', r)
mb = segs_by['2bafefaf-c58d-4dd0-8906-b8e899f5f84d']
print('MISO B seg', mb['net'], mb['layer'], mb['a'], mb['b'], 'w', mb['w'])
for r in item_clear(W, V.seg_core(mb), [mb['layer']], mb['net']): print('   ', r)
# MISO tracks ending at via centre
for s in W.segs:
    if s['net'] == 'SPI1_MISO' and (math.hypot(s['a'][0] - miso_v['x'], s['a'][1] - miso_v['y']) < 1e-4 or math.hypot(s['b'][0] - miso_v['x'], s['b'][1] - miso_v['y']) < 1e-4):
        print('   ends on MISO via:', s['uuid'][:8], s['layer'], s['a'], s['b'], 'len %.3f' % math.hypot(s['b'][0] - s['a'][0], s['b'][1] - s['a'][1]))
        for r in item_clear(W, V.seg_core(s), [s['layer']], s['net'])[:3]: print('       ', r)
# hole clearances for moved via: hole to other-net copper and hole-to-hole
print('MISO via hole: min hole edge -> other copper / other holes')
hr = miso_v['drill'] / 2
hh = min((math.hypot(v['x'] - miso_v['x'], v['y'] - miso_v['y']) - hr - v['drill'] / 2, (v['x'], v['y'], v['net'])) for v in W.vias if v is not miso_v)
print('   hole-to-hole', round(hh[0], 3), hh[1])
for p in W.pads():
    if p['type'] == 'thru_hole' and math.hypot(p['x'] - miso_v['x'], p['y'] - miso_v['y']) < 3:
        print('   THT pad near', p['ref'], p['num'])
hc = []
for s in W.segs:
    if s['net'] != 'SPI1_MISO':
        d = GB.pt_seg(miso_v['x'], miso_v['y'], *s['a'], *s['b']) - s['w'] / 2 - hr
        if d < 1: hc.append((round(d, 3), s['uuid'][:8], s['net'], s['layer']))
for p in W.pads():
    if p['net'] != 'SPI1_MISO' and math.hypot(p['x'] - miso_v['x'], p['y'] - miso_v['y']) < 3:
        d = float(V.core_dist(V.pad_core(p), np.array(miso_v['x']), np.array(miso_v['y']))) - hr
        hc.append((round(d, 3), '%s.%s' % (p['ref'], p['num']), p['net'], 'pad'))
print('   hole-to-copper (min_hole_clearance 0.25):', sorted(hc)[:4])
# via vs B.Cu run line
print('   MISO via sits on B seg start:', mb['a'] == (miso_v['x'], miso_v['y']))

# P-9
print('\n== P-9 via at (146.05,121.45)')
for bd, nm in ((B, 'base3'), (W, 'work3')):
    vv = [v for v in bd.vias if math.hypot(v['x'] - 146.05, v['y'] - 121.45) < 0.01]
    print(nm, [(v['x'], v['y'], v['size'], v['drill'], v['net'], v['layers'], v['uuid']) for v in vv])
    for v in vv:
        for z in bd.zones:
            if z['net'] != v['net'] or z['keepout']: continue
            for lay, pts in z['fills']:
                G = V.Grid(v['x'] - 0.5, v['y'] - 0.5, v['x'] + 0.5, v['y'] + 0.5, 0.01)
                M = G.poly(pts)
                D = G.zeros(); G.paint_core(D, V.via_core(v), 0.0)
                if (M & D).any():
                    print('   in fill of', z['name'], lay, 'overlap px', int((M & D).sum()), 'of', int(D.sum()), 'priority', z['priority'])
        print('   clearances:', item_clear(bd, V.via_core(v), ['F.Cu', 'In1.Cu', 'In2.Cu', 'B.Cu'], v['net'])[:4])
json.dump(out, open(sys.argv[4], 'w'), indent=1, default=str)
