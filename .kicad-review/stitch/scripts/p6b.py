#!/usr/bin/env python3
"""P-6b (stitch iteration 3): replaces P-6.

  1. F_GND / F_GND_PRI back to `(connect_pads yes` (solid, as base3).
  2. Footprint-level thermal `(zone_connect 1)` on the hand-soldered F.Cu parts,
     inserted where KiCad 9 writes it: the line before `(attr ...)` (same as JP1).
  3. Optional pad-level solid override `(zone_connect 2)` for given pads,
     inserted after the pad's `(pintype ...)` line (same position as JP1's pads).

Usage: p6b.py IN.kicad_pcb OUT.kicad_pcb [REF.PAD[#k] ...]
  REF.PAD#k selects the k-th (0-based) pad of that number when several share it.
Blocks are found by walking brackets (lessons §5); each edit asserts its context.
"""
import re
import sys

sys.path.insert(0, __import__("os").path.dirname(__file__))
from top_thermal import block_end, balance, top_level_zones, zone_info  # noqa: E402

HAND = ["U3", "U2", "U6", "Y1", "U7", "U10", "U11", "U12", "J1", "J2", "J3", "J4", "J5"]
ZONES = {"F_GND", "F_GND_PRI"}


def footprints(text):
    pos = 0
    while True:
        k = text.find("\n\t(footprint ", pos)
        if k < 0:
            return
        s = k + 2
        e = block_end(text, s)
        yield s, e
        pos = e


def main(src, dst, overrides):
    text = open(src, encoding="utf-8").read()
    assert balance(text) == 0
    # 1. zones back to solid
    out, last, done = [], 0, set()
    for s, e in top_level_zones(text):
        b = text[s:e]
        name, cp, _, _ = zone_info(b)
        if name in ZONES:
            assert cp.group(0) == "\t\t(connect_pads", (name, cp.group(0))
            b = b[:cp.start()] + "\t\t(connect_pads yes" + b[cp.end():]
            done.add(name)
            print("zone %s: (connect_pads -> (connect_pads yes" % name)
        out += [text[last:s], b]
        last = e
    out.append(text[last:])
    text = "".join(out)
    assert done == ZONES
    # 2./3. footprints
    ov = {}
    for o in overrides:
        ref, rest = o.split(".", 1)
        num, _, k = rest.partition("#")
        ov.setdefault(ref, []).append((num, int(k) if k else None))
    edits, skipped, applied = [], [], []
    for s, e in footprints(text):
        b = text[s:e]
        ref = re.search(r'\n\t\t\(property "Reference" "([^"]*)"', b).group(1)
        if ref not in HAND:
            assert ref not in ov, ref
            continue
        layer = re.search(r'\n\t\t\(layer "([^"]*)"\)', b).group(1)
        if layer != "F.Cu":
            skipped.append((ref, layer))
            assert ref not in ov, ref
            continue
        assert not re.search(r"\n\t\t\(zone_connect", b), ref + " already has footprint zone_connect"
        assert not re.search(r"\n\t\t\t\(zone_connect", b), ref + " has a pad zone_connect"
        assert b.count("\n\t\t(attr ") == 1, ref
        nb = b.replace("\n\t\t(attr ", "\n\t\t(zone_connect 1)\n\t\t(attr ", 1)
        for num, k in ov.get(ref, []):
            pads = [m for m in re.finditer(r'\n\t\t\(pad "%s" ' % re.escape(num), nb)]
            assert pads, (ref, num)
            if k is None:
                assert len(pads) == 1, (ref, num, len(pads))
                k = 0
            m = pads[k]
            ps = m.start() + 3
            pe = block_end(nb, ps)
            pb = nb[ps:pe]
            pm = re.search(r'\n\t\t\t\(pintype "[^"]*"\)', pb)
            assert pm, (ref, num)
            pb2 = pb[:pm.end()] + "\n\t\t\t(zone_connect 2)" + pb[pm.end():]
            nb = nb[:ps] + pb2 + nb[pe:]
            applied.append("%s.%s%s" % (ref, num, "#%d" % k if len(pads) > 1 else ""))
        edits.append((s, e, nb))
        print("footprint %s (%s): (zone_connect 1)" % (ref, layer))
    for s, e, nb in sorted(edits, reverse=True):
        text = text[:s] + nb + text[e:]
    assert balance(text) == 0
    open(dst, "w", encoding="utf-8").write(text)
    print("skipped (not F.Cu):", skipped)
    print("pad solid overrides:", applied)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
