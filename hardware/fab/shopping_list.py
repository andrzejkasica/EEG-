#!/usr/bin/env python3
"""Shopping list for the parts the user solders (everything not on the JLC BOM).

usage: shopping_list.py [BOARDS] [OUTDIR]       (defaults: 2, hardware/fab/orders)
  reads hardware/fab/EEG_HAND_SOLDER.csv (made by jlc_bom_cpl.py)
  writes LCSC_BOM.csv     -> upload at lcsc.com/bom
         DIGIKEY_BOM.csv  -> upload at DigiKey BOM Manager (matches on Manufacturer Part Number)

Where a part is bought (docs/ORDERING_AND_DECISIONS.md 1.0-1.2):
  LCSC    : every hand-solder line with an LCSC code, except J1, U1 and U3
  DigiKey : U1 (STM32F446: ~$6-8 vs ~$12 at LCSC, 2026-12-17), U3 (LCSC price/stock unusable),
            U2, U6, U10-U12 (genuine TI only), Y1, J1 (USB4105-GF-A out at LCSC 2026-12-17)
Spares: passives +5 per line, LEDs +3; ICs, crystal and connectors none (exactly 2 for 2 boards,
user decision 2026-12-17). LCSC rounds up to its minimum pack by itself. TOTAL_OVERRIDE fixes a total regardless of BOARDS.
"""
import csv, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
boards = int(sys.argv[1]) if len(sys.argv) > 1 else 2
out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, 'orders')

DIGIKEY = {'J1', 'U1', 'U2', 'U3', 'U6', 'U10', 'U11', 'U12', 'Y1'}
DIGIKEY_PN = {'Y1': '887-7V-8.000MDDQ-TCT-ND'}          # known DigiKey PNs; others match by MPN
TOTAL_OVERRIDE = {'U3': 1}                              # user decision 2026-12-17: one ADS1299 only
NOTES = {
    'J1': 'exact USB4105-GF-A (LCSC had ~10 left); -120 variant fits too (1.2 mm stakes)',
    'U1': 'STM32F446RET6 tray or STM32F446RET6TR cut tape, whichever is cheaper',
    'U3': 'ADS1299IPAG (tray) is also fine; only 1 bought (user decision)',
    'U6': 'must be the M3 orderable (TPS72325DBVRM3), not plain DBVR',
    'U10': 'genuine TI only; no TECH PUBLIC/UMW clones',
    'U7': 'low LCSC stock (~49 on 2026-12-01): order early',
    'R21': '24 ohm 1% only (ADuM3160 termination)',
    'C55': 'C0G only',
    'C63': 'C0G only',
}

def spare(refs, value):
    r = refs[0]
    if r.startswith(('R', 'C', 'L')):
        return 5
    if r.startswith('D'):
        return 3
    return 0                     # ICs, crystal, connectors, U7: exactly 2 (user decision 2026-12-17)

rows = list(csv.DictReader(open(os.path.join(HERE, 'EEG_HAND_SOLDER.csv'))))
os.makedirs(out, exist_ok=True)
lcsc, dk = [], []
for r in rows:
    refs = r['Designator'].split(',')
    per = int(r['Qty'])
    first = refs[0]
    qty = TOTAL_OVERRIDE.get(first, per * boards + spare(refs, r['Value']))
    note = NOTES.get(first, '')
    line = dict(r, refs=refs, qty=qty, note=note)
    (dk if first in DIGIKEY else lcsc).append(line)

with open(os.path.join(out, 'LCSC_BOM.csv'), 'w', newline='') as fh:
    w = csv.writer(fh)
    w.writerow(['Quantity', 'LCSC Part #', 'Manufacturer Part Number', 'Manufacturer', 'Comment',
                'Designator', 'Footprint', 'Note'])
    for l in lcsc:
        w.writerow([l['qty'], l['LCSC'], l['MPN'], l['Manufacturer'], l['Value'], l['Designator'],
                    l['Footprint'], l['note']])

with open(os.path.join(out, 'DIGIKEY_BOM.csv'), 'w', newline='') as fh:
    w = csv.writer(fh)
    w.writerow(['Quantity', 'Manufacturer Part Number', 'Manufacturer', 'DigiKey Part Number',
                'Customer Reference', 'Description', 'Note'])
    for l in dk:
        w.writerow([l['qty'], l['MPN'], l['Manufacturer'], DIGIKEY_PN.get(l['refs'][0], ''),
                    '/'.join(l['refs']), '%s %s' % (l['Value'], l['Footprint']), l['note']])

print('boards %d: LCSC %d lines, %d parts; DigiKey %d lines, %d parts -> %s'
      % (boards, len(lcsc), sum(l['qty'] for l in lcsc), len(dk), sum(l['qty'] for l in dk), out))
