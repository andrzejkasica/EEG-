# VERIFY: Round 6 (Task 3), iteration 1

- **Verifier:** fresh context, 2026-11-18, kicad-cli 9.0.9.
- **Baseline:** regenerated from `git show HEAD` (df196ff); identical to `analysis/baseline.net`.
- **Outputs:** `analysis/iter-1/`.

## Counts
| | Baseline | Now |
|---|---|---|
| Components | 147 | 149 (+C73, +R43) |
| Nets | 128 | 128 |
| ERC errors / warnings | 0 / 1 | 0 / 1 (same GND/GNDA item; no lib_symbol warnings) |
| Schematic locks | none | none |

## Netlist diff (complete)
- **Nets:** only these 4 changed; the other 124 are identical.
  - +5V: −U7.4, +U7.6, +C73.1, +R43.1
  - +5V_PRI: U7.2 → U7.1
  - GND: −U7.3, +U7.4, +C73.2, +R43.2
  - GND_PRI: U7.1 → U7.2
- **Components:** only the planned changes. No unplanned differences; stm32 is unchanged.

## Per fix
| Fix | Verdict | Evidence |
|---|---|---|
| P-T3-1 | PASS | 4 caps on 0805 with the planned fields; nets unchanged; BOM groups them with C73 |
| P-T3-2 | PASS | C41 22u 0805; VREFP / -2V5 |
| P-T3-3 | PASS | C43 1206; VCAP1 = {C43.1, TP7.1, U3.28} |
| P-T3-4 | PASS | R21–R24 still 24 Ω 0402, plus the 4 fields; USB nets unchanged |
| P-T3-5 | PASS | see detail below |
| P-T3-6 | PASS | U10–U12 have no LCSC field; MPN TPD4E1B06DCKR, Manufacturer TI; nets unchanged |
| P-T3-7 | PASS | C73 on +5V/GND; texts as planned |
| P-T3-8 | PASS (cosmetic issue) | R43 on +5V/GND; `(dnp yes)`; the BOM `--exclude-dnp` omits it |
| P-T3-9 | PASS | C53 Voltage 25V only |

## P-T3-5 detail (polarity)
- **Netlist pins:** U7.1 +5V_PRI, U7.2 GND_PRI, U7.4 GND, U7.6 +5V; no U7.3.
- **Instance:** UUID kept; lib_id `Converter_DCDC:TMA-0505S`.
- **Library cache:** power.kicad_sch holds 0 "TMU3" strings. The cached symbol is identical to the stock TMA-0505S:
  - 1 +Vin and 2 −Vin are power_in;
  - 4 −Vout and 6 +Vout are power_out.
- **Placement:** the placed pins coincide with all 4 wire endpoints.
- **Datasheet:** IF0505S p.4 gives 1 +Vin, 2 −Vin, 4 −Vout, 6 +Vout. ✔
- **Footprint:** TMA pads 1/2/4/6 at 0 / 2.54 / 7.62 / 12.70 mm, drill 1.0. ✔
- **Info:** the libsource description still reads as the stock TMA text. The instance Description overrides it, so this is harmless.

## Isolation flood-fill: PASS
- Primary side: 11 nets. Isolated side: 117 nets. The two sides share no net.
- Only U7 (pins 1, 2 primary / 4, 6 isolated) and U9 (1–8 / 9–16) straddle the barrier.

## Cosmetic
- **Confirmed:** the #PWR0139 Value "+5V" at (78.74,169.926) and the #PWR0140 Value "GND" at (78.74,170.18) are drawn on top of the R43 body. Fix: move them to y 161.29 and 179.07.
- `find_overlapping_elements` and `find_wires_crossing_symbols` both report 0.
- C73 and R43 have Datasheet "" instead of "~".

## Analyzer (vs step6)
- **Findings:** 76 → 75.
- **IB-DET:** now lists only U9 as an isolation part, because it recognised TMU3 by name. This is a **false positive**; the flood-fill confirms U7 still bridges the two sides.
- **C73:** now counted as decoupling for U5. Expected.
- **SS-001 closed:** 42/44 lines have an MPN. J3 and Y1 are still open.

## BOM
- 44 active lines. Without an MPN: J3 and Y1 only.
- Without an LCSC code: J3, Y1, U2, U6 and U10–U12. All are expected (DigiKey / consigned).

## Iteration 2: P-T3-10 PASS
- **Netlist:** identical to `analysis/iter-1/final.net`, ignoring header and timestamps.
- **ERC:** 0 errors / 1 warning (GND/GNDA).
- **Snapshot diff:** only power.kicad_sch lines 10136 and 10203 (#PWR0139 and #PWR0140 Value positions); the other 3 sheets are identical.
- **Render** (`analysis/iter-2/power_U7_C73_R43_region.png`): no text on the R43 or C73 bodies. "+5V" sits above and "GND" below each part, with TP8 clear of both.
- **Locks:** no schematic locks.
