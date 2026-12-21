# Shopping list — 2 boards (1 ADS1299-4 for board 1), 2026-12-17, U3 updated 2026-12-21

Made by `hardware/fab/shopping_list.py 2` from `EEG_HAND_SOLDER.csv` (re-run after BOM changes).
Hand-solder parts: 26 lines, 175 parts. ICs, crystal, connectors: exactly 2 (no spares); passives +5, LED +3.

## Decided 2026-12-21: no JLC assembly
Bare PCBs from JLC (`../EEG_gerbers.zip` only; HASL; no stencil). Everything else is hand-soldered and bought from **`LCSC_BOM_ALL.csv`**, except CL10A106KP8NNNC (C19/C20/C27), CGA3E1C0G2A103JT0Y0E (C63, C0G only), and USB4105-GF-A (J1), which are bought elsewhere. **Y1 = YXC XL2EL89CMI-111YLC-8M, LCSC C42388155** (replaces TXC 7V-8.000MDDQ-T; same footprint and CL 10 pF). U2, U10–U12 (C840093) and U3 ADS1299-4PAGR are bought at LCSC; the user confirmed they are Texas Instruments. The split below is the earlier plan (JLC PCBA + hand-solder lines).

## Recommended split (price/stock check 2026-12-17, superseded 2026-12-21)

| Order | File | Contents | Estimate |
|---|---|---|---|
| JLCPCB | `../EEG_gerbers.zip`, `../EEG_JLC_BOM.csv`, `../EEG_JLC_CPL.csv` | 5 PCBs (4L JLC04161H-7628, 1.6 mm, HASL, tented vias) + Economic PCBA, 66 basic parts | JLC quote |
| LCSC | `BUY_LCSC.csv` → lcsc.com/bom | 21 lines, 162 parts: all passives, U1, U4–U9 (U6 = TPS72325DBVR), U7, J2–J5 | ~$48 |
| TI.com | `BUY_TI.csv`, row U3 | **U3 = ADS1299-4PAGR ×1** (4-channel test build, 2026-12-21) | $40.56 |
| DigiKey (or TME) | `BUY_DIGIKEY.csv` → BOM Manager | U10–U12 ×6 (genuine TI), U2 ×2, Y1 ×2, J1 ×2 | ~49 PLN net |

Why:
- LCSC is cheapest or the only stocked source for most lines. DigiKey PL is out of stock on C31, C55, R25 (backorder to 2027) and lacks C63 and the U7 converter.
- STM32F446RET6: LCSC $12.09 ≈ DigiKey 43.96 PLN; LCSC has stock (3,782). ADuM3160: LCSC $5.11 vs DigiKey 46.97 PLN. TPS72325DBVR: LCSC $0.73 vs DigiKey 17.02 PLN.
- U2 TPS60403DBVR, U10–U12 TPD4E1B06DCKR (genuine TI) and Y1 TXC 7V-8.000MDDQ-T are not at LCSC. J1 USB4105-GF-A has only ~10 left at LCSC.
- **U3 (decided 2026-12-21): one ADS1299-4PAGR from ti.com for board 1** (4 channels, same footprint and pinout, no board change). Board 2 waits for the 8-channel ADS1299 (out of stock at ti.com; LCSC $192 on 12-01; DigiKey PL 401.80 PLN). With the -4 fitted, leave J4 pins 9, 11, 13, 15 (CH5–CH8) unplugged. Details: ORDERING_AND_DECISIONS 2.4b.
- The small DigiKey order (~49 PLN) may pay shipping: check DigiKey PL's free-shipping threshold, or buy those 4 lines at TME (Polish, cheap shipping) if TME stocks them. TME, Mouser and Farnell could not be checked from here (blocked or timed out).
- All parts can be bought in quantities of 1–2, except LCSC's BOOMELE 1×3 header (J2, C49257: minimum 20 pcs, a few cents).

## TI.com option (stock check 2026-12-18): `BUY_TI.csv`
All 6 TI chip lines (U2, U3, U4, U5, U6, U10–U12) with the part number to order at ti.com, its stock, the 1–99 price and a link. TI's store sells cut tape in any quantity.
- In stock: U2 as **TPS60403DBVRG4** (DBVR is out of stock; same part), U4 TPS73225DBVR, U5 TLV75733PDBVR, **U6 TPS72325DBVRM3**, U10–U12 TPD4E1B06DCKR (genuine TI). About **$18.58** for 2 boards, before shipping.
- **U6:** ti.com sells the TPS72325DBVRM3 named in the schematic. This contradicts the 2026-12-17 note that it "is not orderable": the part is only missing at LCSC and DigiKey. Buying it at TI removes the legacy-die risk (S5-003/S5-008).
- **U3: buy the ADS1299-4PAGR ($40.56) here (decided 2026-12-21).** The ADS1299IPAG and IPAGR are out of stock at ti.com; the file keeps them, and the ADS1299-6PAGR ($52.02), as "not now" rows. Both use the same TQFP-64 and pinout, so they need no board change. Unused channels are CH7–CH8 (-6) or CH5–CH8 (-4). The datasheet says to tie unused inputs to AVDD, but on this board they stay wired to J4, so leave those electrodes unplugged and power those channels down in firmware (CHnSET PD=1). Firmware also has to accept the different ID register (NU_CH).

## Complete per-shop files (every line, for your own comparison)
`LCSC_BOM_ALL.csv`: **every fitted part on the board** (48 lines, 408 parts for 2 boards incl. spares), with a "Fitted by" column (JLC / user). Keep the JLC lines only if you drop JLC's PCBA order. Lines without an LCSC code (U2, U10–U12, Y1) match by MPN; buy them at DigiKey if LCSC has no genuine part.
`LCSC_BOM.csv`, `DIGIKEY_BOM.csv`, `MOUSER_BOM.csv`, `TME_BOM.csv` (semicolon), `FARNELL_BOM.csv`; `COMPARE.csv` has the 2026-12-17 LCSC (USD) and DigiKey (PLN net) unit prices, empty Mouser/TME/Farnell columns and the chosen shop.
Western shops get equivalents for LCSC-only brands: YAGEO RC0402FR-07… resistors, Würth WR-PHD headers (61300311121, 61300511121, 61300811121, 61302021121), Würth 150060GS75000 LED, Mornsun IF0505S-2WR3, ADUM3160BRWZ (tube), ADS1299-4PAGR (U3, 4-channel build).

## Do not substitute (ORDERING_AND_DECISIONS 1.2)
U10–U12 genuine TI (reject TECH PUBLIC/UMW); R21–R24 24 Ω 1 %; C55–C63 C0G; Y1 8 MHz CL 10 pF; U7 regulated, pinout 1 +Vin / 2 −Vin / 4 −Vout / 6 +Vout. Buy U3 and U9 only from LCSC/DigiKey/Mouser/TME/Farnell/TI, not brokers.
**U6:** buy TPS72325DBVR. The TPS72325DBVRM3 named in the schematic is not an orderable part; either TI die may ship (review S5-003/S5-008: LOW). At bring-up, scope −2V5 at power-up and under load; if it misbehaves, remove C16 (10 µF) so U6's input has only C22 (2.2 µF).

## Not on the BOM
- USB-C cable; 3.3 V SWD probe for J3
- Electrode cable for J4 (2×10, 2.54 mm: odd pins 1–15 CH1–CH8, 17 REF, 19 BIAS, even pins GND), gold cup electrodes, Ten20 paste
- M3 screws/standoffs ×4 per board
- Soldering: no-clean gel flux, solder wick, 0.3–0.5 mm solder, Kapton tape, isopropyl alcohol
