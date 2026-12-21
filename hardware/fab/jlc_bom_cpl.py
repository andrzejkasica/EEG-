#!/usr/bin/env python3
"""Build the JLCPCB BOM/CPL, the hand-solder list and the full BOM (EEG_FULL_BOM.csv) for the EEG board.

usage: jlc_bom_cpl.py NETLIST.xml POS.csv OUTDIR
  NETLIST.xml : kicad-cli sch export netlist --format kicadxml
  POS.csv     : kicad-cli pcb export pos --format csv --units mm --side both

Split (decided 2026-11-29):
  JLC Economic PCBA: top side, SMD only, basic parts only (no extended-part fee).
  The user hand-solders U3 (ADS1299), J1 (USB-C, out of stock at LCSC), every bottom-side part,
  every through-hole part, and the parts JLC/LCSC cannot supply.
"""
import csv, os, re, sys
import xml.etree.ElementTree as ET
from collections import defaultdict

HAND_ALWAYS = {'U3', 'J1'}                # ADS1299 and USB-C: user solders them
THT = {'U7', 'J2', 'J3', 'J4', 'J5'}      # Economic PCBA places SMD only
NOT_AT_LCSC = {'U2', 'Y1'}                # see docs/ORDERING_AND_DECISIONS.md 1.1
# JLC "extended" parts (about $3 feeder fee per line). Decided 2026-12-17: the user hand-solders
# them all (hot air), so the JLC BOM holds basic parts only and has no extended fee.
# Keyed by LCSC code so it follows the parts, not the designators.
EXTENDED_HAND = {'C69336', 'C284149', 'C7519', 'C2758473', 'C485517', 'C25903', 'C1518204',
                 'C270625', 'C404746', 'C432938', 'C2986030',
                 'C69932'}   # U6 TPS72325DBVR (2026-12-17, replaces the non-orderable DBVRM3)
LCSC_OVERRIDE = {}                        # ref -> (LCSC, MPN, Manufacturer); empty: the schematic is the source

netf, posf, out = sys.argv[1:4]
os.makedirs(out, exist_ok=True)

comps = {}
for c in ET.parse(netf).getroot().iter('comp'):
    ref = c.get('ref')
    f = {x.get('name'): (x.text or '') for x in c.iter('field')}
    props = {p.get('name') for p in c.iter('property')}
    comps[ref] = dict(value=c.findtext('value') or '', fp=(c.findtext('footprint') or '').split(':')[-1],
                      lcsc=f.get('LCSC', ''), mpn=f.get('MPN', ''), mfr=f.get('Manufacturer', ''),
                      dnp='dnp' in props, exbom='exclude_from_bom' in props)
    if ref in LCSC_OVERRIDE:
        comps[ref]['lcsc'], comps[ref]['mpn'], comps[ref]['mfr'] = LCSC_OVERRIDE[ref]

pos = {r['Ref']: r for r in csv.DictReader(open(posf))}
bottom = {r for r, p in pos.items() if p['Side'] == 'bottom'}

def key(r):
    m = re.match(r'([A-Z]+)(\d+)', r)
    return (m.group(1), int(m.group(2))) if m else (r, 0)

jlc, hand, skipped = [], [], []
for ref in sorted(comps, key=key):
    c = comps[ref]
    if c['dnp'] or c['exbom']:
        skipped.append((ref, 'DNP' if c['dnp'] else 'not on BOM')); continue
    if (ref in HAND_ALWAYS or ref in bottom or ref in THT or ref in NOT_AT_LCSC or not c['lcsc']
            or c['lcsc'] in EXTENDED_HAND):
        why = ('user solders' if ref in HAND_ALWAYS else 'bottom side' if ref in bottom
               else 'through-hole' if ref in THT else 'not at LCSC' if (ref in NOT_AT_LCSC or not c['lcsc'])
               else 'extended part (JLC fee)')
        hand.append((ref, why)); continue
    jlc.append(ref)

# JLC BOM: one line per LCSC code
groups = defaultdict(list)
for ref in jlc:
    c = comps[ref]; groups[(c['value'], c['fp'], c['lcsc'])].append(ref)
with open(os.path.join(out, 'EEG_JLC_BOM.csv'), 'w', newline='') as fh:
    w = csv.writer(fh); w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #', 'Quantity'])
    for (val, fp, lcsc), refs in sorted(groups.items(), key=lambda g: key(sorted(g[1], key=key)[0])):
        refs = sorted(refs, key=key); w.writerow([val, ','.join(refs), fp, lcsc, len(refs)])

# JLC CPL: only the BOM designators (orphans make the upload fail)
with open(os.path.join(out, 'EEG_JLC_CPL.csv'), 'w', newline='') as fh:
    w = csv.writer(fh); w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'])
    for ref in jlc:
        p = pos[ref]
        w.writerow([ref, '%.4fmm' % float(p['PosX']), '%.4fmm' % float(p['PosY']), 'Top', '%g' % float(p['Rot'])])

# hand-solder list (the parts to buy and solder yourself)
hg = defaultdict(list)
for ref, why in hand:
    c = comps[ref]; hg[(c['value'], c['fp'], c['mpn'], c['mfr'], c['lcsc'], why)].append(ref)
with open(os.path.join(out, 'EEG_HAND_SOLDER.csv'), 'w', newline='') as fh:
    w = csv.writer(fh); w.writerow(['Designator', 'Qty', 'Value', 'Footprint', 'MPN', 'Manufacturer', 'LCSC', 'Why'])
    for (val, fp, mpn, mfr, lcsc, why), refs in sorted(hg.items(), key=lambda g: (g[0][5], key(sorted(g[1], key=key)[0]))):
        refs = sorted(refs, key=key); w.writerow([','.join(refs), len(refs), val, fp, mpn, mfr, lcsc, why])

# full BOM: every fitted part on the board, with who fits it (JLC or the user, and why)
fg = defaultdict(list)
for ref in jlc:
    c = comps[ref]; fg[(c['value'], c['fp'], c['mpn'], c['mfr'], c['lcsc'], 'JLC')].append(ref)
for ref, why in hand:
    c = comps[ref]; fg[(c['value'], c['fp'], c['mpn'], c['mfr'], c['lcsc'], 'user: ' + why)].append(ref)
with open(os.path.join(out, 'EEG_FULL_BOM.csv'), 'w', newline='') as fh:
    w = csv.writer(fh); w.writerow(['Designator', 'Qty', 'Value', 'Footprint', 'MPN', 'Manufacturer', 'LCSC', 'Fitted by'])
    for (val, fp, mpn, mfr, lcsc, by), refs in sorted(fg.items(), key=lambda g: (g[0][5] != 'JLC', key(sorted(g[1], key=key)[0]))):
        refs = sorted(refs, key=key); w.writerow([','.join(refs), len(refs), val, fp, mpn, mfr, lcsc, by])

print('JLC parts %d in %d lines; hand-solder %d; skipped %d' % (len(jlc), len(groups), len(hand), len(skipped)))
print('hand:', ' '.join(r for r, _ in hand))
print('skipped:', ' '.join(r for r, _ in skipped))
