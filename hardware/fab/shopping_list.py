#!/usr/bin/env python3
"""Order files for the parts the user solders (everything not on the JLC BOM), one per shop.

usage: shopping_list.py [BOARDS] [OUTDIR]       (defaults: 2, hardware/fab/orders)
  reads hardware/fab/EEG_HAND_SOLDER.csv (made by jlc_bom_cpl.py)

Every shop file holds ALL hand-solder lines, so prices can be compared and the cheapest shop
chosen per line (user request 2026-12-17). Files:
  LCSC_BOM_ALL.csv lcsc.com/bom                EVERY fitted part (JLC-assembled too), from EEG_FULL_BOM.csv
  LCSC_BOM.csv     lcsc.com/bom                (LCSC codes; schematic MPNs)
  DIGIKEY_BOM.csv  DigiKey BOM Manager         (matches on Manufacturer Part Number)
  MOUSER_BOM.csv   Mouser BOM Tool (FORTE)     (map: Mfr Part Number, Quantity)
  TME_BOM.csv      TME cart -> import from file (semicolon CSV; map: symbol, quantity)
  FARNELL_BOM.csv  Farnell BOM upload          (map: Manufacturer Part Number, Quantity)
  COMPARE.csv      one row per line, empty price columns per shop, to fill in and choose
  BUY_TI.csv       every TI chip, with the orderable ti.com stocks (snapshot 2026-12-18) + ADS1299-6/-4

Western shops (DigiKey, Mouser, TME, Farnell) do not carry the Chinese brands LCSC uses for
resistors, headers and the U7 clone; WESTERN gives equivalent parts with the same specs.
Spares: passives +5 per line, LEDs +3; ICs, crystal and connectors none (exactly BOARDS,
user decision 2026-12-17). TOTAL_OVERRIDE fixes a total regardless of BOARDS.
"""
import csv, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
boards = int(sys.argv[1]) if len(sys.argv) > 1 else 2
out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, 'orders')

TOTAL_OVERRIDE = {'U3': 1}                              # user decision 2026-12-17: one ADS1299 only
# 2026-12-21: the first board is a 4-channel test build. U3 = ADS1299-4PAGR (same TQFP-64 and pinout,
# no board change; ADS1299IPAG/IPAGR out of stock at ti.com and too expensive elsewhere). The 8-channel
# ADS1299 goes on the second board later. Buy at ti.com.

# Ordering-level part changes (all shops) until the schematic is updated.
# U6: TPS72325DBVRM3 is not an orderable part (TI lists only TPS72325DBVR / DBVRG4; 2026-12-17).
ORDER_OVERRIDE = {'U3': {'mpn': 'ADS1299-4PAGR', 'lcsc': ''},
                  # Y1 2026-12-21: TXC 7V-8.000MDDQ-T not at LCSC; YXC YSX321SL 8 MHz CL 10 pF, ESR <= 180R,
                  # C0 <= 3 pF, same 3225 land pattern and pinout (1/3 crystal, 2/4 GND); gmcrit 0.31 mA/V
                  'Y1': {'mpn': 'XL2EL89CMI-111YLC-8M', 'lcsc': 'C42388155', 'mfr': 'YXC'}}   # U6 TPS72325DBVR is in the schematic since 2026-12-17 (P-13)

# Where to buy each line (decided 2026-12-17 from the price/stock check below). Default LCSC.
CHOSEN = {'U2': 'DigiKey', 'U10': 'DigiKey', 'J1': 'DigiKey', 'U3': 'TI'}

# Price snapshot 2026-12-17 (unit price at the order quantity). LCSC: USD, JLC catalogue via
# jlcsearch (the catalogue has been wrong before: confirm on LCSC's page). DigiKey: PLN net,
# digikey.pl. Mouser, TME, Farnell: not reachable from here (timeout / 403): check in a browser.
LCSC_USD = {
    'C15849': 0.0152,
    'C14663': 0.0141,
    'C25744': 0.0033,
    'C25741': 0.0015,
    'C1518204': 0.0202,
    'C432938': 0.1089,
    'C2986030': 0.0155,
    'C404746': 0.1045,
    'C270625': 0.0015,
    'C25903': 0.0021,
    'C69336': 12.0868,
    'C2758473': 1.7158,
    'C485517': 0.2028,
    'C7519': 0.1781,
    'C284149': 5.1082,
    'C69932': 0.7286,
    'C49257': 0.0284,
    'C358687': 0.0318,
    'C7501280': 0.1384,
    'C358689': 0.0496,
    'C7465212': 2.2297,
    'C3020560': 1.0228,
    'C5184243': 0.916,
    'C476817': 59.5501,
    'C42388155': 0.1661,
}
DIGIKEY_PLN = {
    'C31': '0.304 (backorder, Feb 2027)', 'C32': '0.32', 'R9': '0.092', 'R15': '0.092',
    'U10': '4.24', 'C55': '0.22 (backorder, May 2027)', 'C63': 'not found (CGA3E1C0G2A103J080AC: 0 stock)',
    'D4': '0.60', 'L1': '0.408', 'R21': '0.092', 'R25': '0.092 (backorder, Feb 2027)', 'U1': '43.96',
    'U4': '6.49', 'U5': '1.36', 'U8': '2.16', 'U9': '46.97', 'U2': '5.49', 'U6': '17.02 (DBVR)',
    'Y1': '2.92', 'J2': '0.52', 'J3': '1.00', 'J4': '5.33', 'J5': '1.52', 'U7': 'not found (Mornsun)',
    'J1': '3.20', 'U3': 'not checked (8ch ADS1299IPAG was 401.80)',
}

# first designator of a line -> (MPN, Manufacturer) for the Western shops, where the LCSC part
# is a brand those shops do not stock. Same value, tolerance, package and rating.
WESTERN = {
    'R9':  ('RC0402FR-0710KL', 'YAGEO'),               # 10k 1% 0402      (LCSC: UNI-ROYAL)
    'R15': ('RC0402FR-07100KL', 'YAGEO'),              # 100k 1% 0402
    'R21': ('RC0402FR-0724RL', 'YAGEO'),               # 24R 1% 0402 (do not substitute value)
    'R25': ('RC0402FR-074K99L', 'YAGEO'),              # 4.99k 1% 0402
    'D4':  ('150060GS75000', 'Wurth Elektronik'),      # green LED 0603   (LCSC: Everlight)
    'J2':  ('61300311121', 'Wurth Elektronik'),        # 1x3 2.54 mm male, vertical
    'J3':  ('61300511121', 'Wurth Elektronik'),        # 1x5
    'J5':  ('61300811121', 'Wurth Elektronik'),        # 1x8
    'J4':  ('61302021121', 'Wurth Elektronik'),        # 2x10 2.54 mm male, vertical
    'U7':  ('IF0505S-2WR3', 'MORNSUN'),                # original of the EVISUN clone (ORDERING 2.2)
    'U9':  ('ADUM3160BRWZ', 'Analog Devices'),         # tube; the -RL reel version is the same part
    'U3':  ('ADS1299-4PAGR', 'Texas Instruments'),     # 4-channel test build (2026-12-21); -4PAG tray is the same part
}
NOTES = {
    'J1': 'exact USB4105-GF-A (LCSC: only ~10 left); the -120 variant (1.2 mm stakes, LCSC C5184243) fits too',
    'U6': 'TPS72325DBVR: the M3 orderable does not exist; either die may ship (S5-003/S5-008, check -2V5 at bring-up)',
    'U1': 'STM32F446RET6 tray or STM32F446RET6TR cut tape',
    'U3': 'only 1: ADS1299-4PAGR (4 channels, same pinout) at ti.com ($40.56, 2026-12-18); the 8-channel ADS1299 comes later for board 2',
    'U10': 'genuine TI only; reject TECH PUBLIC/UMW clones',
    'U7': 'regulated 5V->5V 2W, pinout 1 +Vin / 2 -Vin / 4 -Vout / 6 +Vout (ORDERING 1.2, 2.2)',
    'U9': 'authorised distributors only (patient isolation)',
    'R21': '24 ohm 1% only (ADuM3160 termination)',
    'C55': 'C0G only',
    'C63': 'C0G only',
    'Y1': '8 MHz CL 10 pF only (ORDERING 1.2); YXC replaces TXC 7V-8.000MDDQ-T (2026-12-21)',
}

def spare(first):
    if first.startswith(('R', 'C', 'L')):
        return 5
    if first.startswith('D'):
        return 3
    return 0                     # ICs, crystal, connectors, U7: exactly BOARDS (user decision 2026-12-17)

lines = []
for r in csv.DictReader(open(os.path.join(HERE, 'EEG_HAND_SOLDER.csv'))):
    refs = r['Designator'].split(',')
    first = refs[0]
    wmpn, wmfr = WESTERN.get(first, (r['MPN'], r['Manufacturer']))
    o = ORDER_OVERRIDE.get(first, {})
    if o:
        r = dict(r, MPN=o['mpn'], LCSC=o['lcsc'], Manufacturer=o.get('mfr', r['Manufacturer']))
        wmpn, wmfr = o['mpn'], o.get('mfr', wmfr)
    lines.append(dict(refs=refs, ref='/'.join(refs), first=first,
                      qty=TOTAL_OVERRIDE.get(first, int(r['Qty']) * boards + spare(first)),
                      value=r['Value'], fp=r['Footprint'], mpn=r['MPN'], mfr=r['Manufacturer'],
                      lcsc=r['LCSC'], wmpn=wmpn, wmfr=wmfr, note=NOTES.get(first, ''),
                      desc='%s %s' % (r['Value'], r['Footprint']),
                      shop=CHOSEN.get(first, 'LCSC'),
                      lcsc_usd=LCSC_USD.get(ORDER_OVERRIDE.get(first, {}).get('lcsc', r['LCSC']), ''),
                      dk_pln=DIGIKEY_PLN.get(first, '')))

os.makedirs(out, exist_ok=True)

def write(name, header, row, delim=',', only=None):
    with open(os.path.join(out, name), 'w', newline='') as fh:
        w = csv.writer(fh, delimiter=delim)
        w.writerow(header)
        for l in lines:
            if only is None or l['shop'] == only:
                w.writerow(row(l))

LCSC_HDR = ['Quantity', 'LCSC Part #', 'Manufacturer Part Number', 'Manufacturer', 'Comment', 'Designator',
            'Footprint', 'Note']
lcsc_row = lambda l: [l['qty'], l['lcsc'], l['mpn'], l['mfr'], l['value'], l['ref'], l['fp'], l['note']]
DK_HDR = ['Quantity', 'Manufacturer Part Number', 'Manufacturer', 'Customer Reference', 'Description', 'Note']
dk_row = lambda l: [l['qty'], l['wmpn'], l['wmfr'], l['ref'], l['desc'], l['note']]
# recommended split: what to actually buy where
write('BUY_LCSC.csv', LCSC_HDR, lcsc_row, only='LCSC')
write('BUY_DIGIKEY.csv', DK_HDR, dk_row, only='DigiKey')
# complete per-shop files (every line) for comparing
write('LCSC_BOM.csv', LCSC_HDR, lcsc_row)
write('DIGIKEY_BOM.csv', DK_HDR, dk_row)
write('MOUSER_BOM.csv',
      ['Mfr Part Number', 'Manufacturer', 'Quantity', 'Customer Part Number', 'Description', 'Note'],
      lambda l: [l['wmpn'], l['wmfr'], l['qty'], l['ref'], l['desc'], l['note']])
write('TME_BOM.csv',
      ['Symbol', 'Quantity', 'Manufacturer', 'Comment', 'Note'],
      lambda l: [l['wmpn'], l['qty'], l['wmfr'], l['ref'], l['note']], delim=';')
write('FARNELL_BOM.csv',
      ['Manufacturer Part Number', 'Quantity', 'Manufacturer', 'Line Note', 'Description', 'Note'],
      lambda l: [l['wmpn'], l['qty'], l['wmfr'], l['ref'], l['desc'], l['note']])
write('COMPARE.csv',
      ['Designator', 'Qty', 'Description', 'MPN (DigiKey/Mouser/TME/Farnell)', 'MPN (LCSC)', 'LCSC code',
       'LCSC unit USD (2026-12-17)', 'DigiKey unit PLN net (2026-12-17)', 'Mouser unit', 'TME unit',
       'Farnell unit', 'Chosen shop', 'Note'],
      lambda l: [l['ref'], l['qty'], l['desc'], l['wmpn'], l['mpn'], l['lcsc'],
                 l['lcsc_usd'], l['dk_pln'], '', '', '', l['shop'], l['note']])

# LCSC_BOM_ALL.csv: EVERY fitted part on the board (JLC-assembled ones too), for buying everything
# at LCSC; "Fitted by" tells which lines JLC already places if the JLC PCBA order is kept.
NO_LCSC_NOTE = 'no LCSC code: LCSC matches by MPN; if not found buy at DigiKey'
full = list(csv.DictReader(open(os.path.join(HERE, 'EEG_FULL_BOM.csv'))))
with open(os.path.join(out, 'LCSC_BOM_ALL.csv'), 'w', newline='') as fh:
    w = csv.writer(fh)
    w.writerow(['Quantity', 'LCSC Part #', 'Manufacturer Part Number', 'Manufacturer', 'Comment', 'Designator',
                'Footprint', 'Fitted by', 'Note'])
    n_all = 0
    for r in full:
        refs = r['Designator'].split(','); first = refs[0]
        q = TOTAL_OVERRIDE.get(first, int(r['Qty']) * boards + spare(first)); n_all += q
        o = ORDER_OVERRIDE.get(first)
        if o:
            r = dict(r, MPN=o['mpn'], LCSC=o['lcsc'], Manufacturer=o.get('mfr', r['Manufacturer']))
        note = '; '.join(x for x in (NOTES.get(first, ''), '' if r['LCSC'] else NO_LCSC_NOTE) if x)
        w.writerow([q, r['LCSC'], r['MPN'], r['Manufacturer'], r['Value'], '/'.join(refs), r['Footprint'],
                    r['Fitted by'], note])

# BUY_TI.csv: every TI chip on the board, with the orderable TI's own store (ti.com) has in stock.
# Snapshot 2026-12-18 from the ti.com part-details pages (schema.org availability, 1-99 price, USD).
# The TI store sells cut tape in any quantity, so R/T (reel size) and G4 suffixes are the same die.
TI = {  # first designator: (OPN to buy, ti.com stock, unit USD 1-99, note)
    'U2':  ('TPS60403DBVRG4', 'in stock', 1.729,
            'TPS60403DBVR is out of stock at ti.com; DBVRG4 is the same part (DBVT $1.803 also in stock)'),
    'U3':  ('ADS1299-4PAGR', 'in stock', 40.559,
            '4-channel test build (2026-12-21): CH5-CH8 unused, leave J4 pins 9, 11, 13, 15 unplugged; -4PAG tray $48.65'),
    'U4':  ('TPS73225DBVR', 'in stock', 1.53, ''),
    'U5':  ('TLV75733PDBVR', 'in stock', 0.294, ''),
    'U6':  ('TPS72325DBVRM3', 'in stock', 4.394,
            'the schematic\'s original new-die part IS sold at ti.com (not at LCSC/DigiKey); '
            'DBVR $3.602 also in stock (legacy die possible: bring-up check 6)'),
    'U10': ('TPD4E1B06DCKR', 'in stock', 0.448, 'genuine TI'),
}
TI_ALT = [  # (designator, OPN, stock, unit USD 1-99, note): same TQFP-64 and pinout; NOT bought now
    ('U3 later', 'ADS1299IPAGR', 'OUT OF STOCK', 79.37,
     'NOT NOW: the 8-channel part for board 2, after the 4-channel board works. IPAG tray $90.77, also out of stock'),
    ('U3 option', 'ADS1299-6PAGR', 'in stock', 52.015,
     'NOT NOW: 6 channels, CH7-CH8 unused. -6PAG tray $60.58'),
]
TI_FAMILY = {'TPS60403DBVRG4': 'TPS60403', 'ADS1299IPAGR': 'ADS1299', 'TPS73225DBVR': 'TPS732',
             'TLV75733PDBVR': 'TLV757P', 'TPS72325DBVRM3': 'TPS723', 'TPD4E1B06DCKR': 'TPD4E1B06',
             'ADS1299-6PAGR': 'ADS1299-6', 'ADS1299-4PAGR': 'ADS1299-4'}
ti_url = lambda opn: 'https://www.ti.com/product/%s/part-details/%s' % (TI_FAMILY[opn], opn)
ti_total = 0.0
with open(os.path.join(out, 'BUY_TI.csv'), 'w', newline='') as fh:
    w = csv.writer(fh)
    w.writerow(['Designator', 'Qty', 'BOM part', 'TI orderable to buy', 'ti.com stock 2026-12-18',
                'Unit USD (1-99)', 'Line USD', 'Note', 'ti.com link'])
    for r in full:
        if r['Manufacturer'] != 'Texas Instruments':
            continue
        refs = r['Designator'].split(','); first = refs[0]
        q = TOTAL_OVERRIDE.get(first, int(r['Qty']) * boards + spare(first))
        opn, stock, usd, note = TI[first]
        if stock == 'in stock':
            ti_total += q * usd
        w.writerow([' / '.join(refs), q, r['MPN'], opn, stock, usd, '%.2f' % (q * usd), note, ti_url(opn)])
    for ref, opn, stock, usd, note in TI_ALT:
        q = TOTAL_OVERRIDE['U3']
        w.writerow([ref, q, 'ADS1299IPAGR', opn, stock, usd, '%.2f' % (q * usd), note, ti_url(opn)])

print('boards %d: %d lines, %d parts per shop file -> %s'
      % (boards, len(lines), sum(l['qty'] for l in lines), out))
for shop in ('LCSC', 'DigiKey', 'TI'):
    ls = [l for l in lines if l['shop'] == shop]
    print('  buy at %s: %d lines, %d parts' % (shop, len(ls), sum(l['qty'] for l in ls)))
usd = sum(l['qty'] * l['lcsc_usd'] for l in lines if l['shop'] == 'LCSC' and l['lcsc_usd'])
print('  LCSC_BOM_ALL.csv: %d lines, %d parts (every fitted part)' % (len(full), n_all))
print('  BUY_TI.csv: TI chips in stock at ti.com $%.2f (U3 ADS1299-4PAGR included)' % ti_total)
print('  LCSC estimate: $%.2f' % usd)
