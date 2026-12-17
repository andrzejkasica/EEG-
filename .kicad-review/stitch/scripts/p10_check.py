#!/usr/bin/env python3
"""P-10 checks: dangling ends per net, clearance of given segments, nets by name.

Usage: p10_check.py BASE.kicad_pcb WORK.kicad_pcb
"""
import math
import sys

sys.path.insert(0, __import__("os").path.dirname(__file__))
from via_check import load, pad_dist, pt_seg, check  # noqa: E402

CLASS = {"GND": 0.2, "SPI1_SCK": 0.1, "SPI1_MISO": 0.1, "SPI1_MOSI": 0.1}


def seg_seg(a1, a2, b1, b2):
    def cross(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    d1, d2 = cross(b1, b2, a1), cross(b1, b2, a2)
    d3, d4 = cross(a1, a2, b1), cross(a1, a2, b2)
    if d1 * d2 < 0 and d3 * d4 < 0:
        return 0.0
    return min(pt_seg(*a1, b1, b2), pt_seg(*a2, b1, b2), pt_seg(*b1, a1, a2), pt_seg(*b2, a1, a2))


def dangling(items, net):
    segs = [(g, l[0]) for k, n, l, g, d in items if k == "seg" and n == net]
    vias = [g for k, n, l, g, d in items if k == "via" and n == net]
    pads = [(g, l) for k, n, l, g, d in items if k == "pad" and n == net]
    out = []
    for i, (g, lay) in enumerate(segs):
        for p in (g[0], g[1]):
            ok = any(j != i and l2 == lay and (math.dist(p, g2[0]) < 1e-4 or math.dist(p, g2[1]) < 1e-4)
                     for j, (g2, l2) in enumerate(segs))
            ok = ok or any(math.dist(p, (v[0], v[1])) < 1e-4 for v in vias)
            ok = ok or any(lay in l and pad_dist(p[0], p[1], pg) <= 1e-6 for pg, l in pads)
            if not ok:
                out.append((p, lay))
    return out


def seg_clear(items, A, E, w, lay, net):
    best = []
    for k, n, l, g, d in items:
        if n == net or lay not in l:
            continue
        if k == "seg":
            dd = seg_seg(A, E, g[0], g[1]) - w / 2 - g[2] / 2
        elif k == "via":
            dd = pt_seg(g[0], g[1], A, E) - w / 2 - g[2]
        else:  # sample along the segment against the pad shape
            N = max(2, int(math.dist(A, E) / 0.01))
            dd = min(pad_dist(A[0] + (E[0] - A[0]) * t / N, A[1] + (E[1] - A[1]) * t / N, g)
                     for t in range(N + 1)) - w / 2
        best.append((dd, d, n))
    best.sort()
    return best[:3]


if __name__ == "__main__":
    base, work = sys.argv[1], sys.argv[2]
    ib = load(base)[0]
    iw = load(work)[0]
    for net in ("SPI1_SCK", "SPI1_MISO", "SPI1_MOSI", "GND"):
        db, dw = dangling(ib, net), dangling(iw, net)
        print("dangling ends %-10s base %d  work %d  %s" % (net, len(db), len(dw), dw if dw != db else "(same)"))
    print("changed segments, 3 nearest foreign items on the same layer (edge-edge, mm):")
    for A, E, w, lay, net in [((145.5, 121.9), (145.9, 122.3), 0.2, "F.Cu", "SPI1_SCK"),
                              ((143.6, 121.9), (145.5, 121.9), 0.2, "F.Cu", "SPI1_SCK"),
                              ((143.85, 121.25), (143.85, 131.25), 0.2, "B.Cu", "SPI1_MISO"),
                              ((142.675, 121.25), (143.85, 121.25), 0.2, "F.Cu", "SPI1_MISO")]:
        print("  %s %s-%s %s" % (net, A, E, lay))
        for dd, d, n in seg_clear(iw, A, E, w, lay, net):
            need = max(CLASS.get(net, 0.15), CLASS.get(n, 0.15))
            print("     %.3f (need %.2f) %s %s" % (dd, need, "OK" if dd >= need else "FAIL", d))
