# REVIEW: Round 6 (Task 3 design-change batch), 2026-11-18

**Result:** 10 fixes, all PASS (iteration 1: 9; iteration 2: 1 cosmetic). No regressions, and no unplanned netlist differences. F-002 is closed in the schematic.

| | Baseline (df196ff) | Final |
|---|---|---|
| Components | 147 | 149 (+C73, +R43 DNP) |
| Nets | 128 | 128 |
| ERC | 0 errors / 1 warning | 0 errors / 1 warning |
| Isolation | U7 and U9 straddle | U7 and U9 straddle (flood-fill PASS) |
| BOM lines without MPN | 7 | 2 (J3, Y1) |

## Findings
| ID | Sev | Outcome |
|---|---|---|
| T3F-001 | HIGH | User decision T3-4 (33 Ω) **reverted**: ADuM3160 requires 24 Ω ±1%. Kept 24 Ω and added Ralec C159064 (P-T3-4). |
| T3F-002/003/004 | INFO | P-T3-1/2/3 PASS: C11/C15/C16/C23 to 0805 25 V; C41 to 22u; C43 to 1206. |
| T3F-005 | MEDIUM | P-T3-5 PASS: U7 is the IF0505S-2WR3 on the stock TMA-0505S symbol and footprint. Polarity verified against the datasheet; UUID kept. **F-002 closed** (spec'd output ≤ 5.38 V vs 5.5 V limit). |
| T3F-006 | MEDIUM | P-T3-8 PASS: R43 120 Ω 2512 DNP dummy load. Bring-up check in M-T3-2. |
| T3F-007 | MEDIUM | P-T3-7 PASS: C73 10u at the U7 output. |
| T3F-008 | LOW | Info: input range is 4.75–5.25 V; hot-plug note. Decisions doc corrected; bring-up check in M-T3-2. |
| T3F-009 | LOW | Manual M-T3-1: ≥ 1.5 mm keep-out at U7 in Task 4. |
| T3F-010 | INFO | Info: VBUS budget unchanged (4.9 µF). C53 serves as the module Cin. |
| T3F-011 | INFO | P-T3-6 PASS: U10–U12 are genuine TI; LCSC field removed; DigiKey consigned. |
| T3F-012 | INFO | P-T3-9 PASS: C53 Voltage 25V. |
| (VERIFY cosmetic) | — | P-T3-10 PASS: R43 power-symbol labels moved off the body. |

## Remaining risks
- **U7:**
  - The EVISUN part is a clone; the Mornsun original's datasheet was not obtained.
  - The minimum load is 40 mA at light load or in reset (R43 is the fallback).
  - The module is out of spec below 4.75 V of VBUS.
- **Low stock:**
  - The 24 Ω part: LCSC has 97.
  - U7: LCSC has 150.
- **Analyzer:** IB-DET no longer names U7 (false positive; the flood-fill passes).

## Manual actions required (see MANUAL_ACTIONS.md)
1. **M-T3-4, now:** F8 on the PCB.
2. **M-T3-3:** DigiKey order: TPD4E1B06DCKR ×3+, TPS60403DBVR, TPS72325DBVRM3; Mornsun U7 optional.
3. **M-T3-2, bring-up:**
   - Measure +5V with U1 in reset; fit R43 if > 5.3 V.
   - Scope a cable plug-in.
4. **M-T3-1 and M-T3-5, Task 4 layout:**
   - U7 keep-out ≥ 1.5 mm.
   - C53 and C73 at U7's pins.
   - R21–R24 close to U9.

**Still open in Task 3:** J3 header pick, Y1 crystal pick.
