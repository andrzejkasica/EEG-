"""Parsing + raster helpers for the stitching cycle (EEG board, 2026-12-07).

Run with a python that has numpy + PIL (the KiCAD-MCP-Server venv).
Blocks are found by walking brackets from their opening '(' (lessons.md §5).
"""
import math
import re

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

RES = 0.05            # mm per pixel
X0, Y0 = 99.0, 99.0   # raster origin (board is 100..180 x 100..160)
W, H = int(82 / RES), int(62 / RES)


def block_at(s, i):
    d = 0
    for j in range(i, len(s)):
        c = s[j]
        if c == '(':
            d += 1
        elif c == ')':
            d -= 1
            if d == 0:
                return s[i:j + 1]
    raise ValueError('unbalanced block at %d' % i)


def top_blocks(s, kind):
    """Yield (start, text) for every top-level '\n\t(kind' block."""
    pat = '\n\t(' + kind
    i = s.find(pat)
    while i >= 0:
        st = i + 2
        b = block_at(s, st)
        nxt = s[st + len(kind) + 1]
        if nxt in ' \n\t)':
            yield st, b
        i = s.find(pat, st + len(b))


def xy_list(txt):
    return [(float(a), float(b)) for a, b in re.findall(r'\(xy ([-\d.]+) ([-\d.]+)\)', txt)]


def parse(s):
    nets = {int(n): name for n, name in re.findall(r'\n\t\(net (\d+) "([^"]*)"\)', s)}
    zones = []
    for st, b in top_blocks(s, 'zone'):
        z = {'start': st, 'text': b}
        m = re.search(r'\(net_name "([^"]*)"\)', b)
        z['net'] = m.group(1) if m else ''
        m = re.search(r'\(name "([^"]*)"\)', b)
        z['name'] = m.group(1) if m else ''
        m = re.search(r'\n\t\t\(layers? ([^)]*)\)', b)
        z['layers'] = re.findall(r'"([^"]*)"', m.group(1)) if m else []
        z['keepout'] = '(keepout' in b
        pm = re.search(r'\n\t\t\(polygon', b)
        z['outline'] = xy_list(block_at(b, pm.start() + 3)) if pm else []
        fills = []
        for fm in re.finditer(r'\(filled_polygon', b):
            fb = block_at(b, fm.start())
            lay = re.search(r'\(layer "([^"]*)"\)', fb).group(1)
            fills.append((lay, xy_list(fb)))
        z['fills'] = fills
        zones.append(z)
    vias = []
    for st, b in top_blocks(s, 'via'):
        at = re.search(r'\(at ([-\d.]+) ([-\d.]+)\)', b)
        n = int(re.search(r'\(net (\d+)\)', b).group(1))
        size = float(re.search(r'\(size ([\d.]+)\)', b).group(1))
        vias.append((float(at.group(1)), float(at.group(2)), nets.get(n, ''), size))
    segs = []
    for st, b in top_blocks(s, 'segment'):
        a = re.search(r'\(start ([-\d.]+) ([-\d.]+)\)', b)
        e = re.search(r'\(end ([-\d.]+) ([-\d.]+)\)', b)
        w = float(re.search(r'\(width ([\d.]+)\)', b).group(1))
        lay = re.search(r'\(layer "([^"]*)"\)', b).group(1)
        n = int(re.search(r'\(net (\d+)\)', b).group(1))
        segs.append(((float(a.group(1)), float(a.group(2))), (float(e.group(1)), float(e.group(2))), w, lay, nets.get(n, '')))
    fps = []
    for st, b in top_blocks(s, 'footprint'):
        ref = re.search(r'\(property "Reference" "([^"]*)"', b).group(1)
        side = re.search(r'\n\t\t\(layer "([^"]*)"\)', b).group(1)
        at = re.search(r'\n\t\t\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)', b)
        fx, fy, fr = float(at.group(1)), float(at.group(2)), float(at.group(3) or 0)
        # courtyard: local bbox of all CrtYd graphics
        cpts = []
        for gm in re.finditer(r'\n\t\t\((fp_line|fp_rect|fp_poly|fp_circle|fp_arc)\b', b):
            gb = block_at(b, gm.start() + 3)
            if 'CrtYd' not in gb:
                continue
            k = gm.group(1)
            if k == 'fp_circle':
                c = re.search(r'\(center ([-\d.]+) ([-\d.]+)\)', gb)
                e = re.search(r'\(end ([-\d.]+) ([-\d.]+)\)', gb)
                cx, cy = float(c.group(1)), float(c.group(2))
                r = math.hypot(float(e.group(1)) - cx, float(e.group(2)) - cy)
                cpts += [(cx - r, cy - r), (cx + r, cy + r)]
            elif k == 'fp_poly':
                cpts += xy_list(gb)
            else:
                for key in ('start', 'mid', 'end'):
                    m = re.search(r'\(' + key + r' ([-\d.]+) ([-\d.]+)\)', gb)
                    if m:
                        cpts.append((float(m.group(1)), float(m.group(2))))
        court = None
        if cpts:
            xs = [p[0] for p in cpts]
            ys = [p[1] for p in cpts]
            court = (min(xs), min(ys), max(xs), max(ys))
        pads = []
        for pm in re.finditer(r'\n\t\t\(pad "([^"]*)" (\w+) (\w+)', b):
            pb = block_at(b, pm.start() + 3)
            pa = re.search(r'\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)', pb)
            sz = re.search(r'\(size ([\d.]+) ([\d.]+)\)', pb)
            nn = re.search(r'\(net \d+ "([^"]*)"\)', pb)
            lays = re.findall(r'"([^"]*)"', re.search(r'\(layers ([^)]*)\)', pb).group(1))
            px, py = float(pa.group(1)), float(pa.group(2))
            gx, gy = xform(fx, fy, fr, px, py)
            pads.append({'num': pm.group(1), 'type': pm.group(2), 'shape': pm.group(3),
                         'x': gx, 'y': gy, 'rot': float(pa.group(3) or 0),
                         'w': float(sz.group(1)), 'h': float(sz.group(2)),
                         'net': nn.group(1) if nn else '', 'layers': lays})
        fps.append({'ref': ref, 'side': side, 'x': fx, 'y': fy, 'rot': fr, 'court': court, 'pads': pads})
    return {'nets': nets, 'zones': zones, 'vias': vias, 'segs': segs, 'fps': fps}


def xform(fx, fy, rot_deg, lx, ly):
    a = math.radians(rot_deg)
    return fx + lx * math.cos(a) + ly * math.sin(a), fy - lx * math.sin(a) + ly * math.cos(a)


def rect_poly(cx, cy, hw, hh, rot_deg):
    a = math.radians(rot_deg)
    out = []
    for lx, ly in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)):
        out.append((cx + lx * math.cos(a) + ly * math.sin(a), cy - lx * math.sin(a) + ly * math.cos(a)))
    return out


# ---------- raster ----------
def px(x, y):
    return ((x - X0) / RES, (y - Y0) / RES)


def new_img():
    return Image.new('L', (W, H), 0)


def draw_poly(img, pts, val=255):
    if len(pts) >= 3:
        ImageDraw.Draw(img).polygon([px(x, y) for x, y in pts], fill=val)


def draw_line(img, a, b, width_mm, val=255):
    d = ImageDraw.Draw(img)
    w = max(1, int(round(width_mm / RES)))
    d.line([px(*a), px(*b)], fill=val, width=w)
    r = width_mm / 2 / RES
    for p in (a, b):
        cx, cy = px(*p)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=val)


def draw_disc(img, x, y, r_mm, val=255):
    cx, cy = px(x, y)
    r = r_mm / RES
    ImageDraw.Draw(img).ellipse([cx - r, cy - r, cx + r, cy + r], fill=val)


def erode(img, r_mm):
    n = int(math.ceil(r_mm / RES))
    for _ in range(n):
        img = img.filter(ImageFilter.MinFilter(3))
    return img


def dilate(img, r_mm):
    n = int(math.ceil(r_mm / RES))
    for _ in range(n):
        img = img.filter(ImageFilter.MaxFilter(3))
    return img


def arr(img):
    return np.asarray(img) > 127


def fill_mask(zones, layer, pred):
    img = new_img()
    for z in zones:
        if z['keepout'] or not pred(z):
            continue
        for lay, pts in z['fills']:
            if lay == layer:
                draw_poly(img, pts)
    return img


def sample_points(mask, step_mm):
    k = int(round(step_mm / RES))
    sub = mask[::k, ::k]
    iy, ix = np.nonzero(sub)
    return np.c_[X0 + ix * k * RES, Y0 + iy * k * RES]


def stitch_points(board, net):
    pts = [(x, y) for x, y, n, _ in board['vias'] if n == net]
    for fp in board['fps']:
        for p in fp['pads']:
            if p['type'] == 'thru_hole' and p['net'] == net:
                pts.append((p['x'], p['y']))
    return np.array(pts)


def nearest(P, V):
    if len(V) == 0 or len(P) == 0:
        return np.full(len(P), np.inf)
    out = np.empty(len(P))
    for i in range(0, len(P), 4000):
        c = P[i:i + 4000]
        out[i:i + 4000] = np.sqrt(((c[:, None, :] - V[None, :, :]) ** 2).sum(-1)).min(1)
    return out


def pour_stats(board, zone_name, extra_vias=()):
    z = [z for z in board['zones'] if z['name'] == zone_name][0]
    img = new_img()
    for lay, pts in z['fills']:
        draw_poly(img, pts)
    P = sample_points(arr(img), 0.25)
    V = stitch_points(board, z['net'])
    if len(extra_vias):
        V = np.r_[V, np.array(extra_vias)]
    d = nearest(P, V)
    return {'zone': zone_name, 'fill_mm2': len(P) * 0.0625, 'stitch': len(V),
            'median': float(np.median(d)), 'p90': float(np.percentile(d, 90)),
            'max': float(d.max()), 'gt6': float(100 * (d > 6).mean())}, P, d


# ---------- silkscreen from KiCad Gerber (iteration 2, P-4) ----------
def gerber_mask(path, img=None):
    """Rasterise a KiCad RS-274X legend file (circle apertures, G01/G02/G03, G36 regions)."""
    t = open(path).read()
    fs = re.search(r'%FSLAX(\d)(\d)Y', t)
    dec = int(fs.group(2))
    ap = {int(n): float(d) for n, d in re.findall(r'%ADD(\d+)C,([\d.]+)', t)}
    if img is None:
        img = new_img()
    dr = ImageDraw.Draw(img)
    cur_w, mode, region, poly = 0.1, 1, False, []
    x = y = 0.0
    yflip = -1.0   # KiCad gerbers: Y up -> board y = -gerber y

    def P(a, b):
        return px(a, b)
    for cmd in re.split(r'\*', re.sub(r'%[^%]*%', '', t)):
        cmd = cmd.strip()
        if not cmd:
            continue
        if cmd == 'G36':
            region, poly = True, []
            continue
        if cmd == 'G37':
            if len(poly) >= 3:
                dr.polygon([P(*q) for q in poly], fill=255)
            region, poly = False, []
            continue
        m = re.match(r'G0?([123])(.*)$', cmd)
        if m and not cmd.startswith('G04'):
            mode = int(m.group(1))
            cmd = m.group(2)
            if not cmd:
                continue
        if cmd.startswith('G'):
            continue
        m = re.match(r'D(\d+)$', cmd)
        if m and int(m.group(1)) >= 10:
            cur_w = ap.get(int(m.group(1)), cur_w)
            continue
        m = re.match(r'(?:X(-?\d+))?(?:Y(-?\d+))?(?:I(-?\d+))?(?:J(-?\d+))?D0?([123])$', cmd)
        if not m:
            continue
        nx = int(m.group(1)) / 10 ** dec if m.group(1) else x
        ny = yflip * int(m.group(2)) / 10 ** dec if m.group(2) else y
        op = int(m.group(5))
        if op == 2:
            x, y = nx, ny
            if region:
                if len(poly) >= 3:
                    dr.polygon([P(*q) for q in poly], fill=255)
                poly = [(x, y)]
            continue
        if op == 3:
            draw_disc(img, nx, ny, cur_w / 2)
            x, y = nx, ny
            continue
        pts = [(x, y)]
        if mode in (2, 3):
            i = int(m.group(3)) / 10 ** dec if m.group(3) else 0.0
            j = yflip * int(m.group(4)) / 10 ** dec if m.group(4) else 0.0
            cx, cy = x + i, y + j
            r = math.hypot(x - cx, y - cy)
            a0 = math.atan2(y - cy, x - cx)
            a1 = math.atan2(ny - cy, nx - cx)
            # G02 = clockwise in gerber (Y up) = counter-clockwise in board (Y down)
            ccw_board = (mode == 2)
            if ccw_board:
                while a1 <= a0:
                    a1 += 2 * math.pi
            else:
                while a1 >= a0:
                    a1 -= 2 * math.pi
            if abs(nx - x) < 1e-9 and abs(ny - y) < 1e-9:
                a1 = a0 + (2 * math.pi if ccw_board else -2 * math.pi)
            n = max(4, int(abs(a1 - a0) * r / 0.05))
            pts = [(cx + r * math.cos(a0 + (a1 - a0) * k / n), cy + r * math.sin(a0 + (a1 - a0) * k / n)) for k in range(n + 1)]
        else:
            pts.append((nx, ny))
        if region:
            poly.extend(pts[1:])
        else:
            for a, c in zip(pts[:-1], pts[1:]):
                draw_line(img, a, c, cur_w)
        x, y = nx, ny
    return img
