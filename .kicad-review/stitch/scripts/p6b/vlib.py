"""Independent verifier library (iteration 3): S-expr parser, board model, raster helpers."""
import re, math
import numpy as np

TOK = re.compile(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()"]+')

def tokenize(s):
    return TOK.findall(s)

def bracket_balance(s):
    """Bracket balance ignoring strings; returns (final, min)."""
    d = 0; mn = 0
    for t in tokenize(s):
        if t == '(':
            d += 1
        elif t == ')':
            d -= 1; mn = min(mn, d)
    return d, mn

def parse(s):
    toks = tokenize(s)
    stack = [[]]
    for t in toks:
        if t == '(':
            stack.append([])
        elif t == ')':
            x = stack.pop(); stack[-1].append(x)
        else:
            if t.startswith('"'):
                t = Str(t[1:-1].replace('\\"', '"').replace('\\\\', '\\'))
            stack[-1].append(t)
    assert len(stack) == 1
    return stack[0][0]

class Str(str):
    pass

def kids(node, name):
    return [c for c in node[1:] if isinstance(c, list) and c and c[0] == name]

def kid(node, name):
    k = kids(node, name)
    return k[0] if k else None

def fl(v):
    return float(v)

def canon(node, netmap):
    """Canonical string of a node with net codes replaced by names, uuids kept."""
    if isinstance(node, list):
        if node and node[0] == 'net' and len(node) >= 2 and not isinstance(node[1], Str):
            return '(net %s)' % netmap.get(node[1], node[1])
        return '(' + ' '.join(canon(c, netmap) for c in node) + ')'
    return ('"%s"' % node) if isinstance(node, Str) else str(node)

def rot(lx, ly, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return lx * c + ly * s, -lx * s + ly * c

class Board:
    def __init__(self, path):
        self.path = path
        self.text = open(path).read()
        self.root = parse(self.text)
        r = self.root
        self.nets = {}
        for n in kids(r, 'net'):
            self.nets[n[1]] = str(n[2])
        self.fps = []; self.segs = []; self.vias = []; self.zones = []; self.arcs = []
        for c in r[1:]:
            if not isinstance(c, list):
                continue
            if c[0] == 'footprint':
                self.fps.append(self._fp(c))
            elif c[0] == 'segment':
                self.segs.append(dict(a=(fl(kid(c, 'start')[1]), fl(kid(c, 'start')[2])),
                                      b=(fl(kid(c, 'end')[1]), fl(kid(c, 'end')[2])),
                                      w=fl(kid(c, 'width')[1]), layer=str(kid(c, 'layer')[1]),
                                      net=self._netname(c), uuid=str(kid(c, 'uuid')[1])))
            elif c[0] == 'arc':
                self.arcs.append(c)
            elif c[0] == 'via':
                at = kid(c, 'at')
                self.vias.append(dict(x=fl(at[1]), y=fl(at[2]), size=fl(kid(c, 'size')[1]),
                                      drill=fl(kid(c, 'drill')[1]), layers=[str(x) for x in kid(c, 'layers')[1:]],
                                      net=self._netname(c), uuid=str(kid(c, 'uuid')[1]), node=c))
            elif c[0] == 'zone':
                self.zones.append(self._zone(c))

    def _netname(self, c):
        n = kid(c, 'net')
        if n is None:
            return ''
        if isinstance(n[1], Str):
            return str(n[1])
        return self.nets.get(n[1], '')

    def _fp(self, c):
        at = kid(c, 'at')
        fx, fy = fl(at[1]), fl(at[2]); fr = fl(at[3]) if len(at) > 3 else 0.0
        ref = None
        for p in kids(c, 'property'):
            if p[1] == 'Reference':
                ref = str(p[2])
        fzc = kid(c, 'zone_connect')
        fp = dict(ref=ref, x=fx, y=fy, rot=fr, layer=str(kid(c, 'layer')[1]), node=c,
                  zone_connect=int(fzc[1]) if fzc else None, pads=[])
        for p in kids(c, 'pad'):
            pat = kid(p, 'at')
            lx, ly = fl(pat[1]), fl(pat[2]); prot = fl(pat[3]) if len(pat) > 3 else 0.0
            dx, dy = rot(lx, ly, fr)
            sz = kid(p, 'size')
            rr = kid(p, 'roundrect_rratio')
            zc = kid(p, 'zone_connect')
            tba = kid(p, 'thermal_bridge_angle')
            dr = kid(p, 'drill')
            pad = dict(num=str(p[1]), type=str(p[2]), shape=str(p[3]), x=fx + dx, y=fy + dy, rot=prot,
                       w=fl(sz[1]), h=fl(sz[2]), rr=fl(rr[1]) if rr else 0.0,
                       layers=[str(x) for x in kid(p, 'layers')[1:]], net=self._netname(p),
                       zone_connect=int(zc[1]) if zc else fp['zone_connect'],
                       tba=fl(tba[1]) if tba else None, ref=ref,
                       drill=[x for x in dr[1:] if not isinstance(x, list)] if dr else None)
            fp['pads'].append(pad)
        return fp

    def _zone(self, c):
        name = kid(c, 'name'); cp = kid(c, 'connect_pads')
        mode = 'thermal'; zcl = None
        if cp is not None:
            for x in cp[1:]:
                if isinstance(x, list):
                    if x[0] == 'clearance':
                        zcl = fl(x[1])
                else:
                    mode = {'yes': 'solid', 'no': 'none', 'thru_hole_only': 'thru'}.get(x, x)
        fill = kid(c, 'fill')
        tg = tw = None
        if fill is not None:
            g = kid(fill, 'thermal_gap'); b = kid(fill, 'thermal_bridge_width')
            tg = fl(g[1]) if g else None; tw = fl(b[1]) if b else None
        layers = []
        if kid(c, 'layer'):
            layers = [str(kid(c, 'layer')[1])]
        if kid(c, 'layers'):
            layers = [str(x) for x in kid(c, 'layers')[1:]]
        pr = kid(c, 'priority'); mt = kid(c, 'min_thickness')
        z = dict(name=str(name[1]) if name else '', net=str(kid(c, 'net_name')[1]) if kid(c, 'net_name') else '',
                 layers=layers, mode=mode, clearance=zcl, tgap=tg, twidth=tw,
                 priority=int(pr[1]) if pr else 0, keepout=kid(c, 'keepout') is not None,
                 min_thickness=fl(mt[1]) if mt else None, node=c,
                 outline=[[(fl(q[1]), fl(q[2])) for q in kids(kid(pg, 'pts'), 'xy')] for pg in kids(c, 'polygon')],
                 fills=[])
        for fpoly in kids(c, 'filled_polygon'):
            z['fills'].append((str(kid(fpoly, 'layer')[1]),
                               [(fl(q[1]), fl(q[2])) for q in kids(kid(fpoly, 'pts'), 'xy')]))
        return z

    def pads(self):
        for fp in self.fps:
            for p in fp['pads']:
                yield p

def pad_on_layer(p, layer):
    if layer in p['layers']:
        return True
    if '*.Cu' in p['layers'] and layer.endswith('.Cu'):
        return True
    if 'F&B.Cu' in p['layers'] and layer in ('F.Cu', 'B.Cu'):
        return True
    return False

def pad_core(p):
    """Return (cx, cy, angle_deg, a, b, r): shape = rotated rect core (half-extents a,b) ⊕ disc r."""
    w, h = p['w'], p['h']; sh = p['shape']
    if sh == 'circle':
        return (p['x'], p['y'], p['rot'], 0.0, 0.0, w / 2)
    if sh == 'oval':
        if w >= h:
            return (p['x'], p['y'], p['rot'], (w - h) / 2, 0.0, h / 2)
        return (p['x'], p['y'], p['rot'], 0.0, (h - w) / 2, w / 2)
    if sh == 'roundrect':
        r = p['rr'] * min(w, h)
        return (p['x'], p['y'], p['rot'], w / 2 - r, h / 2 - r, r)
    # rect, custom (anchor), trapezoid -> rect
    return (p['x'], p['y'], p['rot'], w / 2, h / 2, 0.0)

def seg_core(s):
    (x0, y0), (x1, y1) = s['a'], s['b']
    L = math.hypot(x1 - x0, y1 - y0)
    ang = -math.degrees(math.atan2(y1 - y0, x1 - x0))  # KiCad angle convention (y down, CCW positive visually)
    return ((x0 + x1) / 2, (y0 + y1) / 2, ang, L / 2, 0.0, s['w'] / 2)

def via_core(v):
    return (v['x'], v['y'], 0.0, 0.0, 0.0, v['size'] / 2)

def core_dist(core, X, Y):
    """Distance from points (X,Y) to the core's outline (<=0 inside). core uses KiCad angle (deg, CCW on screen)."""
    cx, cy, ang, a, b, r = core
    t = math.radians(ang)
    c, s = math.cos(t), math.sin(t)
    dx, dy = X - cx, Y - cy
    # local coords: inverse of rot(): local = R^-1 * d ; rot maps local->global with x'=lx c+ly s, y'=-lx s+ly c
    u = dx * c - dy * s
    v = dx * s + dy * c
    qx = np.abs(u) - a; qy = np.abs(v) - b
    out = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0))
    ins = np.minimum(np.maximum(qx, qy), 0)
    return out + ins - r

def core_bbox(core, extra=0.0):
    cx, cy, ang, a, b, r = core
    R = math.hypot(a, b) + r + extra
    return cx - R, cy - R, cx + R, cy + R

class Grid:
    def __init__(self, x0=98.0, y0=98.0, x1=182.0, y1=162.0, res=0.025):
        self.x0, self.y0, self.res = x0, y0, res
        self.nx = int(round((x1 - x0) / res)); self.ny = int(round((y1 - y0) / res))
        self.xs = x0 + (np.arange(self.nx) + 0.5) * res
        self.ys = y0 + (np.arange(self.ny) + 0.5) * res

    def zeros(self):
        return np.zeros((self.ny, self.nx), bool)

    def window(self, bb):
        i0 = max(0, int((bb[0] - self.x0) / self.res) - 1); i1 = min(self.nx, int((bb[2] - self.x0) / self.res) + 2)
        j0 = max(0, int((bb[1] - self.y0) / self.res) - 1); j1 = min(self.ny, int((bb[3] - self.y0) / self.res) + 2)
        return j0, j1, i0, i1

    def paint_core(self, M, core, inflate=0.0, value=True):
        bb = core_bbox(core, inflate)
        j0, j1, i0, i1 = self.window(bb)
        if j0 >= j1 or i0 >= i1:
            return
        X, Y = np.meshgrid(self.xs[i0:i1], self.ys[j0:j1])
        m = core_dist(core, X, Y) <= inflate + 1e-9
        if value:
            M[j0:j1, i0:i1] |= m
        else:
            M[j0:j1, i0:i1] &= ~m

    def poly(self, pts, M=None):
        """Even-odd scanline fill at pixel centres (exact)."""
        if M is None:
            M = self.zeros()
        P = np.array(pts + [pts[0]], float)
        x0e, y0e, x1e, y1e = P[:-1, 0], P[:-1, 1], P[1:, 0], P[1:, 1]
        ymin, ymax = P[:, 1].min(), P[:, 1].max()
        j0 = max(0, int((ymin - self.y0) / self.res) - 1); j1 = min(self.ny, int((ymax - self.y0) / self.res) + 2)
        nz = y0e != y1e
        x0e, y0e, x1e, y1e = x0e[nz], y0e[nz], x1e[nz], y1e[nz]
        for j in range(j0, j1):
            yc = self.ys[j]
            m = (y0e <= yc) != (y1e <= yc)
            if not m.any():
                continue
            xi = x0e[m] + (yc - y0e[m]) * (x1e[m] - x0e[m]) / (y1e[m] - y0e[m])
            xi.sort()
            for k in range(0, len(xi) - 1, 2):
                a = int(math.ceil((xi[k] - self.x0) / self.res - 0.5)); b = int(math.floor((xi[k + 1] - self.x0) / self.res - 0.5))
                a = max(a, 0); b = min(b, self.nx - 1)
                if b >= a:
                    M[j, a:b + 1] ^= True
        return M

def disc_offsets(rpx):
    r = int(math.ceil(rpx))
    return [(dy, dx) for dy in range(-r, r + 1) for dx in range(-r, r + 1) if dx * dx + dy * dy <= rpx * rpx + 1e-9]

def shift(M, dy, dx):
    out = np.zeros_like(M)
    ny, nx = M.shape
    ys0, ys1 = max(0, dy), min(ny, ny + dy); xs0, xs1 = max(0, dx), min(nx, nx + dx)
    out[ys0:ys1, xs0:xs1] = M[ys0 - dy:ys1 - dy, xs0 - dx:xs1 - dx]
    return out

def erode(M, rpx):
    out = M.copy()
    for dy, dx in disc_offsets(rpx):
        out &= shift(M, dy, dx)
    return out

def dilate(M, rpx):
    out = M.copy()
    for dy, dx in disc_offsets(rpx):
        out |= shift(M, dy, dx)
    return out

def label(M):
    """4-connected component labelling via run-length union-find. Returns int32 label array (0=bg)."""
    ny, nx = M.shape
    parent = [0]
    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a
    L = np.zeros(M.shape, np.int32)
    prev = []
    nxt = 1
    for j in range(ny):
        row = M[j]
        d = np.diff(np.concatenate(([0], row.view(np.int8), [0])))
        st = np.nonzero(d == 1)[0]; en = np.nonzero(d == -1)[0]
        cur = []
        pi = 0
        for a, b in zip(st, en):
            lab = nxt; parent.append(nxt); nxt += 1
            while pi < len(prev) and prev[pi][1] <= a:
                pi += 1
            k = pi
            while k < len(prev) and prev[k][0] < b:
                ra, rb = find(lab), find(prev[k][2])
                if ra != rb:
                    parent[max(ra, rb)] = min(ra, rb)
                k += 1
            cur.append((a, b, lab))
            L[j, a:b] = lab
        prev = cur
    roots = np.array([find(i) for i in range(len(parent))], np.int32)
    return roots[L]
