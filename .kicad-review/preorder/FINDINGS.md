# Pre-order findings (2026-12-02, Reviewer, iteration 1)

Saved by the Orchestrator from the Reviewer's hand-back; the Reviewer could not write this file itself.

**Verdict:** No CRITICAL or HIGH issue found. The schematic, board and part choices are ready for JLCPCB once the two MEDIUM fab-process items are handled: check the CPL rotations in JLC's preview, and regenerate the Gerbers with drill marks off. The other items are LOW/INFO.

**Checked and found correct** (no finding raised):
- **ADS1299 pins and parts.** Every U3 pin matches SBAS499C pp.5-6. AVDD/AVDD1 = +2V5; AVSS/AVSS1/VREFN = −2V5; DVDD = +3V3. RESV1 and DAISY_IN go to DGND; NC, pin 64, SRB2 and BIASREF are open (BIASREF_INT is used). VCAP1 100 µF, VCAP2 1 µF, VCAP3 1 µF‖100 nF and VCAP4 1 µF all go to AVSS; VREFP has 22 µF‖100 nF to VREFN. CLKSEL is pulled to DVDD (internal oscillator), CLK is pulled down, GPIO1-4 have 10 kΩ to DGND. Supplies are inside Recommended Operating Conditions: AVDD−DVDD = −0.8 V, AVSS−DGND = −2.5 V (abs max −3/+0.2 V).
- **Input filter.** 4.99 kΩ + 4.7 nF C0G to SRB1_F. TPD4E1B06DCK pinout matches TI (1 IO1, 2 IO2, 3 GND, 4 IO3, 5 IO4, 6 NC). U10-U12 are properly flipped: pads on B.Cu, pin cycle clockwise seen from the top.
- **Power chain.** Pinouts match the datasheets: U2 TPS60403 (1 OUT, 2 IN, 3 CFLY−, 4 GND, 5 CFLY+), U4 TPS73225, U5 TLV75733P, U6 TPS72325 (1 GND, 2 IN, 3 EN, 4 NR, 5 OUT). U6 EN is tied to −5V (valid bipolar enable). D3 matches TPS723 Fig. 7-1. Cap values meet datasheet min/max for every part, including TPS72325 new-chip CIN/COUT.
- **STM32.** Pin map matches `firmware/firmware.ioc`. The single VCAP_1 has 4.7 µF (DS Table 18). HSE 8 MHz with 10 pF C0G load caps. NRST 10 kΩ + 100 nF. BOOT0 10 kΩ down plus JP1. PB2/BOOT1 pulled down by R18. DP/DM on PA12/PA11; VBUS sensing disabled in `usbd_conf.c`. SPI CPHA = 2nd edge.
- **USB.** CC1/CC2 5.1 kΩ to GND_PRI. USBLC6 pinout matches ST. ADuM3160: PDEN/SPU tied to VDD1, SPD/PIN/VBUS2 to VDD2 (full speed both sides). VBUS1/VDD1/VDD2 caps within 2.7 mm of their pins (limit 10 mm, Rev D p.11). VBUS capacitance 4.9 µF.
- **Isolation.** Barrier rule area on all 4 layers; plane edges 6.2 mm apart on every layer; 6 mm DRC rules pass; no track or via crosses the barrier.
- **SW1.** TS-1187A footprint pairing matches the XKB drawing (A-B common, C-D common, pitch 6.0 × 3.75 mm).
- **Fab files.** Gerber zip equals the current board except the known D+/D- change (see BASELINE). CPL equals the board positions; no bottom-side or THT rows.

## PO-001 [MEDIUM] Fab — CPL rotations are raw KiCad angles: verify polarity-critical parts in JLC's preview
- Source: manual check of `hardware/fab/EEG_JLC_CPL.csv` vs board pad coordinates; kicad-happy `jlcpcb` rotation table; JLC DB package names.
- Location: CPL rows U1 (90), U4 (0), U5 (0), U8 (90), U9 (0), D1/D2/D4 (0), D3 (180), SW1 (0).
- Evidence: the CPL carries KiCad rotations unchanged (all 98 rows equal the board). Community correction tables list offsets for SOT-23/-5/-6 (+180°) and LQFP/SOIC (+270°). U8 (USBLC6) at 180° off would put its VBUS pin on GND_PRI and GND on +5V_PRI, so the internal Zener shorts the host's VBUS. SOT-23-5 (U4, U5) at 180° off leaves GND unconnected and NR/OUT on the IN pads.
  - **Pin-1 targets for the preview** (board top view, north up):
    - U1: pin 1 at the SW corner, on the south edge; pins 1-16 run west to east (133.25, 125.68).
    - U4, U5: pin 1 at the NW pad (west side, north end).
    - U8: pin 1 at the SW pad (112.00, 128.94), south row; VBUS is the middle of the north row.
    - U9: pin 1 at the NW corner (west side, north end).
    - D1, D2, D4: cathode on the west pad. D3: cathode on the east pad (145.65, 157.6).
    - SW1: symmetric under 180°.
  - Confidence that the raw angles are wrong for JLC: moderate for SOT-23-5/6 and LQFP/SOIC, low for LEDs/SOD-323. Confidence in the target table: high.
- Fixability: manual
- Suggested fix: In JLC's placement preview, match each pin-1 dot or cathode bar to the table, rotating in the JLC UI or the CPL. Record the corrections in `jlc_bom_cpl.py`. Ask JLC to confirm U1, U8 and U9.
- Risk if changed: Low (CPL only). Match against the pin-1 table, not the offset table.

## PO-002 [MEDIUM] Fab — saved Gerber plot settings add drill marks on every layer, Edge.Cuts included
- Source: kicad-cli `pcb export gerbers --board-plot-params` on a scratch copy, compared with the fab zip. Orchestrator confirmed `(drillshape 1)` in the board file and 0 D03 in the old zip's Edge_Cuts.
- Location: `EEG_Kicad_Project.kicad_pcb` → `(pcbplotparams … (drillshape 1) … (usegerberextensions no) (subtractmaskfromsilk no))`.
- Evidence: stored settings = small drill marks and `.gbr` extensions. Plotting with them puts 56 D03 flashes into Edge_Cuts (0.35 mm circles, plus 1.7 × 0.6 mm ovals at the J1 slots) and drill dots on copper, mask and paste. JLC mills Edge_Cuts as the outline. The current zip was made with drill marks off, Protel extensions and silk minus mask.
- Fixability: manual
- Suggested fix: when regenerating, either run `kicad-cli pcb export gerbers` without `--board-plot-params` (`-l F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts`, plus `--subtract-soldermask`), or set Drill marks = None in the GUI Plot dialog and save. Check `grep -c D03` on Edge_Cuts is 0 before zipping.
- Risk if changed: none to the design.

## PO-003 [LOW] DFM — four vias sit 0.145-0.174 mm from other-net SMD pads; one puts the electrode net next to the BIAS summing node
- Source: `.kicad-review/ripup/checks/viapad.py` (0.2 mm threshold).
- Location: +3V3 via (126.9, 113.45) 0.145 mm to U9.15 (GND); Net-(D3-K) via (147.4, 153.1) 0.145 mm to C26.2 (GND); /ANALOG_IN/E_BIAS via (161.0, 138.42) 0.174 mm to C63.1 (BIASINV); SPI1_MISO via (143.85, 121.25) 0.15 mm to U1.22 (documented escape).
- Evidence: mask expansion 0 and tented vias leave a mask web of about 0.1 mm or less after ±0.05 mm registration. lessons.md §3: target 0.2 mm, absolute minimum 0.15 mm; two vias are 5 µm under. DRC passes (min 0.1 mm). BIASINV is a high-impedance node (1 MΩ feedback).
- Fixability: mcp-approval
- Suggested fix: optional. Slide the E_BIAS via about 0.1 mm away from C63.1 along its stub (and the two 0.145 mm vias if easy), refill, re-run DRC. Otherwise clean flux around C63 well.
- Risk if changed: low; needs zone refill (user) and fresh Gerbers.

## PO-004 [LOW] Fab — FID2 sits 2.0 mm (centre) from the right board edge
- Source: analyze_pcb.py PM-002 plus manual check.
- Location: FID2 (178.0, 148.5); edge x = 180; mask ring ends 1.0 mm from the edge.
- Evidence: common SMT guidance keeps fiducials ≥ 3 mm from the conveyor edge. FID1 is 3.0 mm and FID3 5.4 mm from their edges.
- Fixability: info-only
- Suggested fix: no change for this order (JLC adds rails/marks). Move FID2 ~1.5 mm west if the board is edited anyway.

## PO-005 [LOW] Docs — Gerber job and title block carry no revision ("rev?")
- Source: `EEG_Kicad_Project-job.gbrjob`, X2 headers.
- Fixability: manual
- Suggested fix: set Revision (e.g. `A`) in Board Setup → Title Block before regenerating the Gerbers.

## PO-006 [INFO] Analog — BIAS loop gain at 50 Hz is about 10 dB below the datasheet example
- Source: manual calculation (SBAS499C bias drive, Fig. 38, p.33).
- Evidence: 1 MΩ ‖ 10 nF gives |Zf| = 303 kΩ at 50 Hz, loop gain ≈ 11 (21 dB) with 8 inputs sensed (220 kΩ/8); the datasheet example 1 MΩ ‖ 1.5 nF gives ≈ 33 (30 dB). 10 nF is the more stable, documented choice (§2.4).
- Suggested fix: if mains common-mode is visible at bring-up, try 4.7 nF then 1.5 nF C0G for C63; check BIASOUT for oscillation with electrodes on.

## PO-007 [INFO] Assembly — top-side hand-solder parts will get stencil paste and reflow
- Evidence: F.Paste has openings on U3, U2, U6, Y1, J1; Economic PCBA prints the whole top stencil.
- Suggested fix: expect tinned pads; flatten U3 pads with braid; hot air for Y1; clean flux around U3, C55-C63, J4 with IPA. Optionally ask JLC to leave those pads unpasted.

## PO-008 [INFO] Power — −2V5 starts about 90 ms after power-on, later than +2V5
- Evidence: TPS72325 Eq. 3 p.25: 2.2 × 400 kΩ × 100 nF ≈ 88 ms; +2V5 τ ≈ 27 kΩ × 1 µF = 27 ms. Firmware already waits for VCAP1 > 1.1 V.
- Suggested fix: at bring-up scope +2V5, −2V5 and GND together; AVSS ≤ +0.2 V vs DGND (abs max p.7), AVDD−AVSS ≤ 5.5 V.

## PO-009 [INFO] Tooling — analyzer errors that are false positives on this design
- KO-001 ×6 (items inside rule areas that allow them); PM-002 J4 0.23 mm is the courtyard (pads 1.16 mm); SU-001 ×3 (stack is S/GND/PWR/S); fab gate 139 vs 156 components (board-only FIDs, H, TPs); ES-001 U12 "far" from J4 (it sits at J4 pins 17/19).

## PO-010 [MEDIUM] Firmware — DRDY (PA3) is set to rising-edge interrupt and EXTI3 is not enabled (Orchestrator check)
- Source: `firmware/firmware.ioc` lines 112-116; `firmware/Core/Src/main.c` line 401; no EXTI3 handler in `stm32f4xx_it.c`.
- Evidence: `PA3.GPIO_ModeDefaultEXTI=GPIO_MODE_IT_RISING`. DRDY is active low (falling edge when data is ready); `docs/firmware/ads1299-power-up.md` specifies EXTI3 falling edge, NVIC priority 5.
- Fixability: manual (CubeMX: PA3 → External Interrupt Mode with Falling edge; NVIC → enable EXTI line3, priority 5; regenerate).
- Not a board issue; does not block the order.
