"""Stitching cycle (see ../FIX_PLAN.md): P-1 vias, P-4 silk clearance, P-3b thermal reliefs.

usage: stitch_place.py IN.kicad_pcb OUT.kicad_pcb REPORT.json [F_SILK.gbr B_SILK.gbr]
Writes OUT only; IN is never modified. Zone fills stay stale (user refills with B).
Silk gerbers: kicad-cli pcb export gerbers --layers F.SilkS,B.SilkS on a scratch copy of IN.
Iteration 1 (P-3: all four outer pours thermal) is kept as stitch_place_iter1.py.
"""
import json
import math
import re
import sys
import uuid

import numpy as np
from PIL import ImageChops

import boardlib as L

VIA_R = 0.3            # 0.6 mm pad
VIA_SIZE, VIA_DRILL = 0.6, 0.3
MIN_VIA_PITCH = 1.2
TARGET = 6.0           # max pour-point → stitch distance
PERIM_PITCH = 5.0
PERIM_INSET = 1.25
SEARCH = 1.5
MIN_GAIN_MM2 = 1.0     # fill-in via must cover at least this much uncovered pour
SILK_MARGIN = 0.2      # P-4: via edge to silk stroke
THERMAL_ZONES = ('B_GND', 'B_GND_PRI')   # P-3b; F_GND/F_GND_PRI stay solid
IN2_GND_ZONES = ('In2_GND_FILL', 'In2_SPI_GND')
POURS = {'GND': ('F_GND', 'B_GND'), 'GND_PRI': ('F_GND_PRI', 'B_GND_PRI')}


def legal_mask(b, net, stats):
    Z = b['zones']
    pred = lambda z: z['net'] == net
    m = None
    for lay in ('F.Cu', 'In1.Cu', 'B.Cu'):
        e = L.arr(L.erode(L.fill_mask(Z, lay, pred), VIA_R))
        stats['area_' + lay] = int(e.sum())
        m = e if m is None else (m & e)
    # In2: own-net GND fill with disc inside, or a power fill with >=1.0 mm to its edge
    if net == 'GND':
        g2 = L.arr(L.erode(L.fill_mask(Z, 'In2.Cu', lambda z: z['name'] in IN2_GND_ZONES), VIA_R))
        pw_img = L.fill_mask(Z, 'In2.Cu', lambda z: z['net'] not in ('GND', ''))
    else:
        g2 = np.zeros_like(m)
        pw_img = L.fill_mask(Z, 'In2.Cu', lambda z: z['net'] == '+5V_PRI')
    pw_raw = L.arr(pw_img)
    pw = L.arr(L.erode(pw_img, 1.0))
    m &= (g2 | pw)
    # rule areas
    ko = L.new_img()
    for z in Z:
        if z['keepout']:
            L.draw_poly(ko, z['outline'])
    m &= ~L.arr(L.dilate(ko, VIA_R))
    # courtyards (both sides) + 0.2 margin, pads
    blk = L.new_img()
    for fp in b['fps']:
        if fp['court']:
            x0, y0, x1, y1 = fp['court']
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            hw, hh = (x1 - x0) / 2 + VIA_R + 0.2, (y1 - y0) / 2 + VIA_R + 0.2
            gx, gy = L.xform(fp['x'], fp['y'], fp['rot'], cx, cy)
            L.draw_poly(blk, L.rect_poly(gx, gy, hw, hh, fp['rot']))
        for p in fp['pads']:
            marg = VIA_R + (1.0 if p['type'] in ('thru_hole', 'np_thru_hole') else 0.2)
            L.draw_poly(blk, L.rect_poly(p['x'], p['y'], p['w'] / 2 + marg, p['h'] / 2 + marg, p['rot']))
    m &= ~L.arr(blk)
    # B.Cu tracks: >=1.0 mm from centreline where In2 is a power fill
    bt = L.new_img()
    for a, e, w, lay, n in b['segs']:
        if lay == 'B.Cu':
            L.draw_line(bt, a, e, 2.0)
    m &= ~(L.arr(bt) & pw_raw)
    return m


def spacing_ok(x, y, vias):
    return all(math.hypot(x - vx, y - vy) >= MIN_VIA_PITCH - 1e-6 for vx, vy in vias)


def at_mask(m, x, y):
    i, j = int(round((y - L.Y0) / L.RES)), int(round((x - L.X0) / L.RES))
    return 0 <= i < m.shape[0] and 0 <= j < m.shape[1] and m[i, j]


def perimeter(m, path, allv):
    placed, skipped = [], []
    segs = list(zip(path[:-1], path[1:]))
    total = sum(math.dist(a, c) for a, c in segs)
    n = int(total // PERIM_PITCH) + 1
    step = total / (n - 1) if n > 1 else 0
    targets = []
    for k in range(n):
        t = k * step
        for a, c in segs:
            l = math.dist(a, c)
            if t <= l + 1e-9:
                targets.append((a[0] + (c[0] - a[0]) * t / l, a[1] + (c[1] - a[1]) * t / l))
                break
            t -= l
    iy, ix = np.nonzero(m)
    cand = np.c_[L.X0 + ix * L.RES, L.Y0 + iy * L.RES]
    for tx, ty in targets:
        d = np.hypot(cand[:, 0] - tx, cand[:, 1] - ty)
        idx = np.nonzero(d <= SEARCH)[0]
        idx = idx[np.argsort(d[idx])]
        ok = None
        for k in idx:
            x, y = round(cand[k, 0], 2), round(cand[k, 1], 2)
            if spacing_ok(x, y, allv):
                ok = (x, y)
                break
        if ok:
            placed.append(ok)
            allv.append(ok)
        else:
            skipped.append((round(tx, 2), round(ty, 2)))
    return placed, skipped


def fill_in(b, net, m, allv, newv):
    Z = b['zones']
    P = []
    for zn in POURS[net]:
        z = [z for z in Z if z['name'] == zn][0]
        img = L.new_img()
        for lay, pts in z['fills']:
            L.draw_poly(img, pts)
        P.append(L.sample_points(L.arr(img), 0.5))
    P = np.vstack(P)                         # F and B samples, 0.25 mm² each
    base = L.stitch_points(b, net)
    S = np.r_[base, np.array(newv)] if newv else base
    d = L.nearest(P, S)
    k = int(round(0.25 / L.RES))
    sub = m[::k, ::k]
    iy, ix = np.nonzero(sub)
    C = np.c_[L.X0 + ix * k * L.RES, L.Y0 + iy * k * L.RES]
    added = []
    while True:
        U = P[d > TARGET]
        if len(U) == 0:
            break
        # candidates near uncovered samples and spacing-legal
        lo, hi = U.min(0) - TARGET, U.max(0) + TARGET
        Cc = C[(C[:, 0] >= lo[0]) & (C[:, 0] <= hi[0]) & (C[:, 1] >= lo[1]) & (C[:, 1] <= hi[1])]
        if len(allv):
            Av = np.array(allv)
            dv = L.nearest(Cc, Av)
            Cc = Cc[dv >= MIN_VIA_PITCH - 1e-6]
        if len(Cc) == 0:
            break
        gain = np.zeros(len(Cc))
        for i in range(0, len(Cc), 2000):
            c = Cc[i:i + 2000]
            gain[i:i + 2000] = (np.sqrt(((c[:, None, :] - U[None, :, :]) ** 2).sum(-1)) <= TARGET).sum(1)
        j = int(np.argmax(gain))
        if gain[j] * 0.25 < MIN_GAIN_MM2:
            break
        x, y = round(Cc[j, 0], 2), round(Cc[j, 1], 2)
        added.append((x, y, float(gain[j] * 0.25)))
        allv.append((x, y))
        d = np.minimum(d, np.hypot(P[:, 0] - x, P[:, 1] - y))
    return added


def via_text(x, y, netcode):
    return ('\t(via\n\t\t(at %s %s)\n\t\t(size %s)\n\t\t(drill %s)\n\t\t(layers "F.Cu" "B.Cu")\n'
            '\t\t(net %d)\n\t\t(uuid "%s")\n\t)\n') % (fmt(x), fmt(y), fmt(VIA_SIZE), fmt(VIA_DRILL), netcode, uuid.uuid4())


def fmt(v):
    return ('%.4f' % v).rstrip('0').rstrip('.')


def counts(s):
    return {k: s.count('\n\t(' + k) for k in ('footprint', 'zone', 'via', 'segment', 'gr_')}


def main():
    src, dst, rep = sys.argv[1:4]
    s = open(src).read()
    b = L.parse(s)
    report = {'before': {}, 'counts_before': counts(s)}
    for zn in ('F_GND', 'B_GND', 'F_GND_PRI', 'B_GND_PRI'):
        report['before'][zn] = L.pour_stats(b, zn)[0]
    netcode = {name: code for code, name in b['nets'].items()}
    allv = [(x, y) for x, y, n, sz in b['vias']]
    vias_out = []
    paths = {
        'GND': [(124.1 + PERIM_INSET, 100 + PERIM_INSET), (180 - PERIM_INSET, 100 + PERIM_INSET),
                (180 - PERIM_INSET, 160 - PERIM_INSET), (124.1 + PERIM_INSET, 160 - PERIM_INSET)],
        'GND_PRI': [(117.9 - PERIM_INSET, 100 + PERIM_INSET), (100 + PERIM_INSET, 100 + PERIM_INSET),
                    (100 + PERIM_INSET, 160 - PERIM_INSET), (117.9 - PERIM_INSET, 160 - PERIM_INSET)],
    }
    report['legal'] = {}
    report['skipped_perimeter'] = {}
    masks = {}
    for net in ('GND', 'GND_PRI'):
        st = {}
        m = legal_mask(b, net, st)
        masks[net] = m
        st['legal_mm2'] = float(m.sum() * L.RES * L.RES)
        report['legal'][net] = st
        per, skipped = perimeter(m, paths[net], allv)
        report['skipped_perimeter'][net] = skipped
        for x, y in per:
            vias_out.append({'net': net, 'x': x, 'y': y, 'reason': 'perimeter'})
        newv = [(v['x'], v['y']) for v in vias_out if v['net'] == net]
        for x, y, g in fill_in(b, net, m, allv, newv):
            vias_out.append({'net': net, 'x': x, 'y': y, 'reason': 'fill-in (+%.1f mm2)' % g})
    # ---- P-4: move vias off silkscreen (strokes closed into solid text blocks)
    report['p4'] = []
    if len(sys.argv) > 5:
        simg = L.gerber_mask(sys.argv[4])
        simg = L.gerber_mask(sys.argv[5], simg)
        simg = L.erode(L.dilate(simg, 0.3), 0.3)          # close letter gaps
        silk = L.arr(L.dilate(simg, VIA_R + SILK_MARGIN))
        report['silk_px'] = int(L.arr(simg).sum())
        oldv = [(x, y) for x, y, n, sz in b['vias']]
        for v in vias_out:
            if not at_mask(silk, v['x'], v['y']):
                continue
            ok_mask = masks[v['net']] & ~silk
            iy, ix = np.nonzero(ok_mask)
            cand = np.c_[L.X0 + ix * L.RES, L.Y0 + iy * L.RES]
            d = np.hypot(cand[:, 0] - v['x'], cand[:, 1] - v['y'])
            idx = np.nonzero(d <= SEARCH)[0]
            idx = idx[np.argsort(d[idx])]
            others = oldv + [(w['x'], w['y']) for w in vias_out if w is not v]
            new = None
            for k in idx:
                x, y = round(cand[k, 0], 2), round(cand[k, 1], 2)
                if spacing_ok(x, y, others):
                    new = (x, y)
                    break
            rec = {'net': v['net'], 'from': (v['x'], v['y']), 'to': new, 'reason': v['reason']}
            if new:
                v['x'], v['y'] = new
                v['reason'] += '; P-4 moved off silk from (%.2f, %.2f)' % rec['from']
            else:
                v['reason'] += '; P-4: ON SILK, no legal spot within %.1f mm' % SEARCH
            report['p4'].append(rec)
        report['silk_left'] = [(v['x'], v['y']) for v in vias_out if at_mask(silk, v['x'], v['y'])]
    report['vias'] = vias_out

    # ---- write P-1: insert vias after the last existing via block
    last = None
    for st_, blk in L.top_blocks(s, 'via'):
        last = st_ + len(blk)
    ins = ''.join(via_text(v['x'], v['y'], netcode[v['net']]) for v in vias_out)
    out = s[:last] + '\n' + ins.rstrip('\n') + s[last:]

    # ---- P-3b: thermal reliefs on the bottom pours only
    p3 = []
    for zn in THERMAL_ZONES:
        i = out.find('(name "%s")' % zn)
        st_ = out.rfind('\n\t(zone', 0, i) + 2
        blk = L.block_at(out, st_)
        assert ('(name "%s")' % zn) in blk
        new = blk.replace('(connect_pads yes', '(connect_pads', 1)
        p3.append({'zone': zn, 'changed': new != blk})
        out = out[:st_] + new + out[st_ + len(blk):]
    report['p3'] = p3

    # ---- checks: bracket balance + counts
    assert out.count('(') == out.count(')'), 'bracket imbalance'
    L.block_at(out, out.find('(kicad_pcb'))
    report['counts_after'] = counts(out)
    open(dst, 'w').write(out)

    b2 = L.parse(out)
    report['after'] = {}
    report['uncovered'] = {}
    for zn in ('F_GND', 'B_GND', 'F_GND_PRI', 'B_GND_PRI'):
        stt, P, d = L.pour_stats(b2, zn)
        report['after'][zn] = stt
        U = P[d > TARGET]
        report['uncovered'][zn] = U.round(2).tolist()
    json.dump(report, open(rep, 'w'), indent=1)
    print(json.dumps({k: report[k] for k in ('before', 'after', 'counts_before', 'counts_after', 'p3', 'p4', 'silk_left') if k in report}, indent=1))
    print('vias added:', len(vias_out), sum(v['reason'] == 'perimeter' for v in vias_out), 'perimeter')


if __name__ == '__main__':
    main()
