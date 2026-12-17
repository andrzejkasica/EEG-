# Pre-order review report (2026-12-02)

| | Result |
|---|---|
| ERC | 1 warning (GND/GNDA merge, intentional) |
| DRC (saved board, zones refilled 20:17) | 0 errors, 0 unconnected, 0 parity; 6 known exclusions |
| Findings | CRITICAL 0, HIGH 0, MEDIUM 3, LOW 3, INFO 4 (see FINDINGS.md) |
| Fixes applied | none (no approvals yet) |

**Verdict: good to order** once these are done:
1. Regenerate Gerbers (stale since the D+/D- widening) with drill marks OFF (PO-002); set a revision first (PO-005).
2. Regenerate BOM/CPL with `hardware/fab/jlc_bom_cpl.py`.
3. In JLC's placement preview, match pin 1 / cathode of U1, U4, U5, U8, U9, D1-D4 to the PO-001 table. U8 and U4/U5 matter most.
4. Choose ENIG.

Open, optional: PO-003 (move the E_BIAS via 0.1 mm off C63.1), PO-004 (FID2 edge distance).
Firmware, before bring-up: PO-010 (DRDY falling edge + EXTI3 enable).

## Manual actions
- M-PO-001: JLC preview rotation check (table in FINDINGS.md PO-001).
- M-PO-002: Plot dialog → Drill marks = None → save; or kicad-cli without `--board-plot-params`; check Edge_Cuts has 0 D03.
- M-PO-005: Board Setup → Title Block → Revision = A.
- M-PO-010: CubeMX PA3 falling-edge EXTI, NVIC EXTI line3 priority 5, regenerate.

## Update 2026-12-02 21:08 (user edits, verified by Orchestrator)
- User moved the E_BIAS via to (161.2, 138.5): now ≥ 0.2 mm from every pad (viapad.py: 7 vias below 0.2 mm, E_BIAS no longer listed). **PO-003 (E_BIAS part) resolved.** The two 0.145 mm vias (U9.15, C26) are unchanged.
- Other user tidy-ups: BIASOUT routed through R34.2/C63.2 centres, BIASINV straightened onto the pin-61 centreline; C16/C22 moved up with a straight −5V run into U6.2 and their GND vias moved; GPIO2/3 vias moved 0.15 mm south; C8 entries chamfered; +3V3 run near R13 shortened.
- U6.1 (GND) lost its direct trace to C22.2; it now connects through the solid F_GND pour (pour present on all sides of the pad; DRC 0 unconnected). A 0.46 mm leftover stub sits inside the U6.1 pad, and a 0.375 mm one inside C38.1: harmless.
- Saved board: DRC 0 errors, 0 unconnected, 0 parity, same 6 exclusions. Via-hole distances to SPI/USB lines unchanged. Fab files still stale; Revision still unset; drillshape still 1.

## Update 2026-12-02 21:35 (user SPI-area re-spacing, verified by Orchestrator)
- DRC 0 errors / 0 unconnected / 0 parity; same 6 exclusions.
- Via holes vs fast lines improved: MISO U1-side hop now 0.6–0.7 mm from SCK/MOSI centrelines (was 0.5); MOSI hop now 0.75 mm from ADS_CS (was 0.5); DRDY no longer passes the SCK via. MISO hop is now 0.2 mm from U1.22 (was 0.15).
- **New: ADS_RESET via (148.3, 122.5) is 0.095 mm from R17.1** (same net, bottom side). Suggested: via to (148.3, 121.85) (0.227 mm to R17.1, 0.45 mm to ADS_START), B.Cu 45° track to (148.95, 122.5).
- Suggested (optional): GND stitching via 0.6/0.3 at (146.05, 121.45) for the U1-side MOSI/MISO layer changes (nearest GND via now 4.7–5.4 mm away; U3-side hops already have GND vias at 0.74 and 1.21 mm). Clearance ≥ 0.3 mm to all other copper.
- Cosmetic: SPI1_SCK segments (143.6,121.9)-(145.5,121.9) and (145.525,121.925)-(145.9,122.3) do not share an endpoint (0.035 mm apart, connected by overlap); MISO has a 0.07 mm jog at its U1 hop.
