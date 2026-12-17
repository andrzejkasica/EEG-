"""d1 (iter3b): diff base3/iter3-work3 -> work3 by net name; zone_connect placement audit; counts; brackets."""
import sys, json, collections, os
sys.path.insert(0, os.path.dirname(__file__))
import vlib as V

paths = dict(base3=sys.argv[1], iter3w=sys.argv[2], work3=sys.argv[3])
BD = {k: V.Board(p) for k, p in paths.items()}
out = {}
for nm, bd in BD.items():
    cnt = collections.Counter(c[0] for c in bd.root[1:] if isinstance(c, list))
    out[nm] = dict(balance=V.bracket_balance(bd.text),
                   counts={k: cnt[k] for k in ('footprint', 'zone', 'segment', 'arc', 'via', 'gr_line', 'gr_arc', 'gr_rect', 'gr_text', 'title_block', 'net')},
                   filled_polygon=sum(len(z['fills']) for z in bd.zones), uuids=bd.text.count('(uuid '),
                   zone_connect_tokens=bd.text.count('(zone_connect'),
                   connect_pads_yes=bd.text.count('(connect_pads yes'),
                   nets=len(bd.nets))
print(json.dumps(out, indent=1))
print('net name sets equal base3/work3:', sorted(BD['base3'].nets.values()) == sorted(BD['work3'].nets.values()))

def items(bd):
    d = {}
    for c in bd.root[1:]:
        if not isinstance(c, list):
            continue
        u = V.kid(c, 'uuid')
        if c[0] == 'net':
            key = ('net', str(c[2]))
        elif u is not None:
            key = (c[0], str(u[1]))
        else:
            key = (c[0], None)
        d.setdefault(key, []).append(c)
    return d

def strip_known(node, path=()):
    """Return a copy of a footprint node with zone_connect removed and Value/Reference-at normalised, to prove nothing else changed."""
    if not isinstance(node, list):
        return node
    return [strip_known(c) for c in node if not (isinstance(c, list) and c and c[0] == 'zone_connect')]

def fp_summary(c, nets):
    ref = [str(p[2]) for p in V.kids(c, 'property') if p[1] == 'Reference'][0]
    return ref

for a_name in ('base3', 'iter3w'):
    A, W = BD[a_name], BD['work3']
    ai, wi = items(A), items(W)
    print('\n==== %s -> work3 ====' % a_name)
    for k in sorted(set(ai) | set(wi), key=str):
        if k[0] == 'net':
            continue
        a = ai.get(k); b = wi.get(k)
        ca = [V.canon(x, A.nets) for x in a] if a else None
        cb = [V.canon(x, W.nets) for x in b] if b else None
        if ca == cb:
            continue
        if a is None:
            print('ADDED', k, cb[0][:200]); continue
        if b is None:
            print('REMOVED', k, ca[0][:200]); continue
        if k[0] == 'footprint':
            ref = fp_summary(a[0], A.nets)
            sa = V.canon(strip_known(a[0]), A.nets); sb = V.canon(strip_known(b[0]), W.nets)
            fza = V.kid(a[0], 'zone_connect'); fzb = V.kid(b[0], 'zone_connect')
            pz = []
            for pa, pb in zip(V.kids(a[0], 'pad'), V.kids(b[0], 'pad')):
                za, zb = V.kid(pa, 'zone_connect'), V.kid(pb, 'zone_connect')
                if za != zb:
                    # position of zone_connect among pad children
                    names = [x[0] for x in pb[1:] if isinstance(x, list)]
                    i = names.index('zone_connect')
                    pz.append('pad %s %s->%s (after %s, before %s) net=%s' % (pb[1], za, zb, names[i-1], names[i+1], W._netname(pb)))
            names = [x[0] if isinstance(x, list) else x for x in b[0][1:]]
            pos = ''
            if fzb is not None:
                i = [j for j, x in enumerate(b[0][1:]) if isinstance(x, list) and x[0] == 'zone_connect'][0]
                pos = 'fp-level zone_connect after %s, before %s' % (names[i-1], names[i+1])
            extra = 'REST-IDENTICAL' if sa == sb else 'OTHER-CHANGES'
            if sa != sb:
                ta, tb = V.tokenize(sa), V.tokenize(sb)
                i = 0
                while ta[i] == tb[i]: i += 1
                k2 = 0
                while ta[-1-k2] == tb[-1-k2]: k2 += 1
                extra += ' [%s] -> [%s]' % (' '.join(ta[i:len(ta)-k2]), ' '.join(tb[i:len(tb)-k2]))
            lay = str(V.kid(b[0], 'layer')[1])
            print('FP', ref, lay, 'fp zc %s->%s' % (fza, fzb), pos, '|', '; '.join(pz), '|', extra)
            continue
        ta, tb = V.tokenize(ca[0]), V.tokenize(cb[0])
        i = 0
        while i < min(len(ta), len(tb)) and ta[i] == tb[i]: i += 1
        k2 = 0
        while k2 < min(len(ta), len(tb)) - i and ta[-1-k2] == tb[-1-k2]: k2 += 1
        nm = V.kid(a[0], 'name')
        print('CHANGED', k, (str(nm[1]) if nm else ''), '[%s] -> [%s]' % (' '.join(ta[i:len(ta)-k2]), ' '.join(tb[i:len(tb)-k2])))

# all zone_connect occurrences in work3
print('\n==== all zone_connect in work3 ====')
for fp in BD['work3'].fps:
    fzc = V.kid(fp['node'], 'zone_connect')
    pzc = [(str(p[1]), V.kid(p, 'zone_connect')[1]) for p in V.kids(fp['node'], 'pad') if V.kid(p, 'zone_connect')]
    if fzc or pzc:
        print(fp['ref'], fp['layer'], 'fp', fzc[1] if fzc else None, 'pads', pzc)
print('\nzones (work3):')
for z in BD['work3'].zones:
    if not z['keepout']:
        print(' ', z['name'], z['net'], z['layers'], z['mode'], 'gap', z['tgap'], 'bridge', z['twidth'], 'prio', z['priority'])
# which requested refs are on which layer
for r in ('U3','U2','U6','Y1','U7','U10','U11','U12','J1','J2','J3','J4','J5','JP1'):
    f = [x for x in BD['work3'].fps if x['ref'] == r][0]
    print(r, f['layer'], 'fp_zc', f['zone_connect'], 'GND-ish pads:', [(p['num'], p['net'], p['type']) for p in f['pads'] if p['net'] in ('GND', 'GND_PRI')])
