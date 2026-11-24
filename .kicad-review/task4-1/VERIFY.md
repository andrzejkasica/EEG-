# VERIFY (Task 4.1), fresh-context Verifier, 2026-11-24
(Condensed by the Orchestrator from the Verifier's report; about 55 scratch DRC runs on copies.)

**Verdict:** 6/6 PASS, no design regressions. 2 MEDIUM and 5 LOW/INFO new findings; none blocks the 4.1 commit.

| ID | Result | Evidence |
|---|---|---|
| P-41-1 | PASS | Copper L1-L4 in gerbers; gbrjob thicknesses match; IPC-2581 keeps Dk 4.4/4.6/4.4; layers sum 1.617 mm. GUI save not tested. |
| P-41-2 | PASS | Outline exact; invalid_outline 1 -> 0 |
| P-41-3 | PASS | H1-H4 NPTH 3.2, no net, board_only, locked; 2760 UUIDs unique; parity 0 |
| P-41-4 | PASS | PRI 11 / Power 10 / USB 10 nets, all exist; effective clearances confirmed by DRC; diff-pair gap checked in file only |
| P-41-5 | PASS | dru identical to proposed; exceptions not too broad (vias/zones not exempt, second same-name area still flagged) |
| P-41-6 | PASS after N-2 | Global Constraints, Review Focus 1 and Produces were stale; fixed after the report |

| DRC | Baseline | Now |
|---|---|---|
| invalid_outline (E) | 1 | 0 |
| isolation clearance / creepage (E) | - | 107 / 58 (all between different unplaced footprints) |
| copper_edge_clearance (E) | - | 5 (D1, D2, D4, Y1 x2, unplaced) |
| silk_overlap / silk_over_copper (W) | 100 / 86 | 100 / 86 |
| silk_edge_clearance (W) | - | 12 |
| lib_footprint_mismatch (W) | - | 1 (J1) |
| unconnected / parity | 363 / 0 | 363 / 0 |

Impedance: uncoated odd-mode Kirschning-Jansen 97.7 vs solver 95.4 ohm (2.4%). The mask effect (about 6 ohm) was not verified independently. Plausible within about +/-4 ohm; prepreg +/-10% gives 88.1-94.0.

## New findings
- N-1 [MEDIUM] A broken `.kicad_dru` fails silently: kicad-cli exits 0 and drops all rules. Add a canary to every later verify step.
- N-2 [MEDIUM] Plan text contradicted the approved rules. FIXED (part of P-41-6).
- N-3 [LOW] Cross-layer and wrong-side copper is invisible to DRC. Add a side check: PRI copper x <= 118, the rest x >= 124, except U7/U9 pads and J1 no-net pads.
- N-4 [LOW] H1/H2 reference text is off the board (y=99.85): 2 of the 12 silk_edge warnings. Hide in 4.2; add to Step 8.
- N-5 [LOW] No-net zones are not caught without the keep-out. Forbid them.
- N-6 [INFO] GND pour near U7.4 must be x >= 125.21 at y=142; leave the escape area with one straight segment until 6 mm away.
- N-7 [INFO] `starved_thermal` is an error in the project, but Task 3 Step 6 of the plan calls it a warning.
