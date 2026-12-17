#!/usr/bin/env python3
"""P-8: insert `(title_block (rev "A"))` right after the top-level `\t(paper "A4")`
line of a .kicad_pcb / .kicad_sch file (KiCad 9 formatting). In-place.

Usage: set_rev.py FILE [FILE ...]
"""
import sys

sys.path.insert(0, __import__("os").path.dirname(__file__))
from top_thermal import balance  # noqa: E402

BLOCK = '\t(title_block\n\t\t(rev "A")\n\t)\n'

for path in sys.argv[1:]:
    text = open(path, encoding="utf-8").read()
    assert balance(text) == 0, path
    assert "(title_block" not in text, path + ": already has a title_block"
    key = '\n\t(paper "A4")\n'
    assert text.count(key) == 1, path
    i = text.index(key) + len(key)
    new = text[:i] + BLOCK + text[i:]
    assert balance(new) == 0
    open(path, "w", encoding="utf-8").write(new)
    print("%s: inserted after line %d" % (path, text[:i].count("\n")))
