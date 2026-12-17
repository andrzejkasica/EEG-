r"""c3: post-refill thermal-spoke estimate for GND/GND_PRI pads in F_GND / F_GND_PRI (work3).

Model (own, independent of the Fixer):
  Fb  = fresh base3 fill of the pour (solid connect, user refilled)          [exact even-odd raster]
  Fe  = Fb minus every work3 foreign-net F.Cu item inflated by 0.25 (zone clearance) -> catches P-10 moves
  K   = union of (pad ⊕ thermal_gap) for every same-net F.Cu pad with thermal connection
  Ft  = opening(Fe \ K, min_thickness/2)  (KiCad deflate/inflate by min_thickness/2 drops necks < min_thickness)
  spoke (w = bridge width, from the pad edge to pad edge + gap + 0.1, at pad rot + 0/90/180/270, or +45.. for circles):
     body_ok = >= 95 % of the spoke body (pad edge .. pad edge + gap) lies in Fe  (no foreign clearance hit, inside outline)
     end_ok  = >= 90 % of the end strip (pad edge + gap .. + 0.1) lies in Ft
  copper  C = Ft ∪ same-net F.Cu tracks ∪ same-net vias ∪ surviving spokes ∪ same-net pads ; anchored component = contains a via
  counted spoke = body_ok & end_ok & end strip lies in an anchored component of (C minus this pad)
  manual spoke  = same-net F.Cu track touching the pad and leaving pad ⊕ gap (KiCad DRC counts those)
"""
import sys, json, math, os
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np
import vlib as V
from PIL import Image, ImageDraw

B = V.Board(sys.argv[1]); W = V.Board(sys.argv[2]); OUT = sys.argv[3]

# --- P-6b patch (Fixer): F_GND/F_GND_PRI are solid again; a pad without its own or a
# footprint-level zone_connect inherits the zone's solid connection (KiCad 9 rule).
for _fp in W.fps:
    for _p in _fp['pads']:
        if _p['zone_connect'] is None:
            _p['zone_connect'] = 2
HR = {}
for r_ in json.load(open(sys.argv[4])):
    for d_ in r_.get('detail', []):
        HR[(r_['ref'], r_['pad'], d_['dir'])] = d_
os.makedirs(OUT, exist_ok=True)
G = V.Grid(res=0.025)
LAYER = 'F.Cu'
res = G.res

def zone(bd, name):
    return [z for z in bd.zones if z['name'] == name][0]

report = {}
crops = {}
for ZN in ('F_GND', 'F_GND_PRI'):
    zb = zone(B, ZN); zw = zone(W, ZN)
    net = zw['net']; gap = zw['tgap']; bw = zw['twidth']; mt = zw['min_thickness']
    assert zb['mode'] == 'solid' and zw['mode'] == 'solid', (zb['mode'], zw['mode'])  # P-6b
    Fb = G.zeros()
    for lay, pts in zb['fills']:
        if lay == LAYER:
            G.poly(pts, Fb)
    # foreign copper (work3), inflated by zone clearance
    Fe = Fb.copy()
    removed_px = 0
    for p in W.pads():
        if V.pad_on_layer(p, LAYER) and p['net'] != net:
            G.paint_core(Fe, V.pad_core(p), zw['clearance'], value=False)
    for s in W.segs:
        if s['layer'] == LAYER and s['net'] != net:
            G.paint_core(Fe, V.seg_core(s), zw['clearance'], value=False)
    for v in W.vias:
        if v['net'] != net:
            G.paint_core(Fe, V.via_core(v), zw['clearance'], value=False)
    removed = Fb & ~Fe
    # thermal pads of this net
    tpads = []
    for p in W.pads():
        if not V.pad_on_layer(p, LAYER) or p['net'] != net:
            continue
        zc = p['zone_connect']
        conn = {None: 'thermal', 1: 'thermal', 2: 'solid', 0: 'none', 3: 'thermal' if p['type'] == 'thru_hole' else 'solid'}[zc]
        tpads.append((p, conn))
    K = G.zeros(); Psame = G.zeros()
    for p, conn in tpads:
        G.paint_core(Psame, V.pad_core(p), 0.0)
        if conn == 'thermal':
            G.paint_core(K, V.pad_core(p), gap)
    Ft0 = Fe & ~K
    rpx = (mt / 2) / res
    Ft = V.dilate(V.erode(Ft0, rpx), rpx) & Ft0
    # same-net tracks / vias
    T = G.zeros(); Vm = G.zeros()
    for s in W.segs:
        if s['layer'] == LAYER and s['net'] == net:
            G.paint_core(T, V.seg_core(s), 0.0)
    vias = [v for v in W.vias if v['net'] == net]
    for v in vias:
        G.paint_core(Vm, V.via_core(v), 0.0)

    EPS = 0.04
    def spoke_masks(p):
        cx, cy, ang, a, b, r = V.pad_core(p)
        circ = p['shape'] == 'circle'
        tba = p['tba'] if p['tba'] is not None else (45.0 if circ else 90.0)
        dirs = [45, 135, 225, 315] if tba == 45.0 else [0, 90, 180, 270]
        out = []
        for d in dirs:
            th = math.radians(p['rot'] + d)
            ux, uy = math.cos(th), -math.sin(th)
            if circ:
                e = r
            else:
                e = (p['w'] / 2) if d in (0, 180) else (p['h'] / 2)   # pad bbox (pad-local) half size
            L = e + gap + EPS                                       # test point distance from centre
            tx, ty = cx + ux * L, cy + uy * L
            def rect(d0, d1):
                mid = (d0 + d1) / 2
                core = (cx + ux * mid, cy + uy * mid, p['rot'] + d, (d1 - d0) / 2, bw / 2, 0.0)
                M = G.zeros(); G.paint_core(M, core, 0.0)
                return M, core
            full, fcore = rect(0.0, L)
            body, bcore = rect(e, e + gap)
            out.append(dict(dir=d, full=full, body=body, fcore=fcore, e=e, L=L, tp=(tx, ty), ux=ux, uy=uy))
        return out

    def in_mask(M, x, y):
        i = int((x - G.x0) / res); j = int((y - G.y0) / res)
        return bool(M[j, i]), float(M[max(0,j-1):j+2, max(0,i-1):i+2].mean())

    # first pass: KiCad-like spoke keep test (test point inside testAreas = Ft)
    pinfo = []
    Sall = G.zeros()
    for p, conn in tpads:
        if conn != 'thermal':
            pinfo.append(dict(p=p, conn=conn, spokes=[])); continue
        sp = spoke_masks(p)
        for s_ in sp:
            s_['tp_in_lr'], s_['tp_nb'] = in_mask(Ft, *s_['tp'])
            h_ = HR[(p['ref'], p['num'], s_['dir'])]
            s_['tp_in'] = h_['tp_in']; s_['tp_dist'] = h_['tp_dist']; s_['minw_hr'] = h_['minw']
            nb = s_['body'].sum()
            s_['body_frac'] = float((s_['body'] & Fe).sum() / nb) if nb else 0
            if s_['tp_in']:
                Sall |= s_['full'] & Fe        # spoke minus clearance holes
        pinfo.append(dict(p=p, conn=conn, spokes=sp))
    Final0 = Ft | Sall
    Final = V.dilate(V.erode(Final0, rpx), rpx) & Final0
    minpx = int(round(mt / res))
    for inf in pinfo:
        for s_ in inf['spokes']:
            s_['width_ok'] = False; s_['minw'] = 0.0
            if not s_['tp_in']:
                continue
            # min cross-section width of Final inside the spoke body (pad edge .. pad edge+gap)
            cx, cy, ang, a, b, r = s_['fcore']
            ws = []
            for k in range(1, 16):
                t = s_['e'] + gap * k / 16.0
                px, py = inf['p']['x'] + s_['ux'] * t, inf['p']['y'] + s_['uy'] * t
                cnt = 0
                for q in np.linspace(-bw / 2 - 0.05, bw / 2 + 0.05, 41):
                    qx, qy = px - s_['uy'] * q, py + s_['ux'] * q
                    i = int((qx - G.x0) / res); j = int((qy - G.y0) / res)
                    cnt += bool(Final[j, i])
                ws.append(cnt * (bw + 0.1) / 40)
            s_['minw'] = min(ws)
            s_['width_ok'] = s_['minw_hr'] >= mt - 0.01
    C = Final | T | Vm | Psame
    L = V.label(C)
    anchored = set(np.unique(L[Vm]).tolist()) - {0}
    L2 = V.label(Final | T | Vm)
    anch2 = set(np.unique(L2[Vm]).tolist()) - {0}
    # tracks touching each pad (manual spokes)
    rows = []
    for inf in pinfo:
        p = inf['p']
        core = V.pad_core(p)
        PM = G.zeros(); G.paint_core(PM, core, 0.0)
        manual = []
        for s in W.segs:
            if s['layer'] != LAYER or s['net'] != net:
                continue
            d0 = V.core_dist(core, np.array(s['a'][0]), np.array(s['a'][1]))
            d1 = V.core_dist(core, np.array(s['b'][0]), np.array(s['b'][1]))
            if min(d0, d1) < 0:  # KiCad: one end strictly inside the pad outline
                fx, fy = s['b'] if d0 < d1 else s['a']
                far = max(d0, d1)
                i = int((fx - G.x0) / res); j = int((fy - G.y0) / res)
                infill = bool(Final[j, i])
                nb = float(Final[j-1:j+2, i-1:i+2].mean())
                manual.append(dict(uuid=s['uuid'][:8], a=s['a'], b=s['b'], w=s['w'], far=round(float(far), 3), leaves=infill, far_nb=round(nb, 2)))
        vias_in = [v for v in vias if V.core_dist(core, np.array(v['x']), np.array(v['y'])) <= v['size'] / 2]
        ok = []
        for s in inf['spokes']:
            tx, ty = s['tp']
            i = int((tx - G.x0) / res); j = int((ty - G.y0) / res)
            s['anch_direct'] = bool(L2[j, i] in anch2) if s['tp_in'] else False
            ok.append(s['tp_in'] and s['width_ok'] and s['anch_direct'])
        n_island = sum(1 for s in inf['spokes'] if s['tp_in'] and s['width_ok'] and not s['anch_direct'])
        n_manual = sum(1 for m in manual if m['leaves'])
        base_touch = bool((PM & Fb).any())
        lab_pad = set(np.unique(L[PM]).tolist()) - {0}
        rows.append(dict(ref=p['ref'], pad=p['num'], net=net, zone=ZN, x=round(p['x'], 3), y=round(p['y'], 3),
                         shape=p['shape'], type=p['type'], conn=inf['conn'],
                         size=[p['w'], p['h']], rot=p['rot'],
                         spokes=int(sum(ok)), spokes_to_island=n_island, manual=n_manual,
                         total=int(sum(ok)) + n_manual, base_fill_touch=base_touch,
                         pad_component_anchored=bool(lab_pad & anchored), vias_in_pad=len(vias_in),
                         spoke_detail=[dict(dir=s['dir'], body=round(s['body_frac'], 2), tp_in=s['tp_in'], tp_nb=round(s['tp_nb'], 2), tp_dist=s['tp_dist'], minw_hr=s['minw_hr'],
                                            minw=round(s['minw'], 2), anch=s['anch_direct']) for s in inf['spokes']],
                         tracks=manual))
    report[ZN] = dict(net=net, gap=gap, bridge=bw, min_thickness=mt, removed_px_by_work3_foreign=int(removed.sum()),
                      removed_mm2=float(removed.sum() * res * res), pads=rows)
    FOR = G.zeros()
    for p in W.pads():
        if V.pad_on_layer(p, LAYER) and p['net'] != net:
            G.paint_core(FOR, V.pad_core(p), 0.0)
    for s in W.segs:
        if s['layer'] == LAYER and s['net'] != net:
            G.paint_core(FOR, V.seg_core(s), 0.0)
    for v in W.vias:
        if v['net'] != net:
            G.paint_core(FOR, V.via_core(v), 0.0)
    crops[ZN] = dict(Fb=Fb, Fe=Fe, Ft=Final, T=T, Vm=Vm, S=Sall & Final, P=Psame, FOR=FOR)
    # where removed pixels are
    if removed.any():
        jj, ii = np.nonzero(removed)
        report[ZN]['removed_bbox'] = [float(G.xs[ii.min()]), float(G.ys[jj.min()]), float(G.xs[ii.max()]), float(G.ys[jj.max()])]

json.dump(report, open(os.path.join(OUT, 'c3_spokes.json'), 'w'), indent=1, default=str)

# summary
for ZN, r in report.items():
    print('==', ZN, 'net', r['net'], 'gap', r['gap'], 'bridge', r['bridge'], 'min_th', r['min_thickness'],
          'work3-foreign removal %.4f mm2' % r['removed_mm2'], r.get('removed_bbox'))
    pads = r['pads']
    print('pads', len(pads), 'by conn', {c: sum(1 for x in pads if x['conn'] == c) for c in ('thermal', 'solid', 'none')})
    for x in sorted(pads, key=lambda q: (q['total'], q['ref'] or '', q['pad'])):
        if x['total'] <= 2 or x['spokes'] < 2 or x['ref'] in ('C4', 'U3', 'U6', 'C71', 'C72', 'U1', 'C3', 'Y1'):
            print('%-5s %-3s (%7.3f,%7.3f) %-9s %-9s spokes=%d island=%d manual=%d total=%d touch=%s anch=%s vias=%d %s %s' % (
                x['ref'], x['pad'], x['x'], x['y'], x['shape'], x['type'], x['spokes'], x['spokes_to_island'], x['manual'], x['total'],
                x['base_fill_touch'], x['pad_component_anchored'], x['vias_in_pad'],
                ' '.join('%d:%s%.3f/w%.2f%s' % (s['dir'], 'T' if s['tp_in'] else '-', s['tp_dist'], s['minw_hr'], '+' if s['anch'] else '') for s in x['spoke_detail']), ' trk:' + ','.join('%s%s' % (t['uuid'], 'F' if t['leaves'] else 'x') for t in x['tracks'])))

# crops for key pads
def crop(ZN, cx, cy, half, fn, title):
    c = crops[ZN]
    bb = (cx - half, cy - half, cx + half, cy + half)
    j0, j1, i0, i1 = G.window(bb)
    h, w = j1 - j0, i1 - i0
    img = np.full((h, w, 3), 255, np.uint8)
    sl = (slice(j0, j1), slice(i0, i1))
    img[c['Fb'][sl]] = (215, 235, 215)          # old solid fill
    img[c['Ft'][sl]] = (120, 190, 120)          # estimated post-refill fill
    img[c['S'][sl]] = (30, 120, 30)             # surviving spokes
    img[c['T'][sl]] = (200, 60, 60)             # same-net tracks
    img[c['P'][sl]] = (230, 170, 40)            # same-net pads
    img[c['Vm'][sl]] = (0, 0, 0)
    img[c['FOR'][sl]] = (150, 150, 150)
    # foreign copper (fill removed by work3 foreign items) shown grey where Fb but not Fe
    img[(c['Fb'] & ~c['Fe'])[sl]] = (255, 0, 255)
    im = Image.fromarray(img).resize((w * 6, h * 6), Image.NEAREST)
    d = ImageDraw.Draw(im)
    d.text((4, 4), title, fill=(0, 0, 0))
    im.save(fn)

key = {('C4', '2'), ('U3', '33'), ('U6', '1'), ('C71', '2'), ('C72', '2'), ('U1', '18'), ('C3', '2'), ('Y1', '4')}
for ZN, r in report.items():
    for x in r['pads']:
        if (x['ref'], x['pad']) in key or x['total'] < 2 or x['spokes'] < 2:
            crop(ZN, x['x'], x['y'], 1.6, os.path.join(OUT, 'spoke_%s_%s.png' % (x['ref'], x['pad'])),
                 '%s.%s est spokes=%d manual=%d (light=old fill, mid=est fill, dark=spokes, red=GND track, orange=GND pad, grey=other-net copper, magenta=new clearance cut)' % (x['ref'], x['pad'], x['spokes'], x['manual']))

crop('F_GND', 143.7, 123.4, 2.2, os.path.join(OUT, 'spoke_wide_U1_18_C4_2.png'),
     'U1.18 + C4.2 (est. post-refill F_GND). light=old solid fill, mid=est fill, dark=spokes, red=GND track, grey=other nets')
crop('F_GND', 155.0, 135.4, 1.8, os.path.join(OUT, 'spoke_wide_U3_49_51.png'), 'U3.49 / U3.51 est. post-refill')
