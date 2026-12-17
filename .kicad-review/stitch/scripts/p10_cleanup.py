#!/usr/bin/env python3
"""P-10 (stitch iteration 3): SPI track-end clean-up near U1 + U6.1 stub.

Usage: p10_cleanup.py IN.kicad_pcb OUT.kicad_pcb

Every edit addresses one top-level segment/via block by uuid (block found by
walking brackets), asserts its current geometry, then changes only that.
Geometry only: no net, width or layer changes.
"""
import re
import sys

sys.path.insert(0, __import__("os").path.dirname(__file__))
from top_thermal import block_end, balance  # noqa: E402

# (uuid, kind, action, expected-old, new)
EDITS = [
    # (a) SPI1_SCK: 45-degree segment starts at the corner (145.5,121.9) of the horizontal run
    ("69fdc362-cf87-4f63-a10d-7b9c0a93ad2c", "segment", "start", "145.525 121.925", "145.5 121.9"),
    # (b) SPI1_MISO: via onto the F.Cu run end / B.Cu run line; both 0.071 mm jogs go
    ("d0c2f636-1b12-4ce5-ba16-19887140888d", "via", "at", "143.9 121.3", "143.85 121.25"),
    ("6b60b4bb-3b67-4498-b188-cee1100d1acb", "segment", "delete", "143.85 121.25|143.9 121.3", None),
    ("13b0e1b7-a120-44cc-9f47-9182a2234225", "segment", "delete", "143.9 121.3|143.85 121.35", None),
    ("2bafefaf-c58d-4dd0-8906-b8e899f5f84d", "segment", "start", "143.85 121.35", "143.85 121.25"),
    # (c) U6.1 GND stub lying entirely inside the pad
    ("f486b900-f6d9-4893-bdcd-d968464ff3ea", "segment", "delete", "143.4 153.25|143.863 153.25", None),
]


def find_block(text, kind, uuid):
    k = text.find('(uuid "%s")' % uuid)
    assert k > 0 and text.count('(uuid "%s")' % uuid) == 1, uuid
    s = text.rfind("\n\t(" + kind, 0, k) + 2
    e = block_end(text, s)
    assert s < k < e, uuid
    return s, e


def main(src, dst):
    text = open(src, encoding="utf-8").read()
    assert balance(text) == 0
    for uuid, kind, act, old, new in EDITS:
        s, e = find_block(text, kind, uuid)
        b = text[s:e]
        if act == "delete":
            a0, e0 = old.split("|")
            assert "(start %s)" % a0 in b and "(end %s)" % e0 in b, (uuid, b)
            assert text[s - 2:s] == "\n\t"
            text = text[:s - 2] + text[e:]   # drop "\n\t(...)"
            print("deleted %s %s %s-%s" % (kind, uuid, a0, e0))
        else:
            key = "(%s %s)" % (act, old)
            assert b.count(key) == 1, (uuid, key, b)
            nb = b.replace(key, "(%s %s)" % (act, new))
            text = text[:s] + nb + text[e:]
            print("%s %s: %s -> (%s %s)" % (kind, uuid, key, act, new))
    assert balance(text) == 0
    open(dst, "w", encoding="utf-8").write(text)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
