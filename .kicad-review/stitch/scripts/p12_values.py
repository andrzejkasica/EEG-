#!/usr/bin/env python3
"""P-12: U6 / U2 Value strings in power.kicad_sch (symbol instances) and the board footprints.

Usage: p12_values.py SCH_IN SCH_OUT PCB_IN PCB_OUT
Symbol instances = top-level `\t(symbol` blocks of the sheet (not lib_symbols); footprints =
top-level `\t(footprint` blocks. Blocks found by walking brackets; only the Value string changes.
Also prints every property of the U2 instance (read only).
"""
import re
import sys

sys.path.insert(0, __import__("os").path.dirname(__file__))
from top_thermal import block_end, balance  # noqa: E402

CHANGES = {"U6": ("TPS72325DBVT", "TPS72325DBVRM3"), "U2": ("TPS60403DBV", "TPS60403DBVR")}


def blocks(text, key):
    pos = 0
    while True:
        k = text.find("\n\t(" + key, pos)
        if k < 0:
            return
        s = k + 2
        nxt = text[s + 1 + len(key)]
        e = block_end(text, s)
        if nxt in " \n":
            yield s, e
        pos = e


def edit(path_in, path_out, key, indent):
    text = open(path_in, encoding="utf-8").read()
    assert balance(text) == 0
    edits, seen = [], {}
    for s, e in blocks(text, key):
        b = text[s:e]
        m = re.search(r'\n%s\(property "Reference" "([^"]*)"' % indent, b)
        if not m or m.group(1) not in CHANGES:
            continue
        ref = m.group(1)
        old, new = CHANGES[ref]
        vm = re.search(r'\n%s\(property "Value" "([^"]*)"' % indent, b)
        assert vm.group(1) == old, (path_in, ref, vm.group(1))
        seen[ref] = seen.get(ref, 0) + 1
        a = s + vm.start(1)
        edits.append((a, a + len(old), new))
        print("%s %s: Value %r -> %r (line %d)" % (path_in.rsplit("/", 1)[-1], ref, old, new, text[:a].count("\n") + 1))
        if ref == "U2":
            print("  U2 block properties:")
            for pm in re.finditer(r'\n%s\(property "([^"]*)" "([^"]*)"' % indent, b):
                print("    %s = %r" % (pm.group(1), pm.group(2)))
            for im in re.finditer(r'\(reference "([^"]*)"\)', b):
                print("    instances.reference =", im.group(1))
    assert seen == {"U6": 1, "U2": 1}, seen
    for a, z, new in sorted(edits, reverse=True):
        text = text[:a] + new + text[z:]
    assert balance(text) == 0
    open(path_out, "w", encoding="utf-8").write(text)


if __name__ == "__main__":
    edit(sys.argv[1], sys.argv[2], "symbol", "\t\t")
    edit(sys.argv[3], sys.argv[4], "footprint", "\t\t")
