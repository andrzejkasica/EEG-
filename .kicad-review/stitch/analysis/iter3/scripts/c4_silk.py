"""c4: P-7 silk check on kicad-cli F.SilkS gerbers (base3 vs work3)."""
import sys, os, math, json
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np
import vlib as V
import gerber as GB

base_g = GB.read(sys.argv[1]); work_g = GB.read(sys.argv[2]); W = V.Board(sys.argv[3]); B = V.Board(sys.argv[4])
edge = GB.read(sys.argv[5])
bs = set(base_g['strokes']); ws = set(work_g['strokes'])
added = [s for s in work_g['strokes'] if s not in bs]; removed = [s for s in base_g['strokes'] if s not in ws]
print('silk strokes base %d work %d; added %d removed %d; regions %d/%d; flashes %d/%d' % (
    len(base_g['strokes']), len(work_g['strokes']), len(added), len(removed),
    len(base_g['regions']), len(work_g['regions']), len(base_g['flashes']), len(work_g['flashes'])))
print('regions identical:', sorted(map(tuple, base_g['regions'])) == sorted(map(tuple, work_g['regions'])))

def cluster(strokes):
    groups = {'R34': [], 'J3': [], 'other': []}
    for s in strokes:
        cx, cy = (s[0] + s[2]) / 2, (s[1] + s[3]) / 2
        if 160 < cx < 168 and 135 < cy < 140:
            groups['R34'].append(s)
        elif 122 < cx < 128 and 99 < cy < 105:
            groups['J3'].append(s)
        else:
            groups['other'].append(s)
    return groups
ga, gr = cluster(added), cluster(removed)
print({k: len(v) for k, v in ga.items()}, {k: len(v) for k, v in gr.items()})

def bbox(strokes):
    xs = [v for s in strokes for v in (s[0], s[2])]; ys = [v for s in strokes for v in (s[1], s[3])]
    w = max(s[4] for s in strokes) / 2
    return (round(min(xs) - w, 3), round(min(ys) - w, 3), round(max(xs) + w, 3), round(max(ys) + w, 3))

def sample(s, step=0.01):
    n = max(1, int(math.hypot(s[2] - s[0], s[3] - s[1]) / step))
    return [(s[0] + (s[2] - s[0]) * k / n, s[1] + (s[3] - s[1]) * k / n) for k in range(n + 1)]

pads_mask = []
for p in W.pads():
    if 'F.Mask' in p['layers'] or '*.Mask' in p['layers']:
        fpn = None
        pads_mask.append(p)
fp_margin = {}
for fp in W.fps:
    m = V.kid(fp['node'], 'solder_mask_margin')
    if m: fp_margin[fp['ref']] = float(m[1])
res = {}
other_work = [s for s in work_g['strokes'] if s not in set(ga['R34']) | set(ga['J3'])]
for lab in ('R34', 'J3'):
    for tag, strokes, bd, others in (('new', ga[lab], W, other_work), ('old', gr[lab], B, [s for s in base_g['strokes'] if s not in set(gr['R34']) | set(gr['J3'])])):
        if not strokes:
            continue
        r = dict(bbox=bbox(strokes), n=len(strokes))
        # vias
        best = (9, None)
        for v in bd.vias:
            d = min(GB.pt_seg(v['x'], v['y'], *s[:4]) - s[4] / 2 for s in strokes) - v['size'] / 2
            if d < best[0]: best = (d, (v['x'], v['y'], v['net'], v['size']))
        r['via'] = (round(best[0], 3), best[1])
        # other silk strokes (capsule-capsule)
        bb = r['bbox']
        near = [o for o in others if min(o[0], o[2]) < bb[2] + 1.5 and max(o[0], o[2]) > bb[0] - 1.5 and min(o[1], o[3]) < bb[3] + 1.5 and max(o[1], o[3]) > bb[1] - 1.5]
        d_o = 9.0; wo = None
        for s in strokes:
            for o in near:
                d = GB.seg_seg(s[:4], o[:4]) - s[4] / 2 - o[4] / 2
                if d < d_o: d_o, wo = d, o
        r['other_silk'] = (round(d_o, 3), wo)
        # regions (pin-1 triangles): vertex/edge distance
        d_r = 9.0
        for reg in (work_g if tag == 'new' else base_g)['regions']:
            for (a, b) in zip(reg, reg[1:] + reg[:1]):
                for s in strokes:
                    d_r = min(d_r, GB.seg_seg(s[:4], (a[0], a[1], b[0], b[1])) - s[4] / 2)
        r['silk_region'] = round(d_r, 3)
        # mask openings (pads + margin)
        d_m = 9.0; wm = None
        pts = [q for s in strokes for q in sample(s)]
        P = np.array(pts)
        for p in (W.pads() if tag == 'new' else B.pads()):
            if not ('F.Mask' in p['layers'] or '*.Mask' in p['layers']):
                continue
            if abs(p['x'] - P[:, 0].mean()) > 5 or abs(p['y'] - P[:, 1].mean()) > 5:
                continue
            mg = fp_margin.get(p['ref'], 0.0)
            dd = V.core_dist(V.pad_core(p), P[:, 0], P[:, 1]) - mg
            w = max(s[4] for s in strokes) / 2
            v = float(dd.min()) - w
            if v < d_m: d_m, wm = v, '%s.%s' % (p['ref'], p['num'])
        r['mask_opening'] = (round(d_m, 3), wm)
        # edge cuts
        d_e = 9.0
        for e in edge['strokes']:
            for s in strokes:
                d_e = min(d_e, GB.seg_seg(s[:4], e[:4]) - s[4] / 2 - e[4] / 2)
        r['edge'] = round(d_e, 3)
        # nearest footprint (pad centre distance from label centre)
        cx, cy = (bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2
        dd = []
        for fp in bd.fps:
            if fp['layer'] != 'F.Cu': continue
            m = min([math.hypot(p['x'] - cx, p['y'] - cy) for p in fp['pads']] or [99])
            dd.append((round(m, 2), fp['ref']))
        r['nearest_fp_pads'] = sorted(dd)[:3]
        r['label_centre'] = (round(cx, 3), round(cy, 3))
        res['%s_%s' % (lab, tag)] = r
for k, v in res.items():
    print(k, json.dumps(v, default=str))

# board-wide: vias within 0.15 mm of any F.SilkS stroke, base vs work
def via_silk(bd, g):
    out = []
    for v in bd.vias:
        if 'F.Cu' not in v['layers']: continue
        for s in g['strokes']:
            if min(s[0], s[2]) - 1 < v['x'] < max(s[0], s[2]) + 1 and min(s[1], s[3]) - 1 < v['y'] < max(s[1], s[3]) + 1:
                d = GB.pt_seg(v['x'], v['y'], *s[:4]) - s[4] / 2 - v['size'] / 2
                if d < 0.15:
                    out.append(((v['x'], v['y']), round(d, 3))); break
    return out
vb, vw = via_silk(B, base_g), via_silk(W, work_g)
print('vias within 0.15 mm of F.SilkS: base %d work %d' % (len(vb), len(vw)))
print('  only in base:', sorted(set(p for p, d in vb) - set(p for p, d in vw)))
print('  only in work:', sorted(set(p for p, d in vw) - set(p for p, d in vb)))
print('  overlapping (d<0) in work:', [x for x in vw if x[1] < 0])
json.dump(dict(res=res, via_silk_base=vb, via_silk_work=vw), open(sys.argv[6], 'w'), indent=1, default=str)
