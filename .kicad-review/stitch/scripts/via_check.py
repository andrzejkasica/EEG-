#!/usr/bin/env python3
"""P-9/P-10: clearance check for a (candidate) through via.

Usage: via_check.py BOARD X Y [DIA DRILL NET]

Measures edge-to-edge copper distance from a through via (all copper layers)
to every foreign-net segment/arc/via/pad, hole-to-hole distance to every drill,
courtyard containment, and zone (outline + current fill) containment.
Nets are compared by NAME. Pads are rotated rectangles (roundrect/oval treated
as their bounding rectangle = conservative), circles as circles.
"""
import math
import re
import sys

sys.path.insert(0, __import__("os").path.dirname(__file__))
from boardlib import block_at, top_blocks, xy_list  # noqa: E402

CU = ["F.Cu", "In1.Cu", "In2.Cu", "B.Cu"]


def pt_seg(px, py, a, b):
    (x1, y1), (x2, y2) = a, b
    dx, dy = x2 - x1, y2 - y1
    L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / L))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


def pip(x, y, poly):
    ins = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            ins = not ins
    return ins


def pad_dist(x, y, p):
    """distance from point to pad copper edge (<=0 inside)."""
    if p["shape"] == "circle":
        return math.hypot(x - p["x"], y - p["y"]) - p["w"] / 2
    a = math.radians(p["rot"])
    dx, dy = x - p["x"], y - p["y"]
    lx = dx * math.cos(a) - dy * math.sin(a)
    ly = dx * math.sin(a) + dy * math.cos(a)
    if p["shape"] == "oval":  # stadium
        hw, hh = p["w"] / 2, p["h"] / 2
        if hw >= hh:
            return pt_seg(lx, ly, (-(hw - hh), 0), (hw - hh, 0)) - hh
        return pt_seg(lx, ly, (0, -(hh - hw)), (0, hh - hw)) - hw
    ex = abs(lx) - p["w"] / 2
    ey = abs(ly) - p["h"] / 2
    if ex <= 0 and ey <= 0:
        return max(ex, ey)
    return math.hypot(max(ex, 0), max(ey, 0))


def load(path):
    s = open(path).read()
    nets = {int(n): nm for n, nm in re.findall(r'\n\t\(net (\d+) "([^"]*)"\)', s)}
    items = []  # (kind, net, layers, geom, desc)
    for st, b in top_blocks(s, "segment"):
        a = re.search(r"\(start ([-\d.]+) ([-\d.]+)\)", b)
        e = re.search(r"\(end ([-\d.]+) ([-\d.]+)\)", b)
        w = float(re.search(r"\(width ([\d.]+)\)", b).group(1))
        lay = re.search(r'\(layer "([^"]*)"\)', b).group(1)
        n = nets[int(re.search(r"\(net (\d+)\)", b).group(1))]
        A = (float(a.group(1)), float(a.group(2)))
        E = (float(e.group(1)), float(e.group(2)))
        items.append(("seg", n, [lay], (A, E, w), "seg %s-%s w%.3g %s %s" % (A, E, w, lay, n)))
    for st, b in top_blocks(s, "arc"):
        raise SystemExit("arcs present: extend the checker")
    drills = []
    for st, b in top_blocks(s, "via"):
        at = re.search(r"\(at ([-\d.]+) ([-\d.]+)\)", b)
        x, y = float(at.group(1)), float(at.group(2))
        sz = float(re.search(r"\(size ([\d.]+)\)", b).group(1))
        dr = float(re.search(r"\(drill ([\d.]+)\)", b).group(1))
        n = nets[int(re.search(r"\(net (\d+)\)", b).group(1))]
        items.append(("via", n, CU, (x, y, sz / 2), "via (%g,%g) d%g %s" % (x, y, sz, n)))
        drills.append((x, y, dr / 2, "via (%g,%g) %s" % (x, y, n)))
    fps = []
    for st, b in top_blocks(s, "footprint"):
        ref = re.search(r'\(property "Reference" "([^"]*)"', b).group(1)
        at = re.search(r"\n\t\t\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)", b)
        fx, fy, fr = float(at.group(1)), float(at.group(2)), float(at.group(3) or 0)
        ca = math.radians(fr)
        xf = lambda lx, ly: (fx + lx * math.cos(ca) + ly * math.sin(ca), fy - lx * math.sin(ca) + ly * math.cos(ca))
        cpts = []
        for gm in re.finditer(r"\n\t\t\((fp_line|fp_rect|fp_poly)\b", b):
            gb = block_at(b, gm.start() + 3)
            if "CrtYd" not in gb:
                continue
            if gm.group(1) == "fp_poly":
                cpts += xy_list(gb)
            else:
                for key in ("start", "end"):
                    m = re.search(r"\(" + key + r" ([-\d.]+) ([-\d.]+)\)", gb)
                    cpts.append((float(m.group(1)), float(m.group(2))))
        if cpts:
            xs = [p[0] for p in cpts]
            ys = [p[1] for p in cpts]
            poly = [xf(min(xs), min(ys)), xf(max(xs), min(ys)), xf(max(xs), max(ys)), xf(min(xs), max(ys))]
            fps.append((ref, poly))
        for pm in re.finditer(r'\n\t\t\(pad "([^"]*)" (\w+) (\w+)', b):
            pb = block_at(b, pm.start() + 3)
            pa = re.search(r"\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)", pb)
            sz = re.search(r"\(size ([\d.]+) ([\d.]+)\)", pb)
            nn = re.search(r'\(net \d+ "([^"]*)"\)', pb)
            lays = re.findall(r'"([^"]*)"', re.search(r"\(layers ([^)]*)\)", pb).group(1))
            cl = [l for l in CU if l in lays or "*.Cu" in lays or ("F&B.Cu" in lays and l in ("F.Cu", "B.Cu"))]
            gx, gy = xf(float(pa.group(1)), float(pa.group(2)))
            p = {"x": gx, "y": gy, "rot": float(pa.group(3) or 0), "w": float(sz.group(1)),
                 "h": float(sz.group(2)), "shape": pm.group(3)}
            if pm.group(3) == "custom":
                p["shape"] = "rect"
            items.append(("pad", nn.group(1) if nn else "", cl, p,
                          "pad %s.%s (%.3f,%.3f) %s %s" % (ref, pm.group(1), gx, gy, pm.group(3), nn.group(1) if nn else "")))
            dm = re.search(r"\(drill (?:oval )?([\d.]+)", pb)
            if dm:
                drills.append((gx, gy, float(dm.group(1)) / 2, "pad %s.%s" % (ref, pm.group(1))))
    zones = []
    for st, b in top_blocks(s, "zone"):
        name = re.search(r'\(name "([^"]*)"\)', b)
        net = re.search(r'\(net_name "([^"]*)"\)', b)
        pm = re.search(r"\n\t\t\(polygon", b)
        outline = xy_list(block_at(b, pm.start() + 3)) if pm else []
        fills = []
        for fm in re.finditer(r"\(filled_polygon", b):
            fb = block_at(b, fm.start())
            fills.append((re.search(r'\(layer "([^"]*)"\)', fb).group(1), xy_list(fb)))
        lm = re.search(r"\n\t\t\(layers? ([^)]*)\)", b)
        zones.append((name.group(1) if name else "", net.group(1) if net else "",
                      re.findall(r'"([^"]*)"', lm.group(1)) if lm else [], outline, fills, "(keepout" in b))
    return items, drills, fps, zones


def check(path, x, y, dia=0.6, drill=0.3, net="GND", skip_self=True, quiet=False):
    items, drills, fps, zones = load(path)
    r = dia / 2
    res = []
    for kind, n, lays, g, desc in items:
        if n == net or not lays:
            continue
        if kind == "seg":
            d = pt_seg(x, y, g[0], g[1]) - g[2] / 2 - r
        elif kind == "via":
            if skip_self and abs(g[0] - x) < 1e-6 and abs(g[1] - y) < 1e-6:
                continue
            d = math.hypot(x - g[0], y - g[1]) - g[2] - r
        else:
            d = pad_dist(x, y, g) - r
        res.append((d, desc))
    res.sort()
    hh = sorted((math.hypot(x - dx, y - dy) - dr - drill / 2, desc) for dx, dy, dr, desc in drills
                if not (skip_self and abs(dx - x) < 1e-6 and abs(dy - y) < 1e-6))
    court = [ref for ref, poly in fps if pip(x, y, poly)]
    zin = []
    for name, zn, lays, outline, fills, ko in zones:
        if outline and pip(x, y, outline):
            infill = [l for l, poly in fills if pip(x, y, poly)]
            zin.append((name, zn, lays, "keepout" if ko else "fill:" + ",".join(infill) if infill else "outline only"))
    gnd = sorted((math.hypot(x - g[0], y - g[1]), desc) for kind, n, lays, g, desc in items
                 if kind == "via" and n == net and not (abs(g[0] - x) < 1e-6 and abs(g[1] - y) < 1e-6))
    if not quiet:
        print("candidate via (%.3f, %.3f) d%.2f drill %.2f net %s" % (x, y, dia, drill, net))
        print(" nearest foreign copper (edge-edge):")
        for d, desc in res[:5]:
            print("   %.3f  %s" % (d, desc))
        print(" nearest drill (hole edge-edge): %.3f  %s" % hh[0])
        print(" inside courtyard of:", court or "none")
        print(" zones containing point:")
        for z in zin:
            print("   ", z)
        print(" nearest %s via: %.3f mm %s" % (net, gnd[0][0], gnd[0][1]))
    return res, hh, court, zin, gnd, items


if __name__ == "__main__":
    a = sys.argv[1:]
    check(a[0], float(a[1]), float(a[2]), *(float(v) for v in a[3:5]))
