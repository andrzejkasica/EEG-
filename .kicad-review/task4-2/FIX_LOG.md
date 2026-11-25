# FIX_LOG (Task 4.2), 2026-11-24
Orchestrator, file edits, KiCad closed. Snapshot: `snapshots/pre/`.

| ID | Result | How |
|---|---|---|
| P-42-1..4 | applied | `scripts/mk.py` + `place.py` (one run) |
| P-42-5 | applied | plan markdown |

## Iteration 2 (2026-11-24)
Snapshot: `snapshots/it2-pre/` (usb.kicad_sch + the iteration-1 board).
| ID | Result | How |
|---|---|---|
| P-42-6 N-2b | applied | `scripts/swap_u8.py`: 4 label texts in usb.kicad_sch. Netlist diff: only U8 pins 1/3 and 4/6 swap nets. ERC unchanged (0 errors, 1 warning). |
| P-42-7 N-1,3,4,5,6,7 | applied | new `scripts/place.py` (C64-C72 rot 0, R25-R33/R35 x 170.9, U10-U12 x 173.7, R15-R18/R38-R40 x 146.0, C41 rot 0, C10 x 134.9, C52 (127.9,112.19) rot 270 so +3V3/GND face U9.16/15) |
| P-42-8 N-8 | applied | circular H1-H4_KEEPOUT rule areas, r 4 mm, in `scripts/mk.py` |
| PCB net swap | applied | `scripts/swapnets.py`: U8 pad nets 1<->3, 4<->6 (what F8 would do). DRC parity 0 against the new schematic; 4 net_conflicts against the old one. |
| P-42-9 N-9 | accepted | |
Board rebuilt from the iteration-1 snapshot with `mk.py` (deterministic). DRC: 0 errors; silk_overlap 195, silk_over_copper 107, silk_edge 1, lib mismatch 1; unconnected 363; parity 0.
Plan: F-42-1 text replaced (swap; one inherent J1 tie hop); Step 3b (H keep-outs); strap distances. Decision record: ORDERING_AND_DECISIONS 2.4a.
