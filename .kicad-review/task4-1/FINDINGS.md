# FINDINGS (Task 4.1): defects in the plan as written, found by test on a scratch copy

## F-41-1 [HIGH] `u7_internal` uses an unscoped U7-to-U7 condition
- Evidence: DRC flags U7 pad 1 vs pad 2 (both primary): actual 1.04 mm against 3.4 mm.
- Fixability: mcp-approval. Fix: `memberOfFootprint('U7')` plus PRI vs non-PRI.

## F-41-2 [HIGH] J1 A8/B8 (no net) count as non-PRI
- Evidence: false 6 mm clearance and creepage errors inside J1.
- Fix: exclude J1 from the clearance rule. In the creepage rule require `B.NetName != ''`: in tests a `memberOfFootprint` exclusion did not suppress creepage errors (it appears to be evaluated per net).
- Residual: no-net copper is checked by clearance only. This is covered by the band keep-out (4.2).

## F-41-3 [HIGH] U7 pads 2 and 4 cannot be routed
- Evidence: a GND track ending at pad 4 is 4.13 mm from pad 2, below 6 mm.
- Fix: `u7_escape_*` rules, 4.8 mm, tracks only, only inside a rule area `U7_ESCAPE` (created in 4.2: x 116.9-125.1, y 141.3-142.7). Tracks end at x <= 117.75 / >= 124.25, outside the band.

## F-41-4 [MEDIUM] H1-H4 give 4 schematic-parity issues
- Fix: set `board_only` (and lock them). Tested: parity 0.

## F-41-5 [MEDIUM] Clearance rules do not check between layers
- Evidence: a GND track on In2 near U9's F.Cu primary pads was not flagged.
- "On every layer" therefore depends on the 4.2 keep-out and the zone outlines. Add an explicit copper check for x 118-124 in 4.2 and 4.3 verification.

## F-41-6 [LOW] Expected DRC result in Step 8 is incomplete
- Until 4.2, unplaced parts give isolation errors (107 clearance, 58 creepage) and 5 edge-clearance errors. None is inside a single footprint.
- J1 `lib_footprint_mismatch` (1 warning) appears on 4 layers: the library has `F&B.Cu` NPTH pads, the board has `*.Cu`. Harmless.
