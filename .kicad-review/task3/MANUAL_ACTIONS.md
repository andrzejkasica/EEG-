# MANUAL_ACTIONS: Round 6 (Task 3)

## M-T3-1 (T3F-009): U7 keep-out, Task 4
- The stock TMA footprint pads are correct, but its body is about 1 mm shallower than the IF0505S (19.65 × 7.00 × 10.16 mm).
- Keep ≥ 1.5 mm clear on the face away from the pins, and add a Cmts note "U7 keep-out ≥1.5 mm (IF0505S body 7.0 mm)".
- Confirm the body side and depth on a physical sample. If they don't match, build a custom `EEG_custom.pretty` footprint.

## M-T3-2 (T3F-006, T3F-008): bring-up, U7 output
- **Light-load check:**
  1. Hold U1 in reset and measure +5V at TP8.
  2. If it reads **> 5.3 V**, fit R43 (120 Ω 2512, C2974107).
  3. Re-measure: expect 5.0 V ± 5%.
- **Plug-in check:** scope +5V_PRI (C53) and +5V (TP8) on repeated cable plug-ins. Hot-plug is "not supported" per the datasheet.
  - +5V must not go above 5.5 V (the abs-max of U2, U4 and U5).
  - Note any VBUS dips below 4.75 V.
- **Input range:** the module is specified for 4.75–5.25 V only. Log the VBUS voltage of each host or port you test.

## M-T3-3: DigiKey orders (consigned or hand-assembled)
- Genuine TI TPD4E1B06DCKR ×3 plus spares (U10–U12). **Do not accept** the TECH PUBLIC (-TP) or UMW parts; the UMW part is unidirectional.
- TPS60403DBVR (U2).
- TPS72325DBVRM3 (U6).
- If you buy the Mornsun original IF0505S-2WR3 instead of EVISUN:
  - Get its datasheet.
  - Re-verify the pinout, body, Cin/Cout and minimum load.
  - Update the U7 fields.

## M-T3-4: F8 after the fixes are verified
1. Close any open PCB editor. If none is open, delete the stale `~EEG Kicad Project.kicad_pcb.lck` (with spaces).
2. Open `EEG_Kicad_Project.kicad_pcb` and press F8, with the update-footprints and field options on.
3. Expect:
   - footprint swaps on C11, C15, C16, C23, C43 and U7;
   - new footprints C73 and R43 (DNP);
   - field updates on C41, R21–R24, U10–U12 and C53.
4. Save, then tell the Orchestrator.

## M-T3-5: Task 4 layout notes
- C53 at U7 pins 1/2; C73 at U7 pins 6/4 (shortest loops).
- R43 near the U7 output, with copper for about 0.2 W.
- R21–R24 close to U9.

## Analyzer note (round 6)
- kicad-happy IB-DET no longer lists U7 as an isolation part, because it matched TMU3 by name. This is a known false positive; the topological flood-fill passes.
