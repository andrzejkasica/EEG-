"""netdiff.py A.kicad_pcb B.kicad_pcb — top-level item multiset diff with net codes replaced by net names."""
import re, sys, collections
sys.path.insert(0, __import__('os').path.dirname(__file__))
import boardlib as L

def items(path):
    s = open(path).read()
    assert s.count('(') == s.count(')')
    nets = {n: name for n, name in re.findall(r'\n\t\(net (\d+) "([^"]*)"\)', s)}
    body = L.block_at(s, s.find('(kicad_pcb'))
    out = collections.Counter()
    d, i = 0, 0
    # walk direct children of kicad_pcb
    j = 1
    while True:
        k = body.find('\n\t(', j)
        if k < 0:
            break
        b = L.block_at(body, k + 2)
        kind = re.match(r'\((\w+)', b).group(1)
        c = re.sub(r'\(net (\d+)\)', lambda m: '(net "%s")' % nets.get(m.group(1), '?'), b)
        c = re.sub(r'\(net (\d+) "', '(net "', c)
        out[(kind, c)] += 1
        j = k + 2 + len(b)
    return out

a, b = items(sys.argv[1]), items(sys.argv[2])
rem, add = a - b, b - a
print('removed:', collections.Counter(k for k, _ in rem.elements()))
print('added:  ', collections.Counter(k for k, _ in add.elements()))
for (k, t) in rem:
    if k == 'zone':
        print('  zone changed:', re.search(r'\(name "([^"]*)"', t).group(1), '| old', re.search(r'\(connect_pads[^\n]*', t).group(0))
for (k, t) in add:
    if k == 'zone':
        print('  zone now   :', re.search(r'\(name "([^"]*)"', t).group(1), '| new', re.search(r'\(connect_pads[^\n]*', t).group(0))
    if k != 'via' and k != 'zone':
        print('  UNEXPECTED', k, t[:200])
