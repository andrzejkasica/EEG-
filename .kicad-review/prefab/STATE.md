# Pre-fab check (2026-12-17)

- Mode: Pre-fab check, REVIEW ONLY. No design file is written by any agent.
- Project: `hardware/EEG_Kicad_Project/` (KiCad 9.0.9). Fab: JLCPCB, 4-layer JLC04161H, HASL (user decision 2026-12-17, not ENIG).
- Board under review: `EEG_Kicad_Project.kicad_pcb` sha256 `029d68dfe2e38ddf2fc621f3bb87317bfc0051b937412b515846b04ca10e2641` (user-saved 13:31 after M-stitch-2 copy + refill + user edits; fills fresh).
- Schematics = verified iteration-3 sheets (hashes match copy_work3.sh "new").
- Last verified board: `.kicad-review/stitch/boards/work3.kicad_pcb` (sha 1ba26126…, VERIFY.md iter 3b PASS).
- Delta work3 → real (net-name diff, fills/uuids ignored; `analysis/delta_work3_vs_real.txt`):
  1. -2V5: via (153.95,125.8) 0.5/0.3 → (153.55,123.8); F.Cu 0.25 track from (154.25,124.338) now goes NW to the via instead of S.
  2. SRB1_F (/ANALOG_IN/SRB1_F) north lane rerouted: old 161.75,125.25→161.75,123.45→(161.9,123.3)→(166.2,123.3)→(169.61,119.89) replaced by stub 161.75,125.25→124.3375 and (162.45,125.95)→(162.8,125.6)→(163.9,125.6)→(169.61,119.89). South SRB1_F segments: only reordered/merged, same geometry.
  3. Nothing else (footprints, zones settings, zone_connect overrides, title block unchanged).
- Tools: kicad-cli 9.0.9 on SCRATCH copies only; `/home/andrzej/Documents/Repos/KiCAD-MCP-Server/.venv/bin/python` (numpy) for `.kicad-review/stitch/scripts/*` and `.kicad-review/ripup/checks/*`; system python3 has no numpy. pcbnew Python / MCP open_board segfault.
- Phase: 6 done (REVIEW.md). Verdict: ready after fab regen (F-001/F-002) + JLC polarity check (F-003). Next actions need user approval.
- 13:51 fab package regenerated into hardware/fab from board 029d68df (scratch plot, drill marks none, Edge_Cuts 0 D03, rev A; CSVs = staged). Uncommitted.

## P-13 APPROVED (user, 2026-12-17 "yup, do it"): U6 → TPS72325DBVR
- Reason: TPS72325DBVRM3 is not an orderable (TI lists TPS72325DBVR / DBVRG4 only). Either die may ship; S5-003 / S5-008 (LOW) accepted, bring-up check on −2V5 with C16 removal as fallback.
- Change, U6 only: schematic `power.kicad_sch` symbol instance Value TPS72325DBVRM3 → TPS72325DBVR, MPN → TPS72325DBVR, add property `LCSC` "C69932" (hidden, formatted like other symbols' LCSC property), BOM Comments → "TPS72325DBVR: no M3 orderable exists; either TI die may ship (S5-003/S5-008 accepted 2026-12-17). Hand-soldered." Board footprint U6: same Value, MPN, LCSC and BOM Comments.
- Scripts: `hardware/fab/jlc_bom_cpl.py` add C69932 to EXTENDED_HAND (it is a JLC extended part; U6 stays hand-soldered); drop U6 from NOT_AT_LCSC. `shopping_list.py` drop the U6 ORDER_OVERRIDE. Docs: ORDERING_AND_DECISIONS 1.1 / 1.2 U6 rows.
- Base hashes: power.kicad_sch 7145f010…, board 029d68df…. Scratch first; real files written only after checks.
