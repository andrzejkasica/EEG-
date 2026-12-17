"""P-7 candidate search: translate the isolated label strokes and measure clearances."""
import math
import sys

sys.path.insert(0, ".")
from silkgeo import parse_gerber, pt_seg, seg_seg, seg_box, vias  # noqa

base = sys.argv[1] if len(sys.argv) > 1 else "plot0"
a, _ = parse_gerber("plot0/g/EEG_Kicad_Project-F_Silkscreen.gbr")
b, _ = parse_gerber("plotX/g/EEG_Kicad_Project-F_Silkscreen.gbr")
r = lambda s: tuple(round(v, 4) for v in s)
B = set(map(r, b))
text = {"R34": [], "J3": []}
other = []
for s in a:
    if r(s) in B:
        other.append(s)
    else:
        text["R34" if s[0] > 150 else "J3"].append(s)
_, mask = parse_gerber("plot0/g/EEG_Kicad_Project-F_Mask.gbr")
edge, _ = parse_gerber("plot0/g/EEG_Kicad_Project-Edge_Cuts.gbr")
V = vias("plot0/EEG_Kicad_Project.kicad_pcb")
TARGET = {"R34": (162.75, 137.25), "J3": (125.15, 101.50)}


def metrics(strokes, dx, dy):
    S = [(s[0] + dx, s[1] + dy, s[2] + dx, s[3] + dy, s[4]) for s in strokes]
    xs = [v for s in S for v in (s[0], s[2])]
    ys = [v for s in S for v in (s[1], s[3])]
    bb = (min(xs) - .5, min(ys) - .5, max(xs) + .5, max(ys) + .5)
    near = lambda x, y, m=3: bb[0] - m < x < bb[2] + m and bb[1] - m < y < bb[3] + m
    dv = min((min(pt_seg(vx, vy, *s[:4]) - s[4] / 2 for s in S) - vr, (vx, vy))
             for vx, vy, vr in V if near(vx, vy))
    os_ = [o for o in other if near(o[0], o[1]) or near(o[2], o[3])]
    dsil = min([(min(seg_seg(s[:4], o[:4]) - s[4] / 2 - o[4] / 2 for s in S), o[:4]) for o in os_] or [(9, None)])
    dm = 9
    for fx, fy, sh in mask:
        if not near(fx, fy):
            continue
        for s in S:
            if sh[0] == "C":
                d = pt_seg(fx, fy, *s[:4]) - sh[1] - s[4] / 2
            else:
                d = seg_box(s, sh[1:]) - s[4] / 2
            if d < dm:
                dm, mpos = d, (fx, fy)
    de = min(seg_seg(s[:4], e[:4]) - s[4] / 2 - e[4] / 2 for s in S for e in edge)
    return dict(via=dv, silk=dsil, mask=dm, edge=de,
                bbox=(min(xs), min(ys), max(xs), max(ys)))


if __name__ == "__main__":
    for ref in ("R34", "J3"):
        m0 = metrics(text[ref], 0, 0)
        print(ref, "current:", {k: (round(v[0], 3), v[1]) if isinstance(v, tuple) and k in ("via", "silk") else v for k, v in m0.items()})
        cands = []
        step = 0.05
        for i in range(-30, 31):
            for j in range(-30, 31):
                dx, dy = i * step, j * step
                m = metrics(text[ref], dx, dy)
                if m["via"][0] >= 0.15 and m["silk"][0] >= 0.10 and m["mask"] >= 0.10 and m["edge"] >= 0.30:
                    cands.append((math.hypot(dx, dy), dx, dy, m))
        cands.sort(key=lambda c: c[0])
        for c in cands[:12]:
            m = c[3]
            print("  d=%.3f dx=%+.2f dy=%+.2f via=%.3f%s silk=%.3f mask=%.3f edge=%.3f" % (
                c[0], c[1], c[2], m["via"][0], m["via"][1], m["silk"][0], m["mask"], m["edge"]))
