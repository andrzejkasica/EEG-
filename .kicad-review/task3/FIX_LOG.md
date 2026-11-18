# FIX_LOG: Round 6 (Task 3), iteration 1

- **Result:** 9 applied, 0 blocked, no rollbacks.
- **Method:** one batch per fix, split from the per-sheet JSONs. The per-fix JSONs, netlists and ERC files are in `analysis/apply/{fix,net}/`.
- **Every fix:** lock pre-check passed (no `~*.kicad_sch.lck`); snapshot to `snapshots/<FIX>/`; EP dry run, then the real run; sanity netlist and ERC export.
- **Baseline:** 147 comps, 128 nets, ERC 0/1.

| Fix | Action | Output | Self-sanity |
|---|---|---|---|
| P-T3-1 | EP power: C11, C15, C16, C23 to 0805 + fields | 16 changed (4 upd, 12 add) | no net change; ERC 0/1 |
| P-T3-2 | EP analog_in: C41 to 22u + fields | 4 changed (1 upd, 3 add) | footprint still 0805; VREFP unchanged |
| P-T3-3 | EP analog_in: C43 to 1206 + fields | 4 changed (1 upd, 3 add) | VCAP1 = {C43.1, TP7.1, U3.28} |
| P-T3-4 | EP usb: R21–R24 fields | 16 added | value still 24; no net change |
| P-T3-5 | `p_t3_5_swap.py` (all asserts passed, no fallback), then EP U7 fields | `OK: 160369 -> 160373 bytes; pins ['1','2','4','6']`; 7 changed (4 upd, 3 add) | U7.1 +5V_PRI, U7.2 GND_PRI, U7.4 GND, U7.6 +5V; no U7.3; UUID 810cd2cb… kept; no lib_symbol warnings |
| P-T3-6 | EP analog_in: U10–U12 fields; MCP `remove_schematic_component_property` LCSC ×3 | 9 changed (6 upd, 3 add); "Successfully removed property 'LCSC'" ×3 | raw diff: only the 3 LCSC blocks removed |
| P-T3-7 | MCP add C73 (71.12,170.18), #PWR0137 +5V, #PWR0138 GND; pin assert; field moves; EP fields | 4 field moves; 3 added | 148 comps; C73 on +5V/GND |
| P-T3-8 | MCP add R43 (78.74,170.18) 120 2512, #PWR0139, #PWR0140; pin assert; Ref/Value moves + left-justify; EP fields; `set_dnp.py` | "OK: R43 dnp yes"; 5 added | 149 comps; R43 on +5V/GND; `--exclude-dnp` BOM omits R43 |
| P-T3-9 | EP power: C53 Voltage 25V | 1 updated | that field only |

## End state (self-sanity, not a verdict)
- **Counts:** 149 comps, 128 nets. ERC 0 errors, 1 warning.
- **Net diff against the baseline:**
  - +5V: −U7.4, +U7.6, +C73.1, +R43.1
  - +5V_PRI: U7.2 → U7.1
  - GND: −U7.3, +U7.4, +C73.2, +R43.2
  - GND_PRI: U7.1 → U7.2
- **Files modified:** power, analog_in, usb. stm32 unchanged.

## Notes
- **Cosmetic, a plan gap:** the #PWR0139 and #PWR0140 Value text sits on top of the R43 body, at the tool defaults (78.74, 169.926) and (78.74, 170.18). The plan gave no positions for them, so they were not moved. Suggested: y 161.29 and 179.07, as for C73.
- MCP-added blocks use mixed indentation, which kicad-cli parses fine.
- The EP-added fields are hidden.
- C73's Datasheet field is "" instead of "~".

## P-T3-10 (iteration 2): APPLIED
- Lock pre-check passed. Snapshot taken: `snapshots/P-T3-10/`.
- `mcp__kicad__batch_set_schematic_property_positions` on power: #PWR0139 Value → (78.74, 161.29, 0) and #PWR0140 Value → (78.74, 179.07, 0). Result: "Applied 2 field move(s), 0 failed".
- Diff against the snapshot: power.kicad_sch lines 10136 and 10203 only, `(at 78.74 169.926 0)` → `(at 78.74 161.29 0)` and `(at 78.74 170.18 0)` → `(at 78.74 179.07 0)`. The other 3 sheets are identical.
- The Fixer read the `~EEG Kicad Project.kicad_pcb.lck` as "PCB open". It is the known stale lock (June, a different file name), so no PCB is open.
