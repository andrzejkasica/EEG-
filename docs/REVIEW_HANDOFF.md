# EEG board — pre-order review handoff (2026-12-02)

> **Superseded 2026-12-17:** the open items below were closed in the stitching cycle (`.kicad-review/stitch/`) and the pre-fab check (`.kicad-review/prefab/REVIEW.md`); `hardware/fab` was regenerated from the revision A board. Kept as a record.
>
> **Status (2026-12-02 21:45):** full pre-order review done; no CRITICAL/HIGH. Open items and fixes are in `.kicad-review/preorder/REVIEW.md` (latest update at the bottom). Sections below describe the state before the review and the user's later edits.

Read first: `docs/ORDERING_AND_DECISIONS.md` (rules, do-not-substitute list, decision log) and `~/.claude/skills/pcb-design-guide/lessons.md`.
Run `kicad-cli` only on scratch copies of the project (it rewrites `.kicad_pro`). KiCad GUI may be open: check with `pgrep`, ignoring `kicad_interface`.

## 1. Board state
- 4-layer, 1.6 mm, 80.05 × 60.05 mm. Gerber job file says `Finish: None`: **choose ENIG or LF-HASL at JLC** (ENIG preferred for TQFP-64 and the high-impedance analog inputs).
- Branch `task2-schematic-gaps` is merged and pushed to `main` (21ecaf9). Uncommitted: `ORDERING_AND_DECISIONS.md` edits, this file, the board (D+/D- widening, saved 2026-12-02 20:17), firmware DFU files (`dfu_boot.c/.h`, `firmware/tools/`, `main.c`, `usbd_cdc_if.c`), `.kicad_prl`.
- **D+/D- (`/USBC/D+`, `/USBC/D-`) were widened from 0.2 to 0.28 mm by the user on 2026-12-02**, matching the USB net class (0.28 mm width, 0.2 mm gap). Saved board DRC (after zone refill): 0 clearance errors, 0 unconnected, 0 parity issues. The only warnings left are 5 `lib_footprint_mismatch` (J1, U10-U12, TP6) and the U7 `silk_edge_clearance`; all known and excluded.
- **Fab files are STALE.** `hardware/fab/EEG_gerbers.zip`, `EEG_JLC_BOM.csv`, `EEG_JLC_CPL.csv` and `EEG_HAND_SOLDER.csv` date from 2026-11-29 19:40 and predate the D+/D- change. Regenerate from the saved, zone-refilled board after the review (`hardware/fab/jlc_bom_cpl.py` for BOM/CPL; Gerbers via kicad-cli on a scratch copy).
- USB is full speed only (ADuM3160). The 2026-11-29 decision is **no impedance control**. The 24 Ω series resistors R21-R24 (±1%) are the termination; never add more or change them.

## 2. Part numbers and ordering (verified 2026-12-02)
- Schematic MPN/LCSC fields vs `EEG_JLC_BOM.csv` and `EEG_HAND_SOLDER.csv`: **0 mismatches**; all 41 distinct LCSC codes return the same MPN in the JLC catalog and package sizes match footprints.
- Not in order files on purpose: C64-C72 and R43 (DNP), TP1-TP6/TP8/TP9, JP1.
- Cosmetic: schematic Value of U6 reads `TPS72325DBVT` (MPN is correct: **TPS72325DBVRM3**) and U2 reads `TPS60403DBV`. Needs the user's OK before any schematic edit.
- `hardware/list_of_components/Components.txt` is stale (lists ADS1299**C**PAG). The design uses **ADS1299IPAG/IPAGR** (industrial grade, 8 channels; `-4`/`-6` are the 4- and 6-channel parts).
- **JLC Economic PCBA, top side, SMD only:** 98 parts, 33 BOM lines. Check rotations in JLC's placement preview: U1, U4, U5, U8, U9, D1-D4, SW1. Current CPL rotations: U1 90, U8 90, D3 180, the rest 0.
- **User hand-solders 32 parts:** U3, J1, U2, U6, Y1, U10-U12, J2-J5, U7, all bottom-side parts (C31-C37, C39, C74, R9-R11, R14-R17, R38-R40).
- **Buy elsewhere (no LCSC code):** U2 TPS60403DBVR, U6 TPS72325DBVRM3, U10-U12 TPD4E1B06DCKR (**genuine TI only**, plus at least 2 spares), Y1 TXC 7V-8.000MDDQ-T (DigiKey 887-7V-8.000MDDQ-TCT-ND). DigiKey part numbers for the other five are not yet looked up. TI free samples are likely for U2, U6, U10-U12; unconfirmed.
- **U3 ADS1299IPAGR (LCSC C476817): do not buy at LCSC.** The LCSC page on 2026-12-01 showed In-Stock 1 at $192.55 (the JLC catalog's 1,262 was wrong). Buy at TI/DigiKey/Mouser, or request a TI sample of the tray version (IPAG).
- **LCSC stock caveat:** the JLC catalog overstated U3, so confirm each part on lcsc.com before ordering. Catalog figures on 2026-12-01: U7 C7465212 = 49 (lowest), U1 C69336 = 910, U4 C2758473 = 749, U9 C284149 = 4,804, L1-L4 C404746 = 2,758, R21-R24 C270625 = 51,948.

## 3. Things a reviewer should check
1. D+/D- at the J1 end: 0.28 mm tracks next to the USB4105 0.5 mm-pitch pads, and clearance to GND_PRI after refill.
2. J4 is a **2×10 (20-pin)** header: odd pins 1-15 = CH1-CH8, 17 = REF, 19 = BIAS, all even pins GND. The electrode cable has to match.
3. BIASIN (U3 pin 62) is tied to E_BIAS on the electrode side of R35 (added 2026-11-29); firmware must leave `BIAS_MEAS = 0` in normal use.
4. U7 (IF0505S-2WR3, EVISUN clone): minimum load 40 mA; fit R43 (120 Ω) only if +5V at TP8 reads above 5.3 V with U1 held in reset; the original Mornsun part's datasheet has not been checked.
5. Isolation: J2 (UART) and J3 (SWD) are on the patient side. Never connect them to a mains-powered PC with electrodes on a person.
6. Bring-up order: check +5V (TP8), +3V3, ±2.5V before fitting U3; scope D+/D- at both ends (clean edges, no ringing worse than 10-15% of swing).
7. Firmware: DFU/ROM-bootloader path (BOOT0 access and a firmware "enter DFU" command); the ADuM3160 PIN is tied to VDD2, so the PC does not see a detach on MCU reset.

## 4. Sourcing for non-board items (not ordered yet)
- Electrodes: OpenBCI gold cup set (10 electrodes, ribbon cable) or Upside Down Labs gold cups (Tindie). Check the lead termination fits J4 (2×10, 2.54 mm). Ten20 paste. Skin prep gel.
- A snug silicone swim cap can hold the cups in place; mark Cz for repeatable 10-20 positions.
