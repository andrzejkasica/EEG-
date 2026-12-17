#!/usr/bin/env python3
"""P-6 (stitch iteration 3): thermal reliefs on the top GND pours.

In the zones named F_GND and F_GND_PRI only, change `(connect_pads yes` to
`(connect_pads` (default = thermal relief, like B_GND / B_GND_PRI).
Nothing else is touched; filled polygons are left as they are.

Zone blocks are found by walking brackets from each top-level `(zone`
opening (no regex across nested blocks).

Usage: top_thermal.py IN.kicad_pcb OUT.kicad_pcb
"""
import re
import sys

TARGETS = {"F_GND", "F_GND_PRI"}


def block_end(text, start):
    """Index just past the ')' closing the '(' at text[start]. Skips strings."""
    assert text[start] == "("
    depth = 0
    i = start
    n = len(text)
    in_str = False
    while i < n:
        c = text[i]
        if in_str:
            if c == "\\":
                i += 2
                continue
            if c == '"':
                in_str = False
        elif c == '"':
            in_str = True
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    raise ValueError("unbalanced block at %d" % start)


def balance(text):
    depth = 0
    in_str = False
    i = 0
    n = len(text)
    while i < n:
        c = text[i]
        if in_str:
            if c == "\\":
                i += 2
                continue
            if c == '"':
                in_str = False
        elif c == '"':
            in_str = True
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
        i += 1
    return depth


def top_level_zones(text):
    """Yield (start, end) of every top-level zone block (one tab indent)."""
    pos = 0
    key = "\n\t(zone\n"
    while True:
        k = text.find(key, pos)
        if k < 0:
            return
        start = k + 2  # position of '('
        end = block_end(text, start)
        yield start, end
        pos = end


def zone_info(block):
    name = re.search(r'^\t\t\(name "([^"]*)"\)', block, re.M)
    cp = re.search(r"^\t\t\(connect_pads[^\n]*$", block, re.M)
    fill = re.search(r"^\t\t\(fill(?: [^\n]*)?\n((?:\t\t\t[^\n]*\n)*)", block, re.M)
    tg = re.search(r"\(thermal_gap ([0-9.]+)\)", fill.group(0)) if fill else None
    tb = re.search(r"\(thermal_bridge_width ([0-9.]+)\)", fill.group(0)) if fill else None
    return (name.group(1) if name else None, cp, tg.group(1) if tg else None,
            tb.group(1) if tb else None)


def main(src, dst):
    text = open(src, encoding="utf-8").read()
    assert balance(text) == 0, "input not balanced"
    out = []
    last = 0
    changed = set()
    report = []
    for start, end in top_level_zones(text):
        block = text[start:end]
        name, cp, tg, tb = zone_info(block)
        assert cp is not None, "zone %s has no connect_pads" % name
        before = cp.group(0).strip()
        after = before
        if name in TARGETS:
            assert name not in changed, "duplicate zone name %s" % name
            assert before == "(connect_pads yes", "%s: unexpected %r" % (name, before)
            newline = cp.group(0).replace("(connect_pads yes", "(connect_pads", 1)
            block = block[:cp.start()] + newline + block[cp.end():]
            after = newline.strip()
            changed.add(name)
        report.append((name, before, after, tg, tb))
        out.append(text[last:start])
        out.append(block)
        last = end
    out.append(text[last:])
    new = "".join(out)
    assert changed == TARGETS, "missing targets: %s" % (TARGETS - changed)
    assert balance(new) == 0, "output not balanced"
    assert len(new) == len(text) - 4 * len(TARGETS)
    open(dst, "w", encoding="utf-8").write(new)
    print("%-14s %-20s %-20s %-6s %-6s" % ("zone", "before", "after", "t_gap", "t_brw"))
    for name, b, a, tg, tb in report:
        mark = "  <-- changed" if b != a else ""
        print("%-14s %-20s %-20s %-6s %-6s%s" % (name, b, a, tg, tb, mark))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
