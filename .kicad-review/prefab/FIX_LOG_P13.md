# FIX LOG P-13: U6 TPS72325DBVRM3 -> TPS72325DBVR (scratch only)

Date: 2026-12-17. Fixer (apply mode). Nothing was written under hardware/ or docs/.

Scratch root: /tmp/claude-1000/s/199616982835/scratchpad/p13/
- base/ = copy of hardware/EEG_Kicad_Project/ (hashes match the repo and the STATE.md base: power 7145f010..., board 029d68df...)
- work/ = edited copy
- out/ = netlists, DRC json, pos csv, jlc/ outputs
- tools/jlc_bom_cpl.py = patched scratch copy of the script
- Edit script: /tmp/claude-1000/s/199616982835/scratchpad/p13scripts/apply.py (blocks located by walking brackets: the top-level `(symbol` instance with `(reference "U6")`, and the `(footprint` with `(property "Reference" "U6"`; lib_symbols untouched)

## Changes (U6 only)

work/power.kicad_sch (symbol instance uuid 6f77d5cd-...):
- L6834 Value TPS72325DBVRM3 -> TPS72325DBVR
- L6870 BOM Comments -> "TPS72325DBVR: no M3 orderable exists; either TI die may ship (S5-003/S5-008 accepted 2026-12-17). Hand-soldered."
- L6888 MPN TPS72325DBVRM3 -> TPS72325DBVR
- L6897-6905 new property LCSC "C69932" after MPN, `(at 0 0 0)`, font 1.27, `(hide yes)`, no uuid (schematic properties carry none), same as the other LCSC properties in the sheet

work/EEG_Kicad_Project.kicad_pcb (footprint U6, uuid 682b4fab-...):
- L11982 Value -> TPS72325DBVR
- L12017 BOM Comments -> same text as above
- L12043 MPN -> TPS72325DBVR
- L12056-12068 new property LCSC "C69932" after MPN, `(at 0 0 0)`, `(unlocked yes)`, layer F.Fab, `(hide yes)`, fresh uuid a542a79e-05c4-46f3-a820-0f785d1c745a (unique in the file), font 1 1 / thickness 0.15 (same format as the MPN property next to it)

## Hashes (sha256)
- work/power.kicad_sch: 153ce8d9fa2056dcccf34c006b6dea971a0a45c4e1459f7d3811da4b03da4262
- work/EEG_Kicad_Project.kicad_pcb: 509bf988df088d9674c206cba1c47a0d5a063ecc7813084812caf06beb2b5a4e

## Checks

1. Bracket balance and counts: PASS
```
base/power.kicad_sch  balance 0 min 0 sym_inst 77 LCSC 32 lines 10370
work/power.kicad_sch  balance 0 min 0 sym_inst 77 LCSC 33 lines 10379
base board            balance 0 min 0 fp 156 seg 625 via 189 zone 20 LCSC 137 lines 52386
work board            balance 0 min 0 fp 156 seg 625 via 189 zone 20 LCSC 138 lines 52399
```
(+9 lines in the schematic and +13 in the board: the new LCSC blocks)

2. diff base vs work: PASS. Only power.kicad_sch and the board differ (`diff -rq`). The changed lines are the U6 Value, BOM Comments and MPN lines, plus the inserted LCSC block in each file (diff shows the insertion offset by one block because the property blocks have the same shape).

3. Netlist diff (kicad-cli sch export netlist --format kicadxml, base vs work root): PASS. Only these differ: source/date header, U6 `<value>`, the U6 BOM Comments / MPN fields and properties, the new U6 LCSC field and property, and the EEG_custom.kicad_sym library URI (scratch path base/ vs work/). No net or node changed.

4. DRC with parity on work (kicad-cli pcb drc --schematic-parity --severity-all --format json): PASS
```
errors 0, unconnected 0, schematic parity 0
warnings 6 (identical to base): 4 excluded lib_footprint_mismatch (J1, U10, U11, U12),
  1 excluded silk_edge_clearance, 1 lib_footprint_mismatch TP6 (not excluded)
```
(The prompt expected 5 excluded + TP6; that is what we see: 5 excluded + TP6.)

5. JLC BOM/CPL on scratch: PASS
- Scratch tools/jlc_bom_cpl.py: NOT_AT_LCSC {'U2','U6','Y1'} -> {'U2','Y1'}; C69932 added to EXTENDED_HAND.
- Pos file: kicad-cli pcb export pos --format csv --units mm --side both on the work board.
- Run output: "JLC parts 66 in 22 lines; hand-solder 64; skipped 19".
- EEG_JLC_BOM.csv and EEG_JLC_CPL.csv are byte-identical (cmp) to hardware/fab/.
- EEG_HAND_SOLDER.csv differs only in the U6 row, which moves because rows are grouped by reason:
```
< U6,1,TPS72325DBVRM3,SOT-23-5,TPS72325DBVRM3,Texas Instruments,,not at LCSC
> U6,1,TPS72325DBVR,SOT-23-5,TPS72325DBVR,Texas Instruments,C69932,extended part (JLC fee)
```

## Notes for the writer step
- When applying the script change to the repo, the comment on the NOT_AT_LCSC line ("U6 must be the -M3 orderable") is out of date and should be updated too. The scratch copy left it as it was.
- Repo files are still the same as base (hashes checked after all the checks ran), so the work files can be copied over directly.
