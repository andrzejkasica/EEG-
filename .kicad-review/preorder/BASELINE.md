# Pre-order baseline (2026-12-02, Reviewer, iteration 1)

Inputs: scratch copy of `hardware/EEG_Kicad_Project/` (board saved 2026-12-02 20:17, zones filled), `hardware/fab/EEG_gerbers.zip` (2026-11-29 19:40) unzipped to scratch.
Raw outputs: `.kicad-review/preorder/analysis/`.

## kicad-cli (KiCad 9.0.9)
| Check | Result |
|---|---|
| `sch erc --severity-all` | 1 violation: `multiple_net_names` GND/GNDA (warning, intentional merge) |
| `pcb drc --schematic-parity --severity-all` | 6 violations, **all excluded** (5 `lib_footprint_mismatch` J1/U10/U11/U12/TP6, 1 `silk_edge_clearance` U7); 0 errors; **0 unconnected; 0 parity** |
| `sch export netlist` | `analysis/netlist.net`, `analysis/netlist.xml` (127 nets, 139 placeable symbols) |

## kicad-happy analyzers
| Script | Findings (by severity) | Notes |
|---|---|---|
| analyze_schematic.py (`schematic.json`) | 74: 0 error, 3 warning, 71 info | DS-002 (no datasheet dir found by script; datasheets exist in docs/datasheets), RS-001 5V_L1 "no source" (it is L1 from +5V), SJ-DET JP1 BOOT0 jumper |
| analyze_pcb.py (`pcb.json`) | 76: 7 error, 6 warning, 63 info | 7 errors = 6 KO-001 (H1-H4 inside their own keepouts, U9 inside ISO_BARRIER, via inside U7_ESCAPE: all rule areas allow these items) + PM-002 J4 courtyard 0.23 mm from edge (pads 1.16 mm, OK). Warnings: annular ring 0.1 mm (via 0.5/0.3), FD-001 no B.Cu fiducials (bottom not machine-assembled), FID2 0.75 mm edge, E_BIAS 0.15 mm track, test-point coverage |
| analyze_gerbers.py (`gerbers.json`) | 1 warning | GR-004 B.Paste 56/241 flashes (normal). All layers present, alignment OK, outline closed |
| cross_analysis.py (`cross.json`) | 0 | |
| emc analyze_emc.py (`emc.json`, market medical) | 21: 3 error, 12 warning, 6 info; score 38.5 | 3 SU-001 "adjacent signal layers" are false (stack is S/GND/PWR/S); others: clocks/USB on outer layers, 2 ground domains (isolation, by design), ES-001 U12 "far" from J4 (it sits at J4 pins 17/19) |
| fab_release_gate.py (`fab_gate.json`, `fab_gate.txt`) | FAIL: 9 pass, 1 warn, 1 fail, 1 skip | FAIL = component count 139 sch vs 156 PCB (FID1-3, H1-H4, TP1-TP9 board-only items etc.); DRC parity is 0, so false. WARN = advanced DFM tier (annular ring 0.1 mm; fine for JLC 4-layer: min via 0.25/0.15 mm) |
| jlcpcb skill | no scripts (rules table only) | 4-layer minima: track/space 0.09 mm, via 0.25/0.15 mm. Board: track 0.15, space ≥0.1, via 0.5/0.3, PTH 0.6/1.0, NPTH 0.65/3.2, slot 1.0 mm |

## Manual / scripted checks
| Check | Result |
|---|---|
| Board | 80 × 60 mm, 4 layers (F/In1 GND/In2 PWR/B), 1.6 mm, 156 footprints (133 top, 23 bottom), 602 segments, 140 vias, 20 zones; outline closed incl. 1 × 9 mm isolation slot |
| Gerber zip vs current board (regenerated on scratch with default kicad-cli flags) | Edge_Cuts, In1, In2, F/B Mask, F/B Paste, PTH/NPTH drill: **identical**. F.Cu: differences only around J1/U8 (x 106-115, D+/D- widening) plus polygon start-vertex reordering. B.Cu: 1 vertex reorder. Silkscreen differs only because the zip was plotted with "subtract mask from silk" |
| Gerbers with `--board-plot-params` | saved plot params have `drillshape 1` (small drill marks) and `.gbr` extensions: Edge_Cuts gets 56 drill-mark flashes (see PO-002) |
| CPL vs board | 98 rows; all positions/rotations equal the current board; no bottom-side parts; no THT parts; BOM/CPL designator sets identical |
| Bottom-side parts | 23 (C31-C37, C39, C74, R9-R11, R14-R17, R38-R40, U10-U12, TP6); all pads on B.Cu/B.Mask/B.Paste; U10-U12 pin cycle clockwise from top (correctly flipped) |
| Isolation | ISO_BARRIER rule area x 118-124 on all 4 layers (no tracks/vias/pour); PRI zones end x 117.9, secondary zones start x 124.1 on every layer; 6 mm custom clearance/creepage rules pass DRC; slot between U7 pins 2/4 |
| Via-to-SMD-pad gap (`checks/viapad.py`, 0.2 mm) | 8 vias below 0.2 mm, 4 to other-net pads (min 0.145 mm) |
| Netlist pin checks | U1, U2, U3, U4, U5, U6, U8, U9, U10-U12, Y1, SW1, J1 pinouts match datasheets; firmware.ioc pins match schematic |
