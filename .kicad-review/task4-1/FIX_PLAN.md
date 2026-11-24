# FIX_PLAN (Task 4.1)
Method: text edits of the project files with KiCad closed, snapshot first, each checked with `kicad-cli`. Snapshot dir: `snapshots/pre/`.

| ID | Action | File |
|---|---|---|
| P-41-1 | 4 copper layers + JLC04161H-7628 physical stackup (0.035 / 0.2104 Dk 4.4 / 0.0152 / 1.065 Dk 4.6 / 0.0152 / 0.2104 / 0.035; mask Dk 3.8) | .kicad_pcb |
| P-41-2 | Outline rectangle (100,100)-(180,160) on Edge.Cuts | .kicad_pcb |
| P-41-3 | H1-H4 MountingHole_3.2mm_M3, `board_only`, locked (F-41-4) | .kicad_pcb |
| P-41-4 | Default clearance 0.15; netclasses PRI (11 nets), Power (0.40/0.20), USB (0.28, gap 0.20; J1..U9 and U9..U1 pairs) | .kicad_pro |
| P-41-5 | Corrected `.kicad_dru` = `analysis/proposed.kicad_dru` (F-41-1, -2, -3) | .kicad_dru (new) |
| P-41-6 | Plan text: correct the rules block and Step 8 expectation; add U7_ESCAPE and the band copper check to 4.2/4.3 (F-41-5, -6) | plan .md |

Rule tests (scratch, U7/U9/J1 only): good layout 0 errors; GND track under U9, no-net vias in the band, GND track near U7 pad 2, 5.25 mm track pair: all flagged; slot removed: creepage error 3.58 mm.
Rollback: restore `snapshots/pre/`. Destructive actions: none. Schematic touched: no.
