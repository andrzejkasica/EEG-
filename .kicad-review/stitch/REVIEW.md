# Stitching cycle — report (2026-12-07)

| | Base | Scratch work |
|---|---|---|
| GND / GND_PRI vias | 60 / 11 | 93 / 26 (+48: 26 perimeter, 22 fill-in) |
| F_GND max dist to via, % > 6 mm | 16.5 mm, 26 % | 7.3 mm, 0.3 % |
| B_GND | 16.5 mm, 25 % | 7.3 mm, 0.4 % |
| F/B_GND_PRI | 21 mm, 48/44 % | 6.2 mm, 0.2 % |
| DRC errors (stale fills) | 0 | 64, all stale-fill artefacts (30 clearance + 30 hole_clearance vs In2 power fills, 4 starved_thermal) |
| Unconnected / parity | 0 / 0 | 0 / 0 |

- S-1 PASS. S-2 no rule areas needed (leftover is wide pour under U3, no via fits). S-3 applied (outer pours → thermal reliefs).
- Open decisions: 9 new vias over top silk text (J4 legend, safety text, J3/J5/C41/R34 refs); thermal policy (C4.2, U3.33 estimated 1 spoke after refill; R17.2, C39.2 at 2).
- Real board not written. Applying needs: user decision on the above, approval, then `scripts/stitch_place.py` on the real board, user refill (B) + save, GUI DRC.
- Evidence: FIX_LOG.md, VERIFY.md, analysis/.

## Iteration 2 (2026-12-07)
- P-4: 12 vias moved off silk; 2 remain on labels (R34 0.28 mm, J3 0.22 mm, tented). P-3b: bottom pours thermal, top solid. Verifier PASS on all checks; work2 sha b605e653be2272fd…; 0 real DRC items (60 stale-fill clearance/hole_clearance, 2 stale starved_thermal).
- P-5 (write real board) blocked by the permission check; user runs the hash-checked copy, then refill + save + GUI DRC. After refill check thermals on R17.2, C39.2, R11.2, R40.2, U10.3, U11.3.
