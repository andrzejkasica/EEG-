# FIX_PLAN: Round 6 (Task 3), iteration 1

## Setup
- **Scripts** are in `.kicad-review/task3/scripts/`:
  - `p_t3_5_swap.py`, `set_dnp.py`
  - per-sheet edit_properties batches: `upd_power.json`, `upd_analog.json`, `upd_usb.json`
- **Dry run:** the Fixer ran all of them on a scratch copy of the project. The netlist changed only where intended, and ERC stayed at 0/1.
- **Tools:** EP = `python3 /home/andrzej/.claude/plugins/cache/kicad-happy/kicad-happy/2.3.2/skills/bom/scripts/edit_properties.py`. Run `--dry-run` first.
- **New references:**
  - C73 (highest existing C is C72)
  - R43 (highest existing R is R42)
  - #PWR0137–#PWR0140

## Global pre-check, before every fix
1. No `hardware/EEG_Kicad_Project/~*.kicad_sch.lck` exists.
2. Snapshot the 4 sheets: `cp hardware/EEG_Kicad_Project/{power,analog_in,usb,stm32}.kicad_sch .kicad-review/task3/snapshots/<FIX>/`.
3. After the fix:
   - Export the netlist and ERC.
   - Diff node sets and fields against the previous step. An unexpected change means rollback.
   - ERC must stay at 0 errors, 1 warning.

**Rollback:** copy the snapshot back.

**Order:** P-T3-1 → P-T3-9. P-T3-5 goes before P-T3-7 and P-T3-8. Field-only EP edits on one sheet may be merged into one call: one snapshot labelled with all the fix IDs, and each fix ID logged separately.

---

## T3F-002 → P-T3-1  [ ] APPROVE
- **Change:** C11, C15, C16, C23 footprint → `Capacitor_SMD:C_0805_2012Metric`. MPN CL21A106KAYNNNE, Samsung Electro-Mechanics, C15850. Value stays 10u.
- **Tool:** EP on power (in `upd_power.json`). Expect 16 changes: 4 updated, 12 added.
- **Verify:** footprint and fields as above; nets unchanged (5V_REG, U2-OUT, -5V, D3-K / GND).
- **Needs F8:** yes.

## T3F-003 → P-T3-2  [ ] APPROVE
- **Change:** C41 Value 22u. MPN CL21A226MAQNNNE, Samsung, C45783. Footprint is already 0805.
- **Tool:** EP on analog_in.
- **Verify:** the value and fields; still on VREFP / -2V5.
- **Needs F8:** no.

## T3F-004 → P-T3-3  [ ] APPROVE
- **Change:** C43 footprint → `Capacitor_SMD:C_1206_3216Metric`. MPN CL31A107MQHNNNE, Samsung, C15008. Value stays 100u.
- **Tool:** EP on analog_in.
- **Verify:** VCAP1 = {C43.1, TP7.1, U3.28}; C43.2 on -2V5.
- **Needs F8:** yes.

## T3F-001 → P-T3-4  [ ] APPROVE
- **Change:** R21–R24 keep 24 Ω 1% 0402. Add MPN RTT0224R0FTH, Ralec, C159064, and BOM Comments "Must be 24R 1% (ADuM3160 p.12). LCSC stock low (97 on 2026-11-18); fallback DigiKey".
- **Tool:** EP on usb. Expect 16 added.
- **Verify:** value and footprint unchanged; USB nets unchanged.
- **Needs F8:** no.

## T3F-005 → P-T3-5  [ ] APPROVE   ⚠ HIGH-RISK (polarity) ⚠ DESTRUCTIVE (symbol swap and lib cache replace)
- **Change:** U7 `Converter_DCDC:TMU3-0511` → `Converter_DCDC:TMA-0505S`. The new symbol has its pins at the same local positions, so the existing wires land unchanged.

  | Function | TMU3 pin | TMA pin | Location | Net |
  |---|---|---|---|---|
  | +Vin | 2 | 1 | (38.1, 167.64) | +5V_PRI |
  | −Vin | 1 | 2 | (38.1, 172.72) | GND_PRI |
  | −Vout | 3 | 4 | (58.42, 172.72) | GND |
  | +Vout | 4 | 6 | (58.42, 167.64) | +5V |

- **Method:** `python3 -I scripts/p_t3_5_swap.py <power.kicad_sch>`. It is an exact-edit script with asserts.
  - It keeps U7's UUID, position, field positions and pin UUIDs, renumbering the pins by function.
  - It swaps the lib_symbols cache entry for the stock TMA-0505S block.
  - Expected output: `pins ['1','2','4','6']`.
- **Fallback, only if an assert fails:** `mcp__kicad__replace_schematic_component`. This changes the UUID; log that.
- **Then EP on power for U7:**
  - Value `IF0505S-2WR3`
  - Footprint `Converter_DCDC:Converter_DCDC_TRACO_TMA-05xxS_12xxS_Single_THT`
  - Datasheet: the LCSC URL
  - Description `2W isolated regulated DC/DC, 4.75-5.25V in, 5V 400mA out, 3kVDC, SIP (pins 1,2,4,6)`
  - MPN IF0505S-2WR3, Manufacturer EVISUN, LCSC C7465212
- **Verify (mandatory):**
  - U7.1 +5V_PRI, U7.2 GND_PRI, U7.4 GND, U7.6 +5V. There is no U7.3.
  - Each of the 4 nets differs only by U7's renumbered pin.
  - ERC 0/1, with no lib_symbol warnings.
  - Isolation flood-fill: only U7 and U9 straddle.
  - Any polarity mismatch means immediate rollback.
- **Needs F8:** yes. The UUID is kept, so the footprint is replaced in place.

## T3F-011 → P-T3-6  [ ] APPROVE   ⚠ DESTRUCTIVE (LCSC field removal)
- **Change:** U10–U12 MPN TPD4E1B06DCKR, Manufacturer Texas Instruments, BOM Comments "Genuine TI only (patient ESD, leakage). Not at LCSC: DigiKey, consign to JLC".
- **Tool:** EP on analog_in.
- ⚠ Then `mcp__kicad__remove_schematic_component_property` name=LCSC on U10, U11 and U12.
  - Fallback: EP setting LCSC to "".
- **Verify:** no LCSC field (or an empty one); value, footprint, lib_id and nets unchanged.
- **Needs F8:** no.

## T3F-007 → P-T3-7  [ ] APPROVE
- **Change:** add C73, Device:C 10u, `Capacitor_SMD:C_0805_2012Metric`, at (71.12, 170.18) rot 0 on power. Its pins land at (71.12, 166.37) and (71.12, 173.99).
- **Connections:** power:+5V #PWR0137 on pin 1 and power:GND #PWR0138 on pin 2. No wires; same pattern as C53 in P-007.
- **Text positions:** #PWR Values at y 161.29 and 179.07; C73 Ref (71.755, 172.72), Value (71.755, 167.64).
- **Tools:** `mcp__kicad__add_schematic_component` ×3, `get_schematic_pin_locations` assert, `batch_set_schematic_property_positions`.
- **Fields (EP):** CL21A106KAYNNNE, Samsung, C15850.
- **Verify:**
  - C73.1 is on +5V and C73.2 on GND.
  - +5V = {C10.1, C28.1, C73.1, L1.1, TP8.1, U5.1, U5.3, U7.6}.
  - 148 components; ERC 0/1; no new overlaps.
- **Needs F8:** yes.

## T3F-006 → P-T3-8  [ ] APPROVE
- **Change:** add R43, Device:R 120 1%, `Resistor_SMD:R_2512_6332Metric`, at (78.74, 170.18) rot 0. Connections: #PWR0139 +5V and #PWR0140 GND on its pins.
- **Text positions:** Ref (81.28, 168.91), Value (81.28, 171.45), angle 0; left-justify if needed.
- **Fields (EP):**
  - FRC2512F1200TS, FOJAN, C2974107. It is 1 W, with 51.8k in stock. At 5 V it draws 41.7 mA and dissipates 0.21 W.
  - Tolerance 1%.
  - BOM Comments "DNP. Fit only if +5V > 5.3 V with U1 in reset (IF0505S min load 40 mA)".
- **DNP flag:** `python3 -I scripts/set_dnp.py <power.kicad_sch> R43`. It flips `(dnp no)` to `(dnp yes)` in that one block.
- **Verify:**
  - R43.1 is on +5V and R43.2 on GND.
  - DNP is set: the BOM export with `--exclude-dnp` omits R43.
  - 149 components; ERC 0/1.
- **Needs F8:** yes.

## T3F-012 → P-T3-9  [ ] APPROVE
- **Change:** C53 Voltage 10V → 25V.
- **Tool:** EP on power.
- **Verify:** that field only.
- **Needs F8:** no.

---

## End of round (Verifier)
- **Final netlist against the baseline.** Only the changes above may appear.
- **Counts:** 149 components, 128 nets. ERC 0/1. Isolation passes. No locks.
- **Then the user runs F8.** See M-T3-4.

**Summary:**
- 9 fixes.
- ⚠ P-T3-5 (polarity) and the P-T3-6 field removal.
- F8 needed for P-T3-1, 3, 5, 7 and 8.

## VERIFY cosmetic → P-T3-10  [x] APPROVE (iteration 2)
- **Actions:**
  1. Global pre-check; snapshot to `snapshots/P-T3-10/`.
  2. `mcp__kicad__batch_set_schematic_property_positions` on power: #PWR0139 Value → (78.74, 161.29, 0) and #PWR0140 Value → (78.74, 179.07, 0).
- **Verify:**
  - The netlist is identical to the iteration-1 final (`analysis/iter-1/final.net`).
  - ERC 0/1.
  - The rendered region x 60–95, y 150–190 shows no text on the R43 body.
- **Rollback:** restore the snapshot.
- **Needs F8:** no.
