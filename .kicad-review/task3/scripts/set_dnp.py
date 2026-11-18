#!/usr/bin/env python3
"""Set (dnp yes) on exactly one placed symbol. Usage: python3 -I set_dnp.py <sheet.kicad_sch> <REF>"""
import re, sys

SCH, REF = sys.argv[1], sys.argv[2]


def block_end(t, i):
    d, q, j = 0, False, i
    while True:
        c = t[j]
        if q:
            if c == '\\':
                j += 1
            elif c == '"':
                q = False
        elif c == '"':
            q = True
        elif c == '(':
            d += 1
        elif c == ')':
            d -= 1
            if d == 0:
                return j
        j += 1


t = open(SCH, encoding="utf-8").read()
ls = t.index('(lib_symbols')
pos = block_end(t, ls) + 1
hits = []
for m in re.finditer(r'\(symbol\s+\(lib_id "', t[pos:]):
    s = pos + m.start()
    e = block_end(t, s)
    b = t[s:e + 1]
    if re.search(r'\(property\s+"Reference"\s+"%s"' % re.escape(REF), b):
        hits.append((s, e, b))
assert len(hits) == 1, f"{REF}: {len(hits)} placed blocks"
s, e, b = hits[0]
assert b.count('(dnp no)') == 1 and b.count('(dnp yes)') == 0, b[:300]
assert re.search(r'\(reference "%s"\)' % re.escape(REF), b)
before = t.count('(dnp yes)')
nb = b.replace('(dnp no)', '(dnp yes)', 1)
t = t[:s] + nb + t[e + 1:]
assert t.count('(dnp yes)') == before + 1
open(SCH, "w", encoding="utf-8").write(t)
print(f"OK: {REF} dnp yes")
