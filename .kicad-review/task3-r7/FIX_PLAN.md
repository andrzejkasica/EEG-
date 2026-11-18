# FIX_PLAN: Round 7 (all approved; see STATE)
Batch: `scripts/upd_stm32.json`, applied with EP on stm32.kicad_sch. Take one snapshot labelled `P-R7-1_2_3`, then log each fix ID separately.

## R7F-001 → P-R7-1  [x] APPROVE
- **Change:** Y1 fields:
  - MPN `7V-8.000MDDQ-T`, Manufacturer `TXC`
  - CL `10pF`, ESR `<=350R`, C0 `<=3pF`
  - Datasheet: the TXC URL
  - BOM Comments: as in the JSON
- **Keep:** Value `8MHz`, footprint, lib_id and nets.
- **Verify:**
  - The fields are set and Y1 has no LCSC field.
  - Pins 1/3 on RCC_OSC_IN / RCC_OSC_OUT; pins 2/4 on GND (unchanged).

## R7F-001 → P-R7-2  [x] APPROVE
- **Change:** C48, C49 Value `15p C0G` → `10p C0G`; MPN CL10C150JB8NNNC → `CL10C100JB8NNNC`; LCSC C1644 → `C1634`.
- **Keep:** Manufacturer (Samsung Electro-Mechanics), footprint and nets.

## R7F-002 → P-R7-3  [x] APPROVE
- **Change:** J3 gets MPN `MTP125-1105S1`, Manufacturer `MINTRON`, LCSC `C358687`.

## Verifier
- **Netlist vs baseline:** only these field and value changes; connectivity identical.
- **ERC:** 0/1.
- **BOM:** every active line has an MPN.
- **F8:** not needed for the connections. The values and fields reach the PCB at the next F8, which is optional; the user can do it at Task 4 start.
