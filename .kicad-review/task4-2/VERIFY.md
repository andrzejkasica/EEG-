# VERIFY (Task 4.2, iteration 1), fresh-context Verifier, 2026-11-24
(Condensed by the Orchestrator from the Verifier's report.)

**Verdict:** P-42-1..5 PASS, no regression. N-1 (HIGH, routability) and N-2 (MEDIUM, USB order) to be decided before the commit.

| ID | Result | Evidence |
|---|---|---|
| P-42-1 | PASS | 153 footprints; only `at` changed (+ H ref hide); 497 copper pads match the F.Cu gerber; parity 0 |
| P-42-2 | PASS | Slot closed, 1.0 x 9.0; 1.29 mm to U7.2/4 |
| P-42-3 | PASS | Rule areas block as designed on scratch tests; real zone refill NOT tested |
| P-42-4 | PASS | J4 labels match pins; warning text overlaps R20/C6 refs |
| P-42-5 | PASS | Matches FINDINGS; F-42-1 itself incomplete (N-2) |

| DRC | pre | post |
|---|---|---|
| errors | 170 | 0 |
| silk_overlap / silk_over_copper | 100 / 86 | 194 / 109 |
| silk_edge_clearance | 12 | 1 |
| lib_footprint_mismatch | 1 | 1 |
| unconnected / parity | 363 / 0 | 363 / 0 |

Side check, pad-side check and canary pass. J1 flush with x=100, opening left. Copper >= 7.17 mm from hole centres. U7 body side correct (datasheet p.4).

## New findings
- N-1 HIGH: C64-C71 GND pads walled in; no room for GND vias. Fix: C64-C72 rot 0, R25-R33/R35 x 170.8-170.9, vias at (169.33, row).
- N-2 MEDIUM: second USB order crossing, J1 -> U8. (a) allow a D- B.Cu hop, or (b) swap U8 channels in the schematic (removes both crossings; schematic frozen).
- N-3 MEDIUM-LOW: pull-resistor columns wall U1-U3; R15-R18, R38-R40 to x 146.0.
- N-4 LOW: C41 rot 0. N-5 LOW: C10 x 134.9. N-6 LOW: C52 supply/GND pads crossed vs pins. N-7 LOW: U10-U12 x 173.7.
- N-8 LOW: no copper keep-out at H1-H4; a metal chassis could bridge the barrier.
- N-9 LOW: U2 CFLY+ 3.57 mm to C13; NRST needs a B.Cu hop. Accept.
- Also: no fiducials (FD-001); +-2.5 V output parts at x 148-159, outside the plan's power region.

Not verified: real zone refill, full routability, U7 physical sample (M-T3-1).

# VERIFY iteration 2 (fresh Verifier, 2026-11-25), condensed by Orchestrator
P-42-6 (U8 swap), P-42-7 (placement), P-42-8 (H keep-outs), P-42-9 (accepted): all PASS, no regression.
- Netlist diff: only U8 pins 1/3/4/6 change; ERC 0 errors, 1 warning (unchanged).
- 32 footprints moved, all intended; U8 pad nets match schematic. DRC: 0 errors, parity 0, unconnected 363, silk_overlap 195, silk_over_copper 107, silk_edge 1.
- Barrier: pads on correct sides; min cross-barrier pad gap 6.21 mm; copper >= 7.23 mm from holes.
- Routability: C64-C72 GND via room OK (1.03 mm gap). USB pair has no crossing except the J1 tie hop.
New findings:
- N-10 MEDIUM-LOW (4.4): J1 tie hop in 1.9 mm gap; needs ~0.15 mm neck-down, 0.5 mm vias.
- N-11 MEDIUM (4.4): U3 CH/SRB1_F fan-out likely needs local netclass 0.15 trace / 0.1-0.15 clearance / 0.5 via (JLC min 0.09), or SRB1_F on B.Cu. Electrode path J4->U10-12->R needs ~1 B.Cu hop per ESD row.
- N-12 LOW: U9.14 3.28 mm from cap; already in accepted exceptions.
- Doc: ORDERING 2.4a cross-reference should say Task 4.4 Step 1.
Not verified: real zone refill, full routing, U7 sample.
