# FIX_PLAN (Task 4.2)
| ID | Action |
|---|---|
| P-42-1 | Place all 149 schematic parts per `scripts/place.py` (picture: `analysis/placement_top.png`). U1 rot 90, U3 rot 180, U7 rot 90, J1 rot 270 |
| P-42-2 | U7 slot 1.0 x 9.0 mm oval at (121,142) on Edge.Cuts |
| P-42-3 | Rule areas ISO_BARRIER (x 118-124: no tracks, vias, pours), U7_ESCAPE, U7_BODY (x 113.57-133.57, y 147.19-149.6: no parts or F.Cu copper) |
| P-42-4 | Silkscreen: J4 labels, barrier text, patient-side warning; Cmts note at U7; hide H1-H4 refs |
| P-42-5 | Accept F-42-1/2/3 and amend the plan: B.Cu hops allowed for the UD crossover and the ESD stubs; listed decoupling distances accepted |

Scratch results: DRC errors 0 (clearance, creepage, courtyard, items_not_allowed all 0), unconnected 363, parity 0. Pad-side check: 0 wrong. U2-U3 36.6 mm, U7-U3 43.8, U2-J4 58.7. Canary: track clash and missing slot both flagged.
Rollback: `snapshots/pre/`. Schematic touched: no. Destructive: none.
