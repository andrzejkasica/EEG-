# Fabrication notes — DRAFT (Task 5 input)

Status: draft written from the pcb-design-guide review (2026-11-26). Items marked **[DECIDE]** need a user
decision before ordering. Template: `~/.claude/skills/pcb-dfm-fabrication/reference.md` § Fab drawing notes.
For JLCPCB most of these become order-form options; keep this file as the record of what was chosen and why.

> **V2 / rev B (2026-12-23):** In2 is GND / GND_PRI like In1, and the rails are on the outer layers. The plane and via rows below describe V1; see `ORDERING_AND_DECISIONS.md` 4.6-4.7. The order options are unchanged.

## Board facts (from the .kicad_pcb, 2026-11-26)
| Item | Value |
|---|---|
| Outline | 80 × 60 mm rectangle + U7 isolation slot (1 mm wide, x 120.5–121.5, y 137.5–146.5) |
| Layers / stackup | 4 L, JLC04161H-7628: F 35 µm / 7628 prepreg 0.2104 mm (εr 4.4) / In1 15.2 µm / core 1.065 mm (εr 4.6) / In2 15.2 µm / 7628 0.2104 mm / B 35 µm; finished 1.6 mm |
| Plane assignment | In1 = GND_PRI (x ≤ 118) and GND (x ≥ 124); In2 = +5V_PRI / +3V3 / +5V / ±2V5 islands + GND fill |
| Vias | 278 × 0.3 mm drill: 190 at 0.6 mm pad (ring 0.15), 88 at 0.5 mm pad (ring 0.10) |
| Other holes | 30 × 1.0 mm (headers), 2 × 0.65 mm (J1 pegs, NPTH), 4 × 3.2 mm (M3 mounting, NPTH) |
| Min track / space | 0.1 mm floor (board rule); SPI/AFE netclasses 0.15 / 0.1 mm |
| Controlled impedance | USB D+/D− (primary J1–U8–U9) and USB_OTG_FS (U9–U1): 90 Ω diff, L1 over In1, 0.28/0.20 mm |
| Isolation | 6 mm barrier x 118–124 on all layers, U7 slot; functional isolation only (not IEC 60601) |

## Draft notes
1. Fabricate per IPC-6012 Class 2; IPC-A-600 Class 2 acceptance.
2. Material: FR-4, IPC-4101 /99 or /124 (Tg ≥ 150 °C, Td ≥ 325 °C), lead-free compatible, UL 94 V-0
   (JLC04161H-7628 standard material). **DECIDED 2026-11-29:** JLC standard material.
3. Thickness 1.60 mm ± 10 %.
4. 4 layers, stackup JLC04161H-7628 (order F, In1, In2, B as above).
5. Copper: outer 1 oz finished, inner 0.5 oz (stackup default).
6. Impedance: 90 Ω ± 10 % differential, L1 referenced to In1, nets USB D±/UD±/USB_OTG_FS_DP/DM.
   Fab may adjust width/gap. **DECIDED 2026-11-29:** no impedance control (USB is full speed only).
   Pair length mismatch checked: primary path ~0.7 mm, secondary ~0.9 mm (≈5 ps vs an 83 ns bit), no tuning needed.
7. Minimum trace/space 0.1/0.1 mm as designed.
8. Finished holes per drill file; PTH ± 0.075 mm, NPTH ± 0.05 mm; vias: plating integrity only.
9. Via treatment: tented/plugged and covered (IPC-4761 Type IV or the fab's "tented vias" option) for all vias.
   **DECIDED 2026-11-29:** standard tented vias. After the re-route no via sits in or touches an SMD pad (vias kept ≥0.15 mm from pads, target 0.2 mm).
10. Solder mask: LPI green, both sides.
11. Silkscreen: white, both sides (bottom carries "EEG ADS1299 8CH REV A 2026-11", mirrored; V2: "REV B 2026-12").
12. Surface finish: **HASL** (DECIDED 2026-12-17, cost; lead-free if RoHS is wanted). ENIG would give flatter pads for the 0.5 mm-pitch U1/U3; accepted trade-off.
13. Outline per Edge.Cuts incl. the 1 mm U7 slot (routed, NPTH); tolerance ± 0.2 mm.
14. Bow and twist ≤ 0.75 %.
15. 100 % bare-board electrical test (JLC default for multilayer).
16. Fab marking (order number) only on the bottom side away from text and pads ("specify location" option), or none.
17. No added copper/thieving inside the board outline without approval.
18. Assembly (2026-11-29): JLC **Economic** PCBA, top side, SMD only (98 parts). Everything else is hand-soldered; see `docs/ORDERING_AND_DECISIONS.md` 1.0 and `hardware/fab/`.

## Open layout items that affect fab (from the review, 2026-11-26)
- C1: 97 vias with 0.10 mm ring (0.5/0.3), 42 at 0.6/0.3 (count 2026-11-29). Within JLC multilayer capability (verify on the current capability page); upsize to 0.6 mm where space allows if you want ≥ 0.125 mm.
- Zone refill (B) and save before Gerber export; check Gerbers in a viewer (stale fills are a common release error).
- Assembly package (BOM/CPL/assembly drawing) still to do: see pcb-dfa-assembly; consigned parts U2, U6, U10–U12, Y1 per docs/ORDERING_AND_DECISIONS.md.
