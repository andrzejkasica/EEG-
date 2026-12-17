#!/usr/bin/env python3
"""P-7 (stitch iteration 3): move footprint Reference text positions.

Usage: move_refs.py IN.kicad_pcb OUT.kicad_pcb REF=lx,ly [REF=lx,ly ...]

For each REF, finds the top-level footprint whose Reference property is REF
(walking brackets from the footprint's opening '('), and replaces only the
x y of the `(at x y angle)` line of that Reference property. The angle,
layer, font and everything else are kept. Coordinates are footprint-local,
as stored in the file.
"""
import re
import sys

sys.path.insert(0, __import__("os").path.dirname(__file__))
from top_thermal import block_end, balance  # noqa: E402


def footprints(text):
    pos = 0
    key = "\n\t(footprint "
    while True:
        k = text.find(key, pos)
        if k < 0:
            return
        s = k + 2
        e = block_end(text, s)
        yield s, e
        pos = e


def main(src, dst, moves):
    text = open(src, encoding="utf-8").read()
    assert balance(text) == 0
    edits = []  # (abs_start, abs_end, new)
    found = set()
    for s, e in footprints(text):
        blk = text[s:e]
        m = re.search(r'\n\t\t\(property "Reference" "([^"]*)"', blk)
        if not m or m.group(1) not in moves:
            continue
        ref = m.group(1)
        assert ref not in found, "duplicate ref " + ref
        found.add(ref)
        ps = m.start() + 3
        pe = block_end(blk, ps)
        prop = blk[ps:pe]
        am = re.search(r"\n\t\t\t\(at ([-\d.]+) ([-\d.]+)((?: [-\d.]+)?)\)", prop)
        lx, ly = moves[ref]
        new = "\n\t\t\t(at %s %s%s)" % (fmt(lx), fmt(ly), am.group(3))
        print("%s: %s  ->  %s" % (ref, am.group(0).strip(), new.strip()))
        edits.append((s + ps + am.start(), s + ps + am.end(), new))
    assert found == set(moves), "not found: %s" % (set(moves) - found)
    for a, b, new in sorted(edits, reverse=True):
        text = text[:a] + new + text[b:]
    assert balance(text) == 0
    open(dst, "w", encoding="utf-8").write(text)


def fmt(v):
    s = ("%.4f" % v).rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


if __name__ == "__main__":
    mv = {}
    for a in sys.argv[3:]:
        r, xy = a.split("=")
        x, y = xy.split(",")
        mv[r] = (float(x), float(y))
    main(sys.argv[1], sys.argv[2], mv)
