"""Gerber + board helpers for P-7 (silk label vs via check)."""
import math
import re


def parse_gerber(path):
    """Return (segments, flashes). segment=(x1,y1,x2,y2,w); flash=(x,y,shape) with
    shape=('C',r) or ('B',xmin,ymin,xmax,ymax) (bbox, conservative)."""
    txt = open(path).read()
    aps = {}
    for m in re.finditer(r"%ADD(\d+)([A-Za-z0-9_]+),([^*]*)\*%", txt):
        code, kind, p = int(m.group(1)), m.group(2), [float(v) for v in m.group(3).split("X") if v]
        if kind == "C":
            aps[code] = ("C", p[0] / 2)
        elif kind in ("R", "O"):
            aps[code] = ("B", -p[0] / 2, -p[1] / 2, p[0] / 2, p[1] / 2)
        elif kind == "RoundRect":
            r = p[0]
            xs = p[1:9:2]
            ys = p[2:9:2]
            aps[code] = ("B", min(xs) - r, min(ys) - r, max(xs) + r, max(ys) + r)
        else:  # free polygon etc: unknown, assume 2 mm box (conservative)
            aps[code] = ("B", -1, -1, 1, 1)
    segs, flashes = [], []
    cur = None
    x = y = 0.0
    region = False
    for line in txt.splitlines():
        if line.startswith("G36"):
            region = True
        if line.startswith("G37"):
            region = False
        m = re.match(r"^D(\d+)\*$", line)
        if m and int(m.group(1)) >= 10:
            cur = int(m.group(1))
            continue
        m = re.match(r"^(?:X(-?\d+))?(?:Y(-?\d+))?D0([123])\*$", line)
        if not m:
            continue
        nx = int(m.group(1)) / 1e6 if m.group(1) else x
        ny = -int(m.group(2)) / 1e6 if m.group(2) else y  # gerber Y up -> board Y down
        op = m.group(3)
        if op == "1" and not region:
            ap = aps[cur]
            w = 2 * ap[1] if ap[0] == "C" else 0.1
            segs.append((x, y, nx, ny, w))
        elif op == "3":
            ap = aps[cur]
            if ap[0] == "C":
                flashes.append((nx, ny, ("C", ap[1])))
            else:
                flashes.append((nx, ny, ("B", nx + ap[1], ny - ap[4], nx + ap[3], ny - ap[2])))
        x, y = nx, ny
    return segs, flashes


def pt_seg(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / L))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


def seg_seg(a, b):
    """distance between two segments (no intersection test needed for our use
    beyond endpoints; add a crossing check)."""
    (ax1, ay1, ax2, ay2), (bx1, by1, bx2, by2) = a, b
    if _cross(a, b):
        return 0.0
    return min(pt_seg(ax1, ay1, *b), pt_seg(ax2, ay2, *b), pt_seg(bx1, by1, *a), pt_seg(bx2, by2, *a))


def _cross(a, b):
    def o(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    p1, p2, p3, p4 = a[:2], a[2:], b[:2], b[2:]
    d1, d2, d3, d4 = o(p3, p4, p1), o(p3, p4, p2), o(p1, p2, p3), o(p1, p2, p4)
    return (d1 * d2 < 0) and (d3 * d4 < 0)


def seg_box(s, box):
    x1, y1, x2, y2 = box
    # inside?
    for px, py in (s[:2], s[2:4]):
        if x1 <= px <= x2 and y1 <= py <= y2:
            return 0.0
    edges = [(x1, y1, x2, y1), (x2, y1, x2, y2), (x2, y2, x1, y2), (x1, y2, x1, y1)]
    return min(seg_seg(s[:4], e) for e in edges)


def vias(board_path):
    t = open(board_path).read()
    out = []
    for m in re.finditer(r"\n\t\(via\b(.*?)\n\t\)", t, re.S):
        b = m.group(1)
        at = re.search(r"\(at ([-\d.]+) ([-\d.]+)\)", b)
        sz = re.search(r"\(size ([-\d.]+)\)", b)
        out.append((float(at.group(1)), float(at.group(2)), float(sz.group(1)) / 2))
    return out
