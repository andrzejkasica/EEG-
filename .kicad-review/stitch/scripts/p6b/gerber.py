"""Minimal RS-274X reader for KiCad output: circle-aperture strokes (G01/G02/G03), flashes, G36 regions."""
import re, math

def read(path):
    s = open(path).read()
    fs = re.search(r'%FSLAX(\d)(\d)Y(\d)(\d)\*%', s)
    dec = int(fs.group(2))
    sc = 10 ** dec
    aps = {}
    for m in re.finditer(r'%ADD(\d+)([A-Za-z_][\w.]*),?([^*]*)\*%', s):
        aps[int(m.group(1))] = (m.group(2), [float(v) for v in m.group(3).split('X') if v])
    strokes = []; flashes = []; regions = []
    cur = None; x = y = 0.0; mode = 'G01'; inreg = False; reg = []
    body = re.sub(r'%[^%]*%', '', s)
    for cmd in body.split('*'):
        cmd = cmd.strip()
        if not cmd:
            continue
        if cmd.startswith('G04'):
            continue
        if cmd == 'G36':
            inreg = True; reg = []; continue
        if cmd == 'G37':
            inreg = False
            if reg:
                regions.append(reg)
            reg = []; continue
        m = re.match(r'^(G0[123])?(?:X(-?\d+))?(?:Y(-?\d+))?(?:I(-?\d+))?(?:J(-?\d+))?(D0[123])?$', cmd)
        if cmd in ('G01', 'G02', 'G03'):
            mode = cmd; continue
        if cmd.startswith('G75') or cmd.startswith('G74'):
            continue
        md = re.match(r'^D(\d+)$', cmd)
        if md and int(md.group(1)) >= 10:
            cur = int(md.group(1)); continue
        if not m:
            continue
        g, X, Y, I, J, D = m.groups()
        if g:
            mode = g
        nx = int(X) / sc if X is not None else x
        ny = -int(Y) / sc if Y is not None else y   # board y = -gerber y
        if D == 'D02':
            if inreg and reg:
                regions.append(reg)
                reg = []
            x, y = nx, ny
            if inreg:
                reg = [(x, y)]
            continue
        if D == 'D03':
            flashes.append((nx, ny, cur, aps.get(cur)))
            x, y = nx, ny; continue
        if D == 'D01' or (D is None and (X is not None or Y is not None)):
            pts = [(x, y), (nx, ny)]
            if mode in ('G02', 'G03'):
                cx = x + (int(I) / sc if I else 0.0); cy = y - (int(J) / sc if J else 0.0)
                a0 = math.atan2(y - cy, x - cx); a1 = math.atan2(ny - cy, nx - cx)
                r = math.hypot(x - cx, y - cy)
                # gerber y flipped -> G02 (cw in gerber) is ccw in board coords
                ccw_board = (mode == 'G02')
                if ccw_board:
                    while a1 <= a0: a1 += 2 * math.pi
                else:
                    while a1 >= a0: a1 -= 2 * math.pi
                if abs(nx - x) < 1e-9 and abs(ny - y) < 1e-9:
                    a1 = a0 + (2 * math.pi if ccw_board else -2 * math.pi)
                n = max(4, int(abs(a1 - a0) * r / 0.02))
                pts = [(cx + r * math.cos(a0 + (a1 - a0) * k / n), cy + r * math.sin(a0 + (a1 - a0) * k / n)) for k in range(n + 1)]
            if inreg:
                reg.extend(pts[1:])
            else:
                ap = aps.get(cur)
                w = ap[1][0] if ap and ap[0] == 'C' else 0.0
                for (a, b) in zip(pts[:-1], pts[1:]):
                    strokes.append((round(a[0], 6), round(a[1], 6), round(b[0], 6), round(b[1], 6), w))
            x, y = nx, ny
    return dict(strokes=strokes, flashes=flashes, regions=regions, apertures=aps)

def pt_seg(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)

def seg_seg(a, b):
    ax, ay, bx, by = a; cx, cy, dx, dy = b
    def ccw(p, q, r):
        return (r[1] - p[1]) * (q[0] - p[0]) - (q[1] - p[1]) * (r[0] - p[0])
    p1, p2, p3, p4 = (ax, ay), (bx, by), (cx, cy), (dx, dy)
    d1, d2, d3, d4 = ccw(p3, p4, p1), ccw(p3, p4, p2), ccw(p1, p2, p3), ccw(p1, p2, p4)
    if ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)) and d1 * d2 < 0 and d3 * d4 < 0:
        return 0.0
    return min(pt_seg(ax, ay, cx, cy, dx, dy), pt_seg(bx, by, cx, cy, dx, dy),
               pt_seg(cx, cy, ax, ay, bx, by), pt_seg(dx, dy, ax, ay, bx, by))
