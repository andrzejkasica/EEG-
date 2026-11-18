#!/usr/bin/env python3
"""P-T3-5: swap U7 Converter_DCDC:TMU3-0511 -> Converter_DCDC:TMA-0505S in place.
Keeps U7 uuid, position, fields and pin uuids; rewrites pin numbers by function;
replaces the embedded lib_symbols cache entry with the stock TMA-0505S block.
Usage: python3 -I p_t3_5_swap.py <power.kicad_sch>
"""
import re, sys

SCH = sys.argv[1]
LIB = "/usr/share/kicad/symbols/Converter_DCDC.kicad_sym"
U7_UUID = "810cd2cb-e6a2-441e-83b7-d4047101ac59"
# old TMU3 pin number -> new TMA pin number (same function / same position)
PINMAP = {"2": "1",   # +Vin
          "1": "2",   # -Vin
          "3": "4",   # -Vout
          "4": "6"}   # +Vout


def block_end(t, i):
    """index of the ')' closing the '(' at i (quote-aware)."""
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
orig_len = len(t)

# ---- 1. stock block -> cache block --------------------------------------
lib = open(LIB, encoding="utf-8").read()
ls = lib.index('\n\t(symbol "TMA-0505S"\n') + 1
le = block_end(lib, ls + 1)
stock = lib[ls:le + 1]
assert '(extends' not in stock
assert stock.count('(number "') == 4
new_cache = stock.replace('(symbol "TMA-0505S"', '(symbol "Converter_DCDC:TMA-0505S"', 1)
new_cache = "\n".join("\t" + ln if ln.strip() else ln for ln in new_cache.split("\n"))
# new_cache now starts with '\t\t(symbol "Converter_DCDC:TMA-0505S"' (cache depth = 2 tabs)

lstart = t.index('(lib_symbols')
lend = block_end(t, lstart)
assert t.count('(symbol "Converter_DCDC:TMA-0505S"') == 0
old_marker = '\n\t\t(symbol "Converter_DCDC:TMU3-0511"\n'
assert t.count(old_marker) == 1
cs = t.index(old_marker) + 1
assert lstart < cs < lend
ce = block_end(t, cs + 2)
assert t[cs:cs + 2] == '\t\t'

# ---- 2. placed U7 block -------------------------------------------------
assert t.count('(lib_id "Converter_DCDC:TMU3-0511")') == 1, "U7 must be the only TMU3 user"
ps = t.index('\n\t(symbol\n\t\t(lib_id "Converter_DCDC:TMU3-0511")') + 1
pe = block_end(t, ps + 1)
pb = t[ps:pe + 1]
assert f'(uuid "{U7_UUID}")' in pb and '(reference "U7")' in pb
assert '(at 48.26 170.18 0)' in pb
pins = re.findall(r'\(pin "(\d+)"\n\t\t\t\(uuid "([^"]+)"\)', pb)
assert sorted(p for p, _ in pins) == ["1", "2", "3", "4"], pins
nb = pb.replace('(lib_id "Converter_DCDC:TMU3-0511")', '(lib_id "Converter_DCDC:TMA-0505S")', 1)
for old, uid in pins:
    nb = nb.replace(f'(pin "{old}"\n\t\t\t(uuid "{uid}")',
                    f'(pin "@{PINMAP[old]}"\n\t\t\t(uuid "{uid}")', 1)
nb = nb.replace('(pin "@', '(pin "')
assert sorted(re.findall(r'\(pin "(\d+)"', nb)) == ["1", "2", "4", "6"]

# ---- 3. apply (placed block is after lib_symbols, so do it first) -------
assert pe > lend
t = t[:ps] + nb + t[pe + 1:]
t = t[:cs] + new_cache.lstrip("\n") + t[ce + 1:]

assert t.count('(symbol "Converter_DCDC:TMA-0505S"') == 1
assert t.count('Converter_DCDC:TMU3-0511') == 0
assert t.count(U7_UUID) == 1
open(SCH, "w", encoding="utf-8").write(t)
print(f"OK: {orig_len} -> {len(t)} bytes; pins {sorted(re.findall(r'(?<=pin \")[0-9]+', nb))}")
