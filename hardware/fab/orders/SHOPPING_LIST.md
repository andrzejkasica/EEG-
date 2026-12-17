# Shopping list — 2 boards (1 ADS1299), 2026-12-17

Made by `hardware/fab/shopping_list.py 2` from `EEG_HAND_SOLDER.csv` (re-run after BOM changes).
Hand-solder parts: 26 lines, 175 parts. ICs, crystal, connectors: exactly 2 (no spares); passives +5, LED +3.

## Recommended split (price/stock check 2026-12-17)

| Order | File | Contents | Estimate |
|---|---|---|---|
| JLCPCB | `../EEG_gerbers.zip`, `../EEG_JLC_BOM.csv`, `../EEG_JLC_CPL.csv` | 5 PCBs (4L JLC04161H-7628, 1.6 mm, HASL, tented vias) + Economic PCBA, 66 basic parts | JLC quote |
| LCSC | `BUY_LCSC.csv` → lcsc.com/bom | 22 lines, 163 parts: all passives, U1, U4–U9 (U6 = TPS72325DBVR), U7, J2–J5, **U3** | ~$48 + U3 ~$60 |
| DigiKey (or TME) | `BUY_DIGIKEY.csv` → BOM Manager | U10–U12 ×6 (genuine TI), U2 ×2, Y1 ×2, J1 ×2 | ~49 PLN net |

Why:
- LCSC is cheapest or the only stocked source for most lines. DigiKey PL is out of stock on C31, C55, R25 (backorder to 2027) and lacks C63 and the U7 converter.
- STM32F446RET6: LCSC $12.09 ≈ DigiKey 43.96 PLN; LCSC has stock (3,782). ADuM3160: LCSC $5.11 vs DigiKey 46.97 PLN. TPS72325DBVR: LCSC $0.73 vs DigiKey 17.02 PLN.
- U2 TPS60403DBVR, U10–U12 TPD4E1B06DCKR (genuine TI) and Y1 TXC 7V-8.000MDDQ-T are not at LCSC. J1 USB4105-GF-A has only ~10 left at LCSC.
- **U3 ADS1299:** the JLC catalogue shows LCSC C476817 at $59.55 with 147 in stock. On 2026-12-01 LCSC's own page showed $192 and 1 in stock, so **check LCSC's page before paying**. If LCSC is expensive or empty, buy it at TI.com (~$64) or Farnell (~€63 net); DigiKey PL is 401.80 PLN net.
- The small DigiKey order (~49 PLN) may pay shipping: check DigiKey PL's free-shipping threshold, or buy those 4 lines at TME (Polish, cheap shipping) if TME stocks them. TME, Mouser and Farnell could not be checked from here (blocked or timed out).
- All parts can be bought in quantities of 1–2, except LCSC's BOOMELE 1×3 header (J2, C49257: minimum 20 pcs, a few cents).

## Complete per-shop files (every line, for your own comparison)
`LCSC_BOM.csv`, `DIGIKEY_BOM.csv`, `MOUSER_BOM.csv`, `TME_BOM.csv` (semicolon), `FARNELL_BOM.csv`; `COMPARE.csv` has the 2026-12-17 LCSC (USD) and DigiKey (PLN net) unit prices, empty Mouser/TME/Farnell columns and the chosen shop.
Western shops get equivalents for LCSC-only brands: YAGEO RC0402FR-07… resistors, Würth WR-PHD headers (61300311121, 61300511121, 61300811121, 61302021121), Würth 150060GS75000 LED, Mornsun IF0505S-2WR3, ADUM3160BRWZ (tube), ADS1299IPAG (tray).

## Do not substitute (ORDERING_AND_DECISIONS 1.2)
U10–U12 genuine TI (reject TECH PUBLIC/UMW); R21–R24 24 Ω 1 %; C55–C63 C0G; Y1 8 MHz CL 10 pF; U7 regulated, pinout 1 +Vin / 2 −Vin / 4 −Vout / 6 +Vout. Buy U3 and U9 only from LCSC/DigiKey/Mouser/TME/Farnell/TI, not brokers.
**U6:** buy TPS72325DBVR. The TPS72325DBVRM3 named in the schematic is not an orderable part; either TI die may ship (review S5-003/S5-008: LOW). At bring-up, scope −2V5 at power-up and under load; if it misbehaves, remove C16 (10 µF) so U6's input has only C22 (2.2 µF).

## Not on the BOM
- USB-C cable; 3.3 V SWD probe for J3
- Electrode cable for J4 (2×10, 2.54 mm: odd pins 1–15 CH1–CH8, 17 REF, 19 BIAS, even pins GND), gold cup electrodes, Ten20 paste
- M3 screws/standoffs ×4 per board
- Soldering: no-clean gel flux, solder wick, 0.3–0.5 mm solder, Kapton tape, isopropyl alcohol
