# Pre-fab findings (2026-12-17, Reviewer)

Board `029d68df…` (user-refilled, saved 13:31). Counts: CRITICAL 0, HIGH 0, MEDIUM 3, LOW 3, INFO 4.
F-001 to F-003 are about the fab package and process. Nothing in the copper needs to change.

## F-001 [MEDIUM] Fab — hardware/fab is stale; regenerate the whole package from this board
- Source: `jlc_bom_cpl.py` run on a scratch netlist and pos file, compared with `hardware/fab/`. Also the zip date.
- Location: `hardware/fab/EEG_gerbers.zip`, `EEG_JLC_CPL.csv`, `EEG_HAND_SOLDER.csv` (all 2026-11-29 19:40).
- Evidence:
  - The zip predates the stitching cycle (via 140 → 189), P-6b thermals, P-10, rev A and the user's edits.
  - CPL differs for C4, C16, C22 and R12.
  - HAND_SOLDER has the old U2/U6 values (TPS60403DBV, TPS72325DBVT).
  - The staged files in `.kicad-review/stitch/fab_staging/` are byte-identical to what the script produces from this board. They are current.
  - A scratch plot with drill marks None gives 0 D03 on Edge_Cuts. All 11 layers, drill and maps are present.
- Fixability: manual. The user writes `hardware/fab`.
- Suggested fix:
  1. With KiCad closed, copy the three staged CSVs to `hardware/fab/`.
  2. Plot Gerbers from this exact board: `kicad-cli pcb export gerbers -l F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts --subtract-soldermask`, without `--board-plot-params`.
  3. Export drill with `kicad-cli pcb export drill --format excellon --excellon-separate-th --generate-map --map-format gerberx2`.
  4. Run all of these from a scratch copy, or move `.kicad_pro` aside, because kicad-cli rewrites it.
  5. Zip, confirm `grep -c D03 *Edge_Cuts*` = 0, and commit the board, sheets and fab together.
  6. The scratch set, with hashes in `analysis/gerbers_scratch_sha256.txt`, is a reference.

## F-002 [MEDIUM] Fab — saved plot settings still have drill marks on (carried over from PO-002)
- Source: the `(pcbplotparams)` block in the board.
- Location: `EEG_Kicad_Project.kicad_pcb`: `(drillshape 1)`, `(subtractmaskfromsilk no)`, `(usegerberextensions no)`.
- Evidence: unchanged since PO-002. With these settings, a GUI plot or `--board-plot-params` puts drill-mark flashes into Edge_Cuts, which JLC mills.
- Fixability: manual.
- Suggested fix: plot as in F-001, or set Drill marks = None in the GUI Plot dialog and save. Either way, check Edge_Cuts D03 = 0 before upload.

## F-003 [MEDIUM] Assembly — CPL rotations are raw KiCad angles; check polarity in JLC's preview (carried over from PO-001)
- Source: PO-001. The CPL still carries the board angles unchanged (staged CPL = generator output).
- Location: U1, U4, U5, U8, U9, D1–D4, SW1.
- Evidence: see the PO-001 pin-1 table in `.kicad-review/preorder/FINDINGS.md`. U8 (USBLC6) and U4/U5 (SOT-23-5) are the high-consequence ones.
- Fixability: manual, in the JLC order UI.
- Suggested fix: match each pin-1 dot or cathode bar to the PO-001 table in the JLC placement preview before paying.

## F-004 [LOW] Routing look — small jogs in the two user edits
- Source: `analysis/useredit.txt`, renders `analysis/srb1f_F.png`, `analysis/via_m2v5_F.png`, `analysis/front_useredits_F.png`.
- Location:
  - SRB1_F at the spine top: (162.45,125.95) → 45° 0.50 mm → flat 1.10 mm (163.9,125.6) → 45° 8.08 mm. That is two same-direction bends 1.1 mm apart: a lane-change jog.
  - -2V5 via: a 0.16 mm flat nub (153.55→153.712, y 123.8) before the 45° into U3.32.
- Evidence: electrically fine. SRB1_F clears everything by at least 0.25 mm and -2V5 by at least 0.25 mm. Both edits are cleaner than the routes they replace: the old SRB1_F had a 0.21 mm 45° nub, and the old -2V5 via sat under the U3 body. The only issue is the lessons §3 "single 45° bend" look.
- Fixability: manual, optional.
- Suggested fix: leave as is. If you want it tidier, do two things:
  - Put the -2V5 via on the pad's 45° line, about (153.55,123.64), and drop the nub.
  - Start the SRB1_F diagonal at the junction (line x+y=288.4) and end it with a flat into C55.2. If you do, re-check the gap to the GND via (165.2,122.2) and refill.

## F-005 [LOW] DRC hygiene — the TP6 lib_footprint_mismatch exclusion was dropped
- Source: DRC JSON compared with `.kicad_pro` `drc_exclusions`, and `git diff HEAD`.
- Location: TP6 (145.9,128.4). The exclusion key still points to the old position, (145.9,127.6).
- Evidence: TP6 was moved during the stitching cycle (base2 is already at 128.4), and KiCad then dropped the stale exclusion from `.kicad_pro`. DRC now lists it as a non-excluded warning. It is the same mismatch checked in e672e82 (TP6 fields moved on purpose).
- Fixability: manual (GUI DRC → right-click → Exclude).
- Suggested fix: exclude it again so the clean state reads "6 excluded, 0 open". This does not matter for fab.

## F-006 [LOW] DFM — two vias are 0.145 mm from other-net SMD pads (carried over from PO-003, unchanged)
- Source: `.kicad-review/ripup/checks/viapad.py` at 0.2.
- Location:
  - +3V3 via (126.9,113.45) is 0.145 mm from U9.15 (GND).
  - Net-(D3-K) via (147.4,153.1) is 0.145 mm from C26.2 (GND).
  - 5 more vias below 0.2 are to same-net pads: U9.14, Y1.2, U1.22 MISO, R15.2, C21.2/C18.2.
- Evidence: the same 7 vias as work3 and the preorder board. None is in the user-edit areas. The vias are tented and JLC's mask opening is about 0.05 mm, so the risk is a thin mask web, not a short.
- Fixability: manual, optional.
- Suggested fix: accept. Or nudge the two 0.145 mm vias about 0.06 mm along their stubs, then refill and run DRC.

## F-007 [INFO] User-edit areas — PASS
- Source: `scripts/useredit.py`, DRC, renders.
- Location: -2V5 via (153.55,123.8); SRB1_F north lane.
- Evidence:
  - **-2V5 via:**
    - It is 0.25 mm from the GND fill on F, In1 and B, and 0.80 mm from the nearest other-net pad.
    - Its gap to the U3.32 pad edge is 0.30 mm, which meets the 0.2 rule.
    - On In2 it sits inside the -2V5 plane fill, 1.35 mm from the plane edge.
    - It is outside the U3 body, beside the pin-32 toe.
    - Nothing is left at the old location.
  - **SRB1_F:**
    - The net is one connected piece across 19 pads, and DRC reports 0 unconnected.
    - The stub ends on the U3.17 pad centre.
    - (162.45,125.95) is a three-way node: the U3.17 stub, the 7.8 mm spine to U3.1, and the north run to C55.2. It has no acute angles.
    - Minimum clearance is 0.25 mm.
- Fixability: info-only.
- Suggested fix: none.

## F-008 [INFO] P-6b and stitching follow-ups after refill — PASS
- Source: DRC on the saved fills; fill measurements.
- Location: VERIFY 3b, "must check" items 1–4.
- Evidence:
  - starved_thermal 0, unconnected 0, parity 0.
  - The 3 MISO-via clearance items are gone.
  - U7.2 and U7.4 have no fill within 0.94 mm, so no spokes; both are track-connected.
  - J4 GND pads show 4-spoke reliefs.
  - All 13 copper zones are filled, with islands removed.
- Fixability: info-only.
- Suggested fix: none. Still: do not "Update Footprints from Library" on U2, U3, U6, U7, Y1 or J1–J5.

## F-009 [INFO] Silk — R34 label OK, no silk on exposed copper
- Source: DRC (silk_over_copper and silk_overlap are both warning level: 0 found). Render `analysis/silk_R34_F.png`.
- Location: R34 Reference (3.54,0) at about (164.5,137.6).
- Evidence:
  - The label is unchanged from work3: 0.201 mm from the GND via disc.
  - It reads as the top of the R34/C63/C72 column.
  - The new -2V5 via is about 1 mm from the U3 corner mark.
  - The Gerbers are plotted with silk minus mask.
- Fixability: info-only.
- Suggested fix: none. The user may glance at the render.

## F-010 [INFO] Analyzer items are all known or false positives
- Source: `analysis/pcb.json`, `analysis/gerbers.json`, compared with `.kicad-review/preorder/analysis/`.
- Evidence:
  - KO-001 ×6: rule areas that allow these items.
  - PM-002 J4 0.23 mm courtyard to edge (pads 1.16 mm).
  - PM-002 FID2 0.75 mm: PO-004, optional.
  - DFM-001/002 annular ring 0.1 mm: JLC 4-layer minimum is 0.25/0.15 vias, so 0.5/0.3 is fine.
  - FD-001: no bottom fiducials; the bottom is hand-soldered.
  - TE-001 test-point coverage.
  - CC-002 0.15 mm on E_BIAS, ADS_DRDY, ADS_RESET: this is the SPI/AFE class width, above JLC's 0.09.
  - GR-004 B.Paste ratio.
  - PO-010 (DRDY EXTI) is fixed in the working-tree firmware: `.ioc` PA3 falling and EXTI3 enabled. It is not committed yet.
- Fixability: info-only.
- Suggested fix: none.
