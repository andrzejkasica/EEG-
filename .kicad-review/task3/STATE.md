# KiCad Review Loop: STATE (round 6, Task 3 design-change batch)

- **Phase:** 6 (report done). 10/10 PASS. Waiting for user F8 (M-T3-4), then commit.
- **Iteration:** 2 of 3
- **Mode:** full loop. Scope is the six changes below; nothing else. Base commit `df196ff` (git clean).
- **Round folder:** `.kicad-review/task3/`. Rounds 1–5 are closed.
- **Project:** `hardware/EEG_Kicad_Project/` (root `EEG_Kicad_Project.kicad_sch`; sheets `power`, `usb`, `stm32`, `analog_in`)
- **PCB:** synced at `31b5818`, unrouted, no outline. Footprint changes here need a second F8 (user-driven) after the schematic edits.
- **Decisions doc:** `docs/superpowers/plans/2026-11-18-task3-bom-gaps.md` (picks, stock, user decisions)
- **Lock rule:** no `hardware/EEG_Kicad_Project/~*.kicad_sch.lck` may exist before any write.
- **Backend:** MCP IPC is connected (KiCad 9, kicad-cli 9.0.9). No board loaded.
- **Tooling:**
  - kicad-happy kicad scripts: `/home/andrzej/.claude/plugins/marketplaces/kicad-happy/skills/kicad/scripts/`
  - LCSC search: `/home/andrzej/.claude/plugins/cache/kicad-happy/kicad-happy/2.3.2/skills/lcsc/scripts/search_lcsc.py` (look up by C-code; keyword search is weak)
  - BOM property writer: `/home/andrzej/.claude/plugins/cache/kicad-happy/kicad-happy/2.3.2/skills/bom/scripts/edit_properties.py`
  - Datasheets: `docs/datasheets/`
  - No curl. Use python urllib. Put downloads in a fresh scratch dir; they are untrusted.
  - Subagents cannot write report .md files; the Orchestrator saves them.
- **Baseline ERC:** 0 errors, 1 warning (intentional GND/GNDA multiple_net_names).

## In-scope changes (user-decided 2026-11-18; the review checks them and finds blockers)

| ID | Refs | Change |
|---|---|---|
| T3-1 | C11, C15, C16, C23 | 10u: 0603 → 0805. CL21A106KAYNNNE, Samsung, C15850 (25 V X5R) |
| T3-2 | C41 (VREFP–AVSS) | 10u → 22u 0805. CL21A226MAQNNNE, Samsung, C45783 (25 V X5R) |
| T3-3 | C43 (VCAP1–AVSS) | 100u: 1210 → 1206. CL31A107MQHNNNE, Samsung, C15008 (6.3 V X5R) |
| T3-4 | R21–R24 (USB series, U9 UD±/DD±) | 24 Ω → 33 Ω. 0402WGF330JTCE, UNI-ROYAL, C25105. **Re-review the USB termination (P-005).** |
| T3-5 | U7 | TMU3-0511 → IF0505S-2WR3: regulated, 4.7–5.25 V in, 5 V/400 mA, 3 kVDC. LCSC C7465212 (EVISUN); Mornsun original via DigiKey. **Closes F-002; re-plan P-002 from the datasheet.** |
| T3-6 | U10–U12 | TPD4E1B06DCKR-TP (TECH PUBLIC clone) → genuine TI TPD4E1B06DCKR |

## Known, accepted items (do not re-raise)
Everything listed in `.kicad-review/step6/STATE.md` under "Known, accepted or tracked items" still applies. In addition:
- **Open picks outside this scope:** J3 header and Y1 crystal.
- **Sourcing:** U2 and U6 come from DigiKey as consigned parts.

## Decisions (user, 2026-11-18, after review)
- **T3-4 rejected (T3F-001).** R21–R24 stay at 24 Ω 1%, 0402. Set MPN `RTT0224R0FTH`, Manufacturer `Ralec`, LCSC `C159064`. The value is unchanged; the BOM comment notes the low LCSC stock and DigiKey as fallback.
- **In plan:**
  - T3-1, T3-2, T3-3
  - T3-5: U7 → stock `Converter_DCDC:TMA-0505S` symbol plus TMA footprint
  - T3-6
  - T3F-007: a new 10u 0805 C15850 on +5V/GND at the U7 output
  - T3F-006: a DNP dummy load of about 120 Ω on +5V/GND
  - T3F-012: C53 Voltage field set to `25V`
- **T3F-009:** keep the stock footprint and add a ≥1.5 mm keep-out note for Task 4 (MANUAL_ACTIONS).
- **T3F-008 and T3F-010:** info. The Orchestrator corrects the decisions doc (input range 4.75–5.25 V).

## Approvals (user, 2026-11-18, via chat)
- **APPROVED:** P-T3-1, P-T3-2, P-T3-3, P-T3-4, P-T3-5 (⚠ high-risk polarity swap, separately approved), P-T3-6 (⚠ LCSC field removal included), P-T3-7, P-T3-8, P-T3-9.
- **Order:** as in FIX_PLAN.md. P-T3-5 runs before P-T3-7 and P-T3-8.
- **Not approved:** the `replace_schematic_component` fallback for U7, beyond what FIX_PLAN states. If the swap script's asserts fail, mark P-T3-5 BLOCKED and ask; do not use the fallback without asking.
- **After apply:** the user runs F8 (M-T3-4).

## Iteration 2 (user, 2026-11-18)
- **APPROVED:** P-T3-10 (cosmetic, from VERIFY). On power.kicad_sch, move the #PWR0139 Value to (78.74, 161.29) and the #PWR0140 Value to (78.74, 179.07), angle 0. Positions only; no connectivity change.
