#!/usr/bin/env python3
"""Hand-solder build (2026-12-21): footprint-level thermal (zone_connect 1) on the formerly
JLC-placed F.Cu parts whose pads join F_GND / F_GND_PRI solid, plus optional pad-level solid
overrides (zone_connect 2). Same insertion points as stitch P-6b (p6b.py): footprint-level line
before (attr ...); pad-level after (pintype ...). Zones are not touched.
Usage: thermal_all.py IN OUT REFS(comma) [REF.PAD[#k] ...]
"""
import re, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../stitch/scripts'))
from top_thermal import block_end, balance  # noqa: E402

def footprints(text):
    pos = 0
    while True:
        k = text.find("\n\t(footprint ", pos)
        if k < 0: return
        s = k + 2; e = block_end(text, s); yield s, e; pos = e

def main(src, dst, refs, overrides):
    text = open(src, encoding="utf-8").read(); assert balance(text) == 0
    nfp, nz = text.count("\n\t(footprint "), text.count("\n\t(zone")
    ov = {}
    for o in overrides:
        ref, rest = o.split(".", 1); num, _, k = rest.partition("#")
        ov.setdefault(ref, []).append((num, int(k) if k else None))
    edits, applied, seen = [], [], set()
    for s, e in footprints(text):
        b = text[s:e]; ref = re.search(r'\n\t\t\(property "Reference" "([^"]*)"', b).group(1)
        if ref not in refs: assert ref not in ov, ref; continue
        seen.add(ref)
        assert re.search(r'\n\t\t\(layer "F\.Cu"\)', b), ref
        assert not re.search(r"\n\t\t\(zone_connect", b), ref + " already has footprint zone_connect"
        assert not re.search(r"\n\t\t\t\(zone_connect", b), ref + " has a pad zone_connect"
        assert b.count("\n\t\t(attr ") == 1, ref
        nb = b.replace("\n\t\t(attr ", "\n\t\t(zone_connect 1)\n\t\t(attr ", 1)
        for num, k in ov.get(ref, []):
            pads = list(re.finditer(r'\n\t\t\(pad "%s" ' % re.escape(num), nb)); assert pads, (ref, num)
            if k is None: assert len(pads) == 1, (ref, num); k = 0
            ps = pads[k].start() + 3; pe = block_end(nb, ps); pb = nb[ps:pe]
            pm = re.search(r'\n\t\t\t\(pintype "[^"]*"\)', pb); assert pm, (ref, num)
            nb = nb[:ps] + pb[:pm.end()] + "\n\t\t\t(zone_connect 2)" + pb[pm.end():] + nb[pe:]
            applied.append("%s.%s" % (ref, num))
        edits.append((s, e, nb))
    assert seen == set(refs), set(refs) - seen
    for s, e, nb in sorted(edits, reverse=True): text = text[:s] + nb + text[e:]
    assert balance(text) == 0 and text.count("\n\t(footprint ") == nfp and text.count("\n\t(zone") == nz
    open(dst, "w", encoding="utf-8").write(text)
    print("thermal footprints:", len(edits), "pad solid overrides:", applied)

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3].split(','), sys.argv[4:])
