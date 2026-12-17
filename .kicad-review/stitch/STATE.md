# Stitching cycle (2026-12-07)

- Phase: 6. Iteration 2 verified PASS on scratch (work2 sha b605e653…). P-5 write blocked by permission check → user runs the hash-checked copy (MANUAL_ACTIONS M-stitch-1), then refill (B) + save + GUI DRC. Open: 2 vias on R34/J3 silk labels.
- Mode: fix-only, SCRATCH ONLY. The project board must not be written.
- Project board: `hardware/EEG_Kicad_Project/EEG_Kicad_Project.kicad_pcb`, sha256 at start `0b0fac498fe581f3011c7c90dd56e1aeff3d4dcdaa675a577b7499355fa03877`
- Scratch dir: `/tmp/claude-1000/-home-andrzej-Documents-Repos-EEG-/034ceff0-3cc3-4cdf-8d57-8531ba8a1c77/scratchpad/stitch/`
  - `base/` = untouched copy (pcb, pro, dru, sch, sym lib)
  - `work/` = Fixer output (same file set)
- Backend: file-level S-expression edits (pcbnew Python and MCP open_board segfault; no zone refill possible here). kicad-cli 9.0.9 on scratch copies only.
- Tools: system python3 (PIL, no numpy); `/home/andrzej/Documents/Repos/KiCAD-MCP-Server/.venv/bin/python` (numpy).
- Approvals (user, in chat 2026-12-07: "do steps 1-3 together on a scratch copy"): S-1, S-2, S-3 APPROVED for scratch. Writing to the real board needs a separate approval.
- Iteration 2 approvals (user 2026-12-07): P-4 move silk vias, P-3b (B thermal, F solid), P-5 write real board.
- Iteration: 1 of 3

## Paused 2026-12-07 (resume here)
- User decision 2026-12-07: **thermal reliefs on the TOP pours too** (F_GND, F_GND_PRI), i.e. all four outer pours thermal. This supersedes P-3b. Not applied yet.
- Durable copies (scratch /tmp may be wiped): `boards/base2.kicad_pcb` (= real board, sha 881cb444…), `boards/work2.kicad_pcb` (verified iteration 2, sha b605e653…; bottom thermal, top solid).
- Next steps:
  1. Check the real board sha is still 881cb444…; if the user changed it, rebuild from the new board with `scripts/stitch_place.py`.
  2. Make work3 = work2 with `(connect_pads yes` → `(connect_pads` in F_GND and F_GND_PRI. Iteration 1 estimate: C4.2 (144.70,123.58) and U3.33 (152.34,126.25) may get only 1 spoke → decide per-pad fallback (pad-level solid override) after the user's refill + GUI DRC shows starved thermals.
  3. Verifier diff/DRC on work3; then the user runs the hash-checked copy (KiCad closed) — the auto-mode permission check blocked agent writes to the real board.
  4. User: refill (B), save, GUI DRC (60 stale In2 clearance errors must vanish; check starved thermals).
  5. Decide on 2 vias over silk labels (R34 0.28 mm, J3 0.22 mm): recommended nudge labels ~0.5 mm.
  6. Regenerate fab files.

## Resumed 2026-12-17 — iteration 3 (P-6: top pours thermal)
- Real board sha now `9c2978c6d2880e8cba9ae84f261ddc3b6dbff4ba7b138eead3fc14ceb9f400f0` (saved 2026-12-07 23:09). It is work2 (M-stitch-1 done) + user GUI refill + a small user GND edit (3 F.Cu GND segments re-drawn around (154.75–155.05, 124.3–125.7), 1 GND via modified). Zone fills are fresh (user-refilled).
- **P-6 APPROVED (user, 2026-12-07 and again 2026-12-17 "yes, build the top thermal relief version"):** work3 = real board with `(connect_pads yes` → `(connect_pads` in zones F_GND and F_GND_PRI only. Nothing else changes. SCRATCH ONLY; writing the real board is a separate user step.
- Scratch dir (this session): `/tmp/claude-1000/s/330956248707/scratchpad/stitch3/` (`base3/`, `work3/`). Durable copies go to `.kicad-review/stitch/boards/base3.kicad_pcb`, `work3.kicad_pcb`.
- Iteration: 3 of 3.
- **P-7 APPROVED (user, 2026-12-17 "move the R34 and J3 labels off the vias"):** in work3, move the Reference text of R34 (F.SilkS, local at 2.64 0; via (162.75,137.25) 0.6 under it) and J3 (F.SilkS, local at 0.8 -2.64, fp rot 90; via (125.15,101.50) 0.6 under it). Text only; vias and copper stay. Target: ≥0.15 mm from the via disc, no new silk overlaps, not on pads/mask openings, label still clearly next to its part. Applied after P-6 in the same work3 file.
- **P-8 APPROVED (user, 2026-12-17 "set the revision to A"):** add `(title_block (rev "A"))` after `(paper ...)` in the work3 board and in scratch copies of all 5 schematic sheets (root, usb, power, stm32, analog_in), matching KiCad's own formatting (tabs, multi-line). Revision only; no other title-block fields. Schematics: scratch copies in `stitch3/work3/`; real files written only by the user's copy step, together with the board.
- **P-9 APPROVED (user, 2026-12-17 "add the GND via at 146.05, 121.45"):** in work3, add a GND via 0.6/0.3 (through, F.Cu–B.Cu) at (146.05, 121.45), as a return-path via for the U1-side MOSI/MISO layer changes (preorder REVIEW.md line 35: estimated ≥0.3 mm to all other copper, but that predates the 2026-12-07 stitching — re-check). Copy the attributes of an existing stitching via (tenting, free/zone-stitch flags) from the board.
- **P-10 APPROVED (user, 2026-12-17 "clean up the SPI track ends and stubs near U1"; = pre-order open item 3):** in work3: (a) SPI1_SCK segments (143.6,121.9)-(145.5,121.9) and (145.525,121.925)-(145.9,122.3) → make them share one endpoint; (b) remove the 0.07 mm MISO jog at its U1-side layer-change via (straight run + single 45° bends, no staircase); (c) delete the leftover stubs entirely inside the U6.1 pad (0.46 mm) and C38.1 pad (0.375 mm), only if nothing else ends on them (preorder REVIEW.md lines 28, 36). Geometry only; no net, width or layer changes. Re-check P-9 via clearances after this.
- 2026-12-17 Fixer done: P-6, P-7, P-8, P-10 applied to scratch work3 (board sha 729d7697…, sheets in boards/sch_work3/). P-9 not needed: a 0.5/0.3 GND via already sits at (146.05,121.45). P-10(c) C38.1 stub kept (a track ends on it). P-10(b) moved the MISO via 0.0707 mm. P-11 (firmware, done directly by orchestrator): PA3 DRDY EXTI → falling edge in firmware.ioc + main.c; EXTI3 NVIC still not enabled (asked the user). Next: Verifier on work3.
- P-11b (user approved 2026-12-17): EXTI3 NVIC enabled at priority 5 (firmware.ioc NVIC.EXTI3_IRQn; main.c MX_GPIO_Init EXTI init; stm32f4xx_it.c/.h EXTI3_IRQHandler → HAL_GPIO_EXTI_IRQHandler(ADS_DRDY_Pin)). CRLF kept. Not compiled (no arm-none-eabi-gcc on this machine).
- 2026-12-17 Verifier iter 3: P-7, P-8, P-9 (no-op), P-10 PASS. P-6 REGRESSION (predicted after refill): U1.18 (VSS) + C4.2 lose GND (0 spokes); starved: C3.2, U3.51 (0, track-connected), Y1.4, C8.2, C14.2, U9.15 (1); 6 U1/U3 pads at 2 narrow spokes. Copy to real board ON HOLD until the user decides P-6 handling.
- **P-6 REPLACED by P-6b (user, 2026-12-17, AskUserQuestion: "Hand-soldered only"):** F_GND / F_GND_PRI back to solid (`connect_pads yes`, as base3). Footprint-level thermal (`zone_connect 1`) on the top-side hand-soldered parts: U3, U2, U6, Y1, U7, U10, U11, U12, J1, J2, J3, J4, J5 (only those on F.Cu). For any of their GND/GND_PRI pads estimated at <2 spokes, a pad-level solid override (`zone_connect 2`) is pre-approved. Reflow (JLC) parts keep solid.
- **P-12 APPROVED (user, 2026-12-17 "update the U6 and U2 schematic values"):** power.kicad_sch Value U6 TPS72325DBVT → TPS72325DBVRM3, U2 TPS60403DBV → TPS60403DBVR (= their MPN fields), in scratch sch_work3 + the matching footprint Value in the work3 board. Also check U2 LCSC field (a quick window read showed C404746, which is the L1–L4 code; U2 should have none) — report, do not change without approval.
- 2026-12-17 Fixer: P-6b + P-12 applied to work3 (board sha 1ba26126…, power.kicad_sch 7145f010…). Solid pad overrides: U3.51, Y1.4. U7.4/U7.2 not overridden (top fill never reaches them; override would only make inner/bottom solid). U2 has no LCSC field (the C404746 read was from L3/L4). Next: Verifier on P-6b + P-12.
- 2026-12-17 BOM/CPL/hand-solder regenerated from work3 (board 1ba26126…, power 7145f010…) into .kicad-review/stitch/fab_staging/ (JLC BOM identical; CPL has the C4/C16/C22/R12 moves; hand-solder has new U2/U6 values). NOT copied to hardware/fab. Gerbers wait for the user refill + save; then regenerate all fab files together from the real board.
- 2026-12-17 Verifier iter 3b: P-6b, P-12 PASS (also P-7/P-8/P-10 unchanged). 0 real DRC issues, no pad <2 spokes predicted. Copy step = MANUAL_ACTIONS M-stitch-2 (scripts/copy_work3.sh). Phase 6 after user copy + refill + GUI DRC.
- 2026-12-17 12:52: user refilled+saved the OLD board (copy not done): real board sha 4ff4b8881b059614a4b5092a4fe23802e9da0d990f526c80752282afdcb5d217 = base3 apart from fills (verified). copy_work3.sh updated to expect it.
