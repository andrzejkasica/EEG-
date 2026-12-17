# Pre-fab baseline (2026-12-17, Reviewer)

Input: `hardware/EEG_Kicad_Project/` copied whole to `/tmp/claude-1000/s/199616982835/scratchpad/prefab/proj/`. kicad-cli 9.0.9 ran only on that copy. Nothing under `hardware/` was written. The real board's sha256 is the same at the start and at the end.
Raw outputs: `analysis/` (drc.json, erc.json, useredit.txt, pcb.json, gerbers.json, generated BOM/CPL, PNG renders, scripts/).

## Integrity
| Check | Result |
|---|---|
| Board sha256 | `029d68dfe2e38ddf2fc621f3bb87317bfc0051b937412b515846b04ca10e2641` = STATE.md |
| Sheets sha256 | root 6e40a0ff…, power 7145f010…, analog_in 8028c338…, stm32 4985dee7…, usb 1119b74e… = copy_work3 "new" (iteration-3 verified) |
| Brackets | balance 0, min 0 |
| Item counts | footprint 156, zone 20, via 189, segment 625 (work3 627: the user merged collinear segments), arc 0, filled_polygon 100, zone_connect 15 (same as work3) |
| Fills | all 13 copper zones have fills. island_removal_mode is "always" on every zone, so there is no floating copper |

## kicad-cli
| Check | Result |
|---|---|
| `pcb drc --schematic-parity --severity-all` | 6 violations. 5 excluded: lib_footprint_mismatch J1, U10, U11, U12 and silk_edge_clearance U7. 1 not excluded: lib_footprint_mismatch **TP6** (the same known item; its exclusion was dropped, see F-005). **0 errors, 0 clearance, 0 starved_thermal, 0 unconnected, 0 parity** |
| vs work3 stale-fill DRC | the 3 MISO-via clearance items (B_GND, In1_GND, In2_SPI_GND) are **gone** |
| `sch erc --severity-all` | 1 warning: multiple_net_names GND/GNDA (intentional). Same as preorder BASELINE |

## User-edit areas (`analysis/useredit.txt`, `scripts/useredit.py`)
| Item | Result |
|---|---|
| -2V5 via (153.55,123.8) d0.5/0.3: nearest other-net copper | F.Cu: F_GND fill 0.25, C44.1 and U3.31 0.80. In1: In1_GND fill 0.25. In2: In2_SPI_GND fill 1.35. B.Cu: B_GND fill 0.25 |
| -2V5 via: pad edge gap | 0.30 to U3.32 (same net), 0.80 to the nearest other-net pad: passes the 0.2 rule |
| -2V5 via: hole to hole | 1.78 mm (GND via 151.625,123) |
| -2V5 via in the plane | centre is inside the In2_PWR_N2V5 (-2V5) fill, 1.345 mm from the fill edge |
| Old via spot (153.95,125.8) | no copper item within 0.6 mm. No dangling track |
| SRB1_F | 37 segments, 19 pads, 0 vias. **One connected piece**, confirmed by DRC (0 unconnected). U3.1 and C72.1 connect because the merged track passes through the pad centre (KiCad anchor rule) |
| SRB1_F new stub | (161.75,124.3375) is the U3.17 pad centre → (161.75,125.25) → 45° → (162.45,125.95). That point is the top end of the 7.8 mm spine down to U3.1 and the start of the north run (162.8,125.6) → (163.9,125.6) → 45° 8.08 mm → C55.2. Not an antenna |
| SRB1_F clearance, every segment | min 0.25 (U3 neighbour pads, F_GND fill). Tracks 0.30. AFE class needs 0.1 |
| Board-wide dangling track ends | 1, already known: U7.4 GND track end cap overlaps the pad by 0.14 mm. Same as work3 |
| viapad.py at 0.2 | 7 vias, same as work3 and preorder. None near the user edits |

## Thermal follow-ups (VERIFY 3b "must check")
| Item | Result |
|---|---|
| starved_thermal | 0 |
| U7.2 / U7.4 | nearest F.Cu fill 1.12 / 0.94 mm, so no spokes. Track-connected |
| J4 GND pads (render) | 4 diagonal spokes each |
| Unconnected | 0 |

## Fab outputs (scratch only: `/tmp/claude-1000/s/199616982835/scratchpad/prefab/gerb/`)
| Check | Result |
|---|---|
| Plot | `pcb export gerbers -l F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts --subtract-soldermask` (no `--board-plot-params`) |
| Edge_Cuts D03 | **0** |
| Layers | 4 Cu + 2 mask + 2 paste + 2 silk + Edge_Cuts + job. Job: 4 layers, 80.05 × 60.05 mm, Revision "A" |
| Drill | PTH 233 hits (T 0.3/0.6/1.0) + 4 plated slots J1 S1 (G85). NPTH 6 (0.65 × 2, 3.2 × 4). Maps written |
| Saved pcbplotparams | still `drillshape 1` (small marks), `subtractmaskfromsilk no`, `usegerberextensions no`. See F-002 |
| analyze_gerbers.py | 1 warning (GR-004 B.Paste 56/290, normal). Alignment OK |
| analyze_pcb.py | same findings as preorder. New only: CC-002 ADS_DRDY/ADS_RESET 0.15 mm (SPI class width) and TS-DET stitching info (GND 93, GND_PRI 26 vias) |

## BOM/CPL
| Check | Result |
|---|---|
| `jlc_bom_cpl.py` on a scratch netlist + pos | JLC 98 parts in 33 lines, hand-solder 32, skipped 19 |
| vs `.kicad-review/stitch/fab_staging/` | BOM, CPL and HAND_SOLDER **byte-identical** |
| vs `hardware/fab/` (2026-11-29) | **stale**: CPL C4, C16, C22, R12 positions; HAND_SOLDER U2/U6 values. The Gerber zip predates the stitching and rev A |

## Silk
| Check | Result |
|---|---|
| DRC silk_over_copper / silk_overlap (warning level) | 0 / 0 |
| R34 label | Reference at (3.54,0), unchanged from work3. Render `analysis/silk_R34_F.png`: clear of the via (0.201 mm per VERIFY), reads as the top of the R34/C63/C72 column |
| New -2V5 via vs silk | ~1 mm from the U3 corner mark; not under any text |
