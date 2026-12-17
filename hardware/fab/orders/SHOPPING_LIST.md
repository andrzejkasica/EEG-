# Shopping list — 2 boards (1 ADS1299), 2026-12-17

Made by `hardware/fab/shopping_list.py 2` from `EEG_HAND_SOLDER.csv`. Re-run it if the BOM changes.

| Order | What | File / how |
|---|---|---|
| 1. JLCPCB | 5 PCBs (4L JLC04161H-7628, 1.6 mm, HASL, tented vias) + Economic PCBA of 66 basic parts | `EEG_gerbers.zip`, `EEG_JLC_BOM.csv`, `EEG_JLC_CPL.csv`; preview check D1–D3, SW1 |
| 2. LCSC | 19 lines, 158 parts (hand-solder parts with an LCSC code, except J1, U1 and U3) | `orders/LCSC_BOM.csv` → lcsc.com/bom. Approx. $23 (JLC catalogue prices 2026-12-17; LCSC may round small parts up to its pack size) |
| 3. DigiKey | 7 lines, 17 parts: J1 USB4105-GF-A ×2, U1 STM32F446RET6 ×2, U3 ×1, U2 ×2, U6 ×2, U10–U12 ×6, Y1 ×2 | `orders/DIGIKEY_BOM.csv` → DigiKey BOM Manager (matches on Manufacturer Part Number) |

Spares: passives +5 per line, LED +3; ICs, crystal and connectors none (exactly 2 each, user decision 2026-12-17; ORDERING 1.1 had suggested +2 for U10–U12 and Y1). U3: 1 only (user decision), so board 2 can be built without the ADC until a second ADS1299 is bought.

Do-not-substitute (ORDERING_AND_DECISIONS 1.2): U6 = TPS72325DBV**RM3**; U10–U12 genuine TI; R21–R24 24 Ω 1%; C55–C63 C0G. U4's schematic Value says ...DBVT but its LCSC code is the DBVR reel: order by LCSC code.

J1 USB4105-GF-A is bought at DigiKey (LCSC had ~10 left on 2026-12-17). U1 STM32F446 is bought at DigiKey (~$6–8 each vs ~$12 at LCSC, 2026-12-17 search). Biggest LCSC costs now: ADuM3160 2 × ~$5, U7 2 × ~$2.2. Brokers (Win Source, Chipstock …) are cheaper but not authorised: no.

## Not on the BOM
- USB-C cable; 3.3 V SWD probe for J3 (e.g. ST-Link V2 clone or J-Link EDU Mini)
- Electrode cable for J4 (2×10, 2.54 mm: odd pins 1–15 CH1–CH8, 17 REF, 19 BIAS, even pins GND), gold cup electrodes, Ten20 paste
- M3 screws/standoffs ×4 per board
- Soldering: no-clean flux (gel), solder wick, fine solder 0.3–0.5 mm, Kapton tape (shield JLC parts from hot air), isopropyl alcohol
