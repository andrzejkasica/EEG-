"""c1: base3 -> work3 diff by net name; counts; bracket balance; pad-position sanity."""
import sys, json, collections, math
sys.path.insert(0, __import__('os').path.dirname(__file__))
import vlib as V

B = V.Board(sys.argv[1]); W = V.Board(sys.argv[2])
out = {}
for nm, bd in (('base3', B), ('work3', W)):
    out[nm + '_balance'] = V.bracket_balance(bd.text)
    cnt = collections.Counter(c[0] for c in bd.root[1:] if isinstance(c, list))
    out[nm + '_counts'] = {k: cnt[k] for k in ('footprint', 'zone', 'segment', 'arc', 'via', 'gr_line', 'gr_arc', 'gr_rect', 'gr_text', 'title_block', 'net')}
    out[nm + '_filled_polygon'] = sum(len(z['fills']) for z in bd.zones)
    out[nm + '_uuids'] = bd.text.count('(uuid ')
print(json.dumps(out, indent=1))
# net tables
print('net names equal:', sorted(B.nets.values()) == sorted(W.nets.values()), len(B.nets))

def items(bd):
    d = {}
    for c in bd.root[1:]:
        if not isinstance(c, list):
            d.setdefault(('_atom', c), []).append(c); continue
        u = V.kid(c, 'uuid')
        key = (c[0], str(u[1]) if u else None)
        if c[0] == 'footprint':
            key = ('footprint', str(V.kid(c, 'uuid')[1]))
        if c[0] == 'net':
            key = ('net', str(c[2]))
        if u is None and c[0] not in ('net',):
            key = (c[0], None)
        d.setdefault(key, []).append(V.canon(c, bd.nets))
    return d

bi, wi = items(B), items(W)
for k in sorted(set(bi) | set(wi), key=str):
    a, b = bi.get(k), wi.get(k)
    if a == b:
        continue
    if a is None:
        print('ADDED', k, b[0][:300]); continue
    if b is None:
        print('REMOVED', k, a[0][:400]); continue
    if k[0] == 'net':
        continue
    # show token-level differences
    ta, tb = V.tokenize(a[0]), V.tokenize(b[0])
    ch = []
    i = 0
    while i < min(len(ta), len(tb)) and ta[i] == tb[i]: i += 1
    k2 = 0
    while k2 < min(len(ta), len(tb)) - i and ta[-1 - k2] == tb[-1 - k2]: k2 += 1
    ops = [('replace', i, len(ta) - k2, i, len(tb) - k2)]
    for op, i1, i2, j1, j2 in ops:
        if op != 'equal':
            ctxa = ' '.join(ta[max(0, i1 - 12):i2 + 2]); ctxb = ' '.join(tb[max(0, j1 - 12):j2 + 2])
            ch.append('%s: [%s] -> [%s]\n      ctx_old: %s\n      ctx_new: %s' % (op, ' '.join(ta[i1:i2]), ' '.join(tb[j1:j2]), ctxa, ctxb))
    name = ''
    if k[0] == 'footprint':
        fpn = V.parse(a[0].replace('(net GND)', '(net 0)')) if False else None
    print('CHANGED', k, len(ch), 'hunks')
    for c in ch:
        print('   ', c)

# zone identities of changed zones
for z0, z1 in zip(B.zones, W.zones):
    if z0['mode'] != z1['mode'] or z0['name'] != z1['name']:
        print('ZONE MODE', z0['name'], z0['net'], z0['layers'], z0['mode'], '->', z1['name'], z1['mode'], 'gap', z1['tgap'], 'bridge', z1['twidth'], 'min_th', z1['min_thickness'], 'clr', z1['clearance'])
print('zone modes work3:', collections.Counter((z['mode']) for z in W.zones if not z['keepout']))
# pad sanity vs DRC-reported positions
want = {('U1', '18'): (142.675, 123.25), ('C3', '2'): (138.52, 127.25), ('Y1', '4'): (134.4, 127.9)}
for p in W.pads():
    if (p['ref'], p['num']) in want:
        print('pad', p['ref'], p['num'], round(p['x'], 4), round(p['y'], 4), 'expected', want[(p['ref'], p['num'])])
for fp in W.fps:
    if fp['ref'] in ('R34', 'J3'):
        for pr in V.kids(fp['node'], 'property'):
            if pr[1] == 'Reference':
                print(fp['ref'], 'fp at', fp['x'], fp['y'], fp['rot'], fp['layer'], 'ref prop at', V.kid(pr, 'at')[1:], 'layer', V.kid(pr, 'layer')[1:])
