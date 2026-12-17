"""Measure the two user-edit areas on the prefab board (read-only).
usage: useredit.py BOARD
"""
import math, re, sys, collections
sys.path.insert(0, '/home/andrzej/Documents/Repos/EEG-/.kicad-review/stitch/scripts')
from via_check import load, pt_seg, pad_dist, pip  # noqa

B = sys.argv[1]
items, drills, fps, zones = load(B)
CU = ["F.Cu", "In1.Cu", "In2.Cu", "B.Cu"]


def seg_seg(a, b, c, d):
    # min distance between segments ab and cd (no intersection test needed beyond endpoints for our use; add it)
    def ccw(p, q, r):
        return (r[1] - p[1]) * (q[0] - p[0]) - (q[1] - p[1]) * (r[0] - p[0])
    d1, d2, d3, d4 = ccw(a, b, c), ccw(a, b, d), ccw(c, d, a), ccw(c, d, b)
    if (d1 > 0) != (d2 > 0) and (d3 > 0) != (d4 > 0) and d1 * d2 * d3 * d4 != 0:
        return 0.0
    return min(pt_seg(a[0], a[1], c, d), pt_seg(b[0], b[1], c, d), pt_seg(c[0], c[1], a, b), pt_seg(d[0], d[1], a, b))


def fill_edges(poly):
    """edges of a fractured KiCad fill, minus the zero-width bridge pairs"""
    E = [(poly[i], poly[(i + 1) % len(poly)]) for i in range(len(poly))]
    key = lambda p: (round(p[0], 4), round(p[1], 4))
    cnt = collections.Counter((key(a), key(b)) for a, b in E)
    return [(a, b) for a, b in E if a != b and (key(b), key(a)) not in cnt]


FILLS = []  # (zone name, net, layer, poly, edges)
for name, zn, lays, outline, fl, ko in zones:
    if ko:
        continue
    for lay, poly in fl:
        FILLS.append((name, zn, lay, poly, fill_edges(poly)))


def pad_seg_dist(p, a, b):
    # sample along the segment (fine) for pad distance
    n = max(2, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 0.002))
    return min(pad_dist(a[0] + (b[0] - a[0]) * t / n, a[1] + (b[1] - a[1]) * t / n, p) for t in range(n + 1))


def clear_shape(kind, geom, net, layers, label):
    """kind 'via' geom (x,y,r) ; kind 'seg' geom (A,E,w)"""
    out = []
    for k, n, lays, g, desc in items:
        if n == net:
            continue
        L = [l for l in lays if l in layers]
        if not L:
            continue
        if kind == 'via':
            x, y, r = geom
            if k == 'seg':
                d = pt_seg(x, y, g[0], g[1]) - g[2] / 2 - r
            elif k == 'via':
                d = math.hypot(x - g[0], y - g[1]) - g[2] - r
            else:
                d = pad_dist(x, y, g) - r
        else:
            A, E, w = geom
            if k == 'seg':
                d = seg_seg(A, E, g[0], g[1]) - g[2] / 2 - w / 2
            elif k == 'via':
                d = pt_seg(g[0], g[1], A, E) - g[2] - w / 2
            else:
                d = pad_seg_dist(g, A, E) - w / 2
        out.append((round(d, 4), desc, ','.join(L)))
    for name, zn, lay, poly, E in FILLS:
        if zn == net or lay not in layers:
            continue
        if kind == 'via':
            x, y, r = geom
            inside = pip(x, y, poly)
            d = min(pt_seg(x, y, a, b) for a, b in E) - r
            if inside:
                d = -d - 2 * r
        else:
            A, Bp, w = geom
            inside = pip(A[0], A[1], poly) or pip(Bp[0], Bp[1], poly)
            d = min(seg_seg(A, Bp, a, b) for a, b in E) - w / 2
            if inside:
                d = -1
        out.append((round(d, 4), 'fill %s %s' % (name, zn), lay))
    out.sort()
    return out


if __name__ == '__main__':
    # 1. -2V5 via
    V = (153.55, 123.8, 0.25)
    print('== -2V5 via (153.55,123.8) d0.5: nearest other-net copper per layer')
    res = clear_shape('via', V, '-2V5', CU, 'via')
    for lay in CU:
        r = [x for x in res if lay in x[2].split(',')]
        print(' ', lay)
        for x in r[:4]:
            print('    %.4f  %s' % (x[0], x[1]))
    print(' same-net items touching via:')
    for k, n, lays, g, desc in items:
        if n != '-2V5':
            continue
        if k == 'seg':
            if min(math.hypot(g[0][0] - 153.55, g[0][1] - 123.8), math.hypot(g[1][0] - 153.55, g[1][1] - 123.8)) < 0.3:
                print('   ', desc)
    print(' fills containing via centre:')
    for name, zn, lay, poly, E in FILLS:
        if pip(153.55, 123.8, poly):
            dd = min(pt_seg(153.55, 123.8, a, b) for a, b in E)
            print('    %s %s %s  centre-to-fill-edge %.3f (via r 0.25)' % (name, zn, lay, dd))
    print(' hole-to-hole nearest:', sorted((math.hypot(153.55 - x, 123.8 - y) - r - 0.15, d) for x, y, r, d in drills if (x, y) != (153.55, 123.8))[:2])
    # old location
    print('== old via location (153.95,125.8): items within 0.6 mm')
    for k, n, lays, g, desc in items:
        if k == 'seg':
            d = pt_seg(153.95, 125.8, g[0], g[1]) - g[2] / 2
        elif k == 'via':
            d = math.hypot(153.95 - g[0], 125.8 - g[1]) - g[2]
        else:
            d = pad_dist(153.95, 125.8, g)
        if d < 0.6:
            print('    %.3f %s %s' % (d, desc, lays))
    for name, zn, lay, poly, E in FILLS:
        if zn == '-2V5' and lay == 'F.Cu' and pip(153.95, 125.8, poly):
            print('    inside -2V5 F.Cu fill', name)

    # 2. SRB1_F
    net = '/ANALOG_IN/SRB1_F'
    S = [(g, desc) for k, n, lays, g, desc in items if k == 'seg' and n == net]
    P = [(g, desc, lays) for k, n, lays, g, desc in items if k == 'pad' and n == net]
    VV = [(g, desc) for k, n, lays, g, desc in items if k == 'via' and n == net]
    print('== SRB1_F: %d segs, %d pads, %d vias' % (len(S), len(P), len(VV)))
    for g, d in S:
        print('   ', d, 'len %.3f angle %.1f' % (math.hypot(g[1][0] - g[0][0], g[1][1] - g[0][1]), math.degrees(math.atan2(g[1][1] - g[0][1], g[1][0] - g[0][0]))))
    for g, d, l in P:
        print('   ', d, l)
    for g, d in VV:
        print('   ', d)
    # endpoint connectivity
    ends = []
    for g, d in S:
        ends += [g[0], g[1]]
    print(' endpoint analysis:')
    for i, (g, d) in enumerate(S):
        for e in (g[0], g[1]):
            co = sum(1 for g2, d2 in S for e2 in (g2[0], g2[1]) if math.hypot(e[0] - e2[0], e[1] - e2[1]) < 1e-3) - 1
            onseg = [d2 for g2, d2 in S if g2 is not g and pt_seg(e[0], e[1], g2[0], g2[1]) < g2[2] / 2 and min(math.hypot(e[0] - g2[0][0], e[1] - g2[0][1]), math.hypot(e[0] - g2[1][0], e[1] - g2[1][1])) > 1e-3]
            inpad = [d2 for g2, d2, l in P if pad_dist(e[0], e[1], g2) <= 0]
            invia = [d2 for g2, d2 in VV if math.hypot(e[0] - g2[0], e[1] - g2[1]) < g2[2]]
            tag = 'OK' if (co or inpad or invia) else ('T-JUNCTION ' if onseg else 'DANGLING')
            if tag != 'OK' or e in [(161.75, 124.3375), (162.45, 125.95), (161.75, 125.25)]:
                print('   ', e, tag, 'shared ends', co, 'mid-seg', onseg, 'pads', inpad, 'vias', invia)
    # union-find of seg/pad/via
    nodes = [('s', i) for i in range(len(S))] + [('p', i) for i in range(len(P))] + [('v', i) for i in range(len(VV))]
    par = {n: n for n in nodes}

    def f(n):
        while par[n] != n:
            par[n] = par[par[n]]
            n = par[n]
        return n

    def u(a, b):
        par[f(a)] = f(b)
    for i, (g, d) in enumerate(S):
        for j, (g2, d2) in enumerate(S):
            if j > i and seg_seg(g[0], g[1], g2[0], g2[1]) < 1e-3 and g[2] and True:
                u(('s', i), ('s', j))
        for j, (g2, d2, l) in enumerate(P):
            lay = re.search(r' (F|B|In\d)\.Cu', d).group(0).strip()
            if lay in l and (pad_dist(g[0][0], g[0][1], g2) <= 0 or pad_dist(g[1][0], g[1][1], g2) <= 0):
                u(('s', i), ('p', j))
        for j, (g2, d2) in enumerate(VV):
            if min(math.hypot(g[0][0] - g2[0], g[0][1] - g2[1]), math.hypot(g[1][0] - g2[0], g[1][1] - g2[1])) < g2[2]:
                u(('s', i), ('v', j))
    groups = collections.defaultdict(list)
    for n in nodes:
        groups[f(n)].append(n)
    print(' connected groups (track/pad/via, no zones):', len(groups))
    for gr in groups.values():
        print('   ', [P[i][1] for t, i in gr if t == 'p'], 'segs', sum(1 for t, i in gr if t == 's'), 'vias', sum(1 for t, i in gr if t == 'v'))
    # clearance of each SRB1_F segment
    print(' SRB1_F segment clearances (min other-net, incl. fills on its layer):')
    for g, d in S:
        lay = re.search(r' (F|B|In\d)\.Cu', d).group(0).strip()
        r = clear_shape('seg', g, net, [lay], d)
        print('   %-70s %.4f %s' % (d, r[0][0], r[0][1]))
