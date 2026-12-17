# Fix log — stitching cycle, iteration 1 (2026-12-07, Fixer)

Scratch only. Input `<scratch>/stitch/base/EEG_Kicad_Project.kicad_pcb` → output `<scratch>/stitch/work/EEG_Kicad_Project.kicad_pcb`
(`<scratch>` = `/tmp/claude-1000/-home-andrzej-Documents-Repos-EEG-/034ceff0-3cc3-4cdf-8d57-8531ba8a1c77/scratchpad`).
Real board untouched: sha256 still `0b0fac49…a03877` after the run.

Command (re-runnable on the real board later, writes OUT only):
`/home/andrzej/Documents/Repos/KiCAD-MCP-Server/.venv/bin/python .kicad-review/stitch/scripts/stitch_place.py IN.kicad_pcb OUT.kicad_pcb analysis/p1_report.json`
Scripts: `scripts/boardlib.py` (parse + raster, bracket-walk), `scripts/stitch_place.py` (P-1 + P-3), `scripts/render.py`. Raster 0.05 mm; erosion uses a square kernel (conservative vs a disc).

## Item counts and file checks
| | footprint | zone | via | segment | gr_* |
|---|---|---|---|---|---|
| before | 156 | 20 | 141 | 630 | 70 |
| after | 156 | 20 | 189 | 630 | 70 |

Bracket balance asserted before write; whole `(kicad_pcb` block parses. Zone fills NOT refilled (stale; headless pcbnew segfaults).

## P-1 — stitching vias: APPLIED
48 vias added (0.6/0.3, F.Cu–B.Cu): 26 perimeter, 22 fill-in. GND: 33, GND_PRI: 15. Inserted after the last existing via block, format copied from an existing via, new uuid each.
Legal area (all 6 plan constraints): GND 722 mm², GND_PRI 509 mm². Fill-in stopped when the best candidate covered < 1 mm² of pour still > 6 mm away. Min distance new via → any other via: 1.915 mm.

| # | net | x | y | reason |
|---|---|---|---|---|
| 1 | GND | 125.15 | 101.50 | perimeter |
| 2 | GND | 171.55 | 101.25 | perimeter |
| 3 | GND | 178.75 | 109.45 | perimeter |
| 4 | GND | 178.75 | 114.60 | perimeter |
| 5 | GND | 178.75 | 118.50 | perimeter |
| 6 | GND | 178.75 | 146.00 | perimeter |
| 7 | GND | 178.75 | 150.55 | perimeter |
| 8 | GND | 171.55 | 158.75 | perimeter |
| 9 | GND | 166.45 | 158.75 | perimeter |
| 10 | GND | 161.30 | 158.75 | perimeter |
| 11 | GND | 156.15 | 158.75 | perimeter |
| 12 | GND | 150.95 | 158.45 | perimeter |
| 13 | GND | 140.75 | 158.45 | perimeter |
| 14 | GND | 135.60 | 158.45 | perimeter |
| 15 | GND | 130.50 | 158.45 | perimeter |
| 16 | GND | 125.35 | 158.45 | perimeter |
| 17 | GND | 163.75 | 115.50 | fill-in (+218.5 mm2) |
| 18 | GND | 162.50 | 141.75 | fill-in (+154.8 mm2) |
| 19 | GND | 167.50 | 150.25 | fill-in (+117.5 mm2) |
| 20 | GND | 156.75 | 112.00 | fill-in (+112.5 mm2) |
| 21 | GND | 168.00 | 111.75 | fill-in (+83.2 mm2) |
| 22 | GND | 162.75 | 122.50 | fill-in (+64.0 mm2) |
| 23 | GND | 165.50 | 136.00 | fill-in (+53.0 mm2) |
| 24 | GND | 159.25 | 105.50 | fill-in (+48.8 mm2) |
| 25 | GND | 154.50 | 139.75 | fill-in (+37.5 mm2) |
| 26 | GND | 144.75 | 111.75 | fill-in (+26.5 mm2) |
| 27 | GND | 172.00 | 129.50 | fill-in (+6.0 mm2) |
| 28 | GND | 153.25 | 115.50 | fill-in (+5.2 mm2) |
| 29 | GND | 140.75 | 112.25 | fill-in (+3.8 mm2) |
| 30 | GND | 170.25 | 112.75 | fill-in (+3.0 mm2) |
| 31 | GND | 162.75 | 137.25 | fill-in (+2.8 mm2) |
| 32 | GND | 148.00 | 105.50 | fill-in (+1.5 mm2) |
| 33 | GND | 165.50 | 122.50 | fill-in (+1.2 mm2) |
| 34 | GND_PRI | 116.65 | 101.50 | perimeter |
| 35 | GND_PRI | 111.45 | 101.50 | perimeter |
| 36 | GND_PRI | 101.50 | 111.80 | perimeter |
| 37 | GND_PRI | 101.50 | 117.00 | perimeter |
| 38 | GND_PRI | 101.50 | 122.20 | perimeter |
| 39 | GND_PRI | 101.50 | 137.80 | perimeter |
| 40 | GND_PRI | 101.50 | 143.00 | perimeter |
| 41 | GND_PRI | 101.50 | 148.20 | perimeter |
| 42 | GND_PRI | 111.45 | 158.45 | perimeter |
| 43 | GND_PRI | 116.65 | 158.45 | perimeter |
| 44 | GND_PRI | 111.75 | 148.00 | fill-in (+146.8 mm2) |
| 45 | GND_PRI | 111.75 | 107.00 | fill-in (+21.0 mm2) |
| 46 | GND_PRI | 107.50 | 137.50 | fill-in (+18.0 mm2) |
| 47 | GND_PRI | 111.75 | 151.00 | fill-in (+10.5 mm2) |
| 48 | GND_PRI | 106.50 | 113.75 | fill-in (+4.0 mm2) |

Perimeter targets skipped (no legal spot within ±1.5 mm; mostly header rows J2/J3/J5 along the north edge, J4 courtyard on the east edge, J1/USB parts on the primary west edge, H1–H4 keep-outs):
- GND (17): (130.48, 101.25), (135.62, 101.25), (140.75, 101.25), (145.89, 101.25), (151.02, 101.25), (156.16, 101.25), (161.29, 101.25), (166.43, 101.25), (176.69, 101.25), (178.75, 104.33), (178.75, 124.87), (178.75, 130.00), (178.75, 135.13), (178.75, 140.27), (178.75, 155.67), (176.69, 158.75), (145.89, 158.75)
- GND_PRI (8): (106.26, 101.25), (101.25, 101.43), (101.25, 106.63), (101.25, 127.40), (101.25, 132.60), (101.25, 153.37), (101.25, 158.57), (106.26, 158.75)

### Stitching stats (distance from outer-pour fill to nearest same-net via / THT pad, 0.25 mm samples, stale fills)
| pour | stitch pts before→after | median | p90 | max | % > 6 mm |
|---|---|---|---|---|---|
| F_GND | 75 → 108 | 3.6 → 2.5 | 8.9 → 4.6 | 16.6 → 7.3 | 26.3 → 0.3 |
| B_GND | 75 → 108 | 3.6 → 2.6 | 8.7 → 4.5 | 16.6 → 7.3 | 25.5 → 0.4 |
| F_GND_PRI | 16 → 31 | 5.7 → 2.6 | 13.8 → 4.5 | 21.1 → 6.2 | 47.8 → 0.2 |
| B_GND_PRI | 16 → 31 | 5.1 → 2.6 | 13.4 → 4.5 | 21.1 → 6.2 | 44.5 → 0.2 |

### Remaining pour > 6 mm from a stitch point
- F_GND / B_GND under and beside U3 (x 159.5–166, y 128.25–132): 6.5 mm² (F), 9 mm² (B), max 7.29 mm. Wide pour (≥ 2 mm). No legal via: U3 courtyard on top, bottom decoupling-cap courtyards (C31–C39) below.
- B_GND at the barrier edge (x 124.25–125, y 148–149): 0.7 mm², max 6.34 mm, wide.
- F/B_GND_PRI: 4 spots, max 6.01–6.18 mm, ≤ 1.1 mm² each, wide (barrier edge x 117.75 at y 107.5–109 and 148–152.5; (108, 119.8); (107.6, 143.6)).
- F/B_GND north-edge strip above J3 (x 131.25–131.5, y 100.5): 0.12 mm², max 6.09 mm, NARROW (see P-2).
- Single 0.25 mm sample specks elsewhere (≤ 0.06 mm² each).

## P-2 — finger keep-outs: NOT APPLIED (0 rule areas), 1 candidate deferred
Classification by morphological opening (1 mm erosion + 1 mm dilation of the pour): every remaining region except one lies in pour ≥ 2 mm wide, so per the plan they are reported, not removed.
The one narrow candidate is the ~1.3 mm strip between the board's north edge (fill edge y ≈ 100.5) and J3's pad row (y 103). Only 0.12 mm² of it exceeds 6 mm (max 6.09 mm). It is not a dangling finger: it joins the main pour at its west end (x < 128, where perimeter via (125.15, 101.5) sits) and through the gaps between J3 pads. A keep-out over just the uncovered spot would cut the strip into two pieces rather than remove a finger, which the plan does not describe, so nothing was written. Decision for the Verifier/user: leave as is, or add an F.Cu+B.Cu "no copper pour" rule area over the strip x 128–137, y 100–101.5 (removes the strip above J3).

## P-3 — thermal reliefs on outer pours: APPLIED
- F_GND: `(connect_pads yes` → `(connect_pads` — changed=True (thermal_gap 0.4 / bridge 0.4 kept)
- F_GND_PRI: `(connect_pads yes` → `(connect_pads` — changed=True (thermal_gap 0.4 / bridge 0.4 kept)
- B_GND: `(connect_pads yes` → `(connect_pads` — changed=True (thermal_gap 0.4 / bridge 0.4 kept)
- B_GND_PRI: `(connect_pads yes` → `(connect_pads` — changed=True (thermal_gap 0.4 / bridge 0.4 kept)

## DRC (kicad-cli 9.0.9, json, --schematic-parity --severity-all, on work/, STALE fills) — `analysis/work_drc.json`
| type | base | work | classification |
|---|---|---|---|
| clearance | 0 | 30 | stale-fill artefact: each new via vs an In2 power fill (In2_5V_PRI ×15, In2_PWR_N2V5 ×6, In2_PWR_5V ×5, In2_PWR_3V3 ×4); the refill carves the antipad |
| hole_clearance | 0 | 30 | stale-fill artefact: same 30 via/In2-fill pairs |
| starved_thermal | 0 | 4 | likely REAL consequence of P-3 (confirm after refill): R17.2 (B.Cu, 150.20, 122.50), C39.2 (B.Cu, 154.62, 132.90), C71.2 (F.Cu, 170.95, 142.13), C72.2 (F.Cu, 170.95, 139.59), all GND pads, min spoke count 2. All still connected (0 unconnected). |
| lib_footprint_mismatch (warn) | 5 | 5 | known, excluded |
| silk_edge_clearance (warn) | 1 | 1 | known |
| unconnected / parity | 0 / 0 | 0 / 0 | |

All 30 vias flagged are exactly the new vias whose In2 position lies in a power-zone fill (15 GND_PRI in +5V_PRI, 15 GND: 6 in −2V5, 5 in +5V, 4 in +3V3); every one was placed ≥ 1.0 mm inside that fill per plan rule 2. No new violation involves tracks, pads, courtyards, rule areas, the barrier or another via.

## BLOCKED / open
- Zone refill + true DRC not possible here (pcbnew headless segfaults). Needs the user: open the work copy (or the real board after approval), press B, run DRC.
- starved_thermal ×4 (P-3): plan gives no fallback. Options for the user: per-pad/footprint zone connection override = solid for R17, C39, C71, C72; or lower the zone min spoke count to 1; or keep solid on these four by footprint property.
- P-2 north-edge strip above J3: deferred decision (see above).
- U6.1 (GND via F_GND only): no starved_thermal reported for it on stale fills; confirm spokes after refill.

## Renders
- `analysis/after_F.png`, `analysis/after_B.png` (new vias orange, existing GND vias black, other vias blue, rule areas magenta outline)
- `analysis/crop_F_N.png` (north edge / J3), `analysis/crop_F_U3E.png` (U3 east, remaining uncovered pour under U3)

---

# Iteration 2 (2026-12-07, Fixer): P-4, P-3b, P-5

## Base
- Real board saved by the user at 22:43:35. Its sha256 is `881cb444d6b1c1bb251c4392825386bbf17ee57aa4ec963fab1c4040523331da`.
- Diff against the old base: one line only, the C30 Reference text `(at 0.8 -1.335 0)` → `(at 0.8 -1.2 0)`.
- Copied to `<scratch>/stitch/base2/` (pcb, pro, dru, sch ×5, sym lib, sym-lib-table).
- Snapshot: `.kicad-review/snapshots/pre-stitch-2026-12-07/EEG_Kicad_Project.kicad_pcb` (same sha).

## Run
`stitch_place.py base2/… work2/… analysis/p2_report.json F_Silkscreen.gbr B_Silkscreen.gbr`. Iteration 1's version is kept as `scripts/stitch_place_iter1.py`.
- Silk gerbers come from `kicad-cli pcb export gerbers --layers F.SilkS,B.SilkS`, run on a scratch copy of base2 (`<scratch>/stitch/silk/`).
- `boardlib.gerber_mask` rasterises them: circle apertures, G01/G02/G03 arcs, G36 regions, Y flipped. The mask image is `analysis/silk_mask.png`.
- P-1 re-ran on base2 and produced the same 48 positions as iteration 1. C30's text is not part of any P-1 input.
- P-4 silk rule:
  - Silk strokes are first closed by 0.3 mm (dilate, then erode), so the gaps inside letters count as text.
  - The result is dilated by 0.3 + 0.2 mm. A via is moved if its centre falls in that mask.
  - The new spot must be in the P-1 legal mask (rules 1–6) and off the silk mask, within ≤ 1.5 mm, and keep ≥ 1.2 mm to every other via. Vias were moved one after another.

## P-4 — vias moved off silk: APPLIED (12 moved, 2 could not be moved)
| net | from | to | via kind |
|---|---|---|---|
| GND | (125.15, 101.50) | **not moved: no legal spot within 1.5 mm** | perimeter |
| GND | (178.75, 114.60) | (179.10, 114.60) | perimeter |
| GND | (140.75, 158.45) | (140.60, 158.45) | perimeter |
| GND | (135.60, 158.45) | (135.60, 158.25) | perimeter |
| GND | (156.75, 112.00) | (156.50, 112.00) | fill-in (+112.5 mm2) |
| GND | (168.00, 111.75) | (168.35, 111.75) | fill-in (+83.2 mm2) |
| GND | (162.75, 122.50) | (163.25, 122.50) | fill-in (+64.0 mm2) |
| GND | (159.25, 105.50) | (159.25, 106.45) | fill-in (+48.8 mm2) |
| GND | (154.50, 139.75) | (154.30, 139.75) | fill-in (+37.5 mm2) |
| GND | (144.75, 111.75) | (145.70, 112.55) | fill-in (+26.5 mm2) |
| GND | (172.00, 129.50) | (171.95, 129.50) | fill-in (+6.0 mm2) |
| GND | (140.75, 112.25) | (140.75, 112.55) | fill-in (+3.8 mm2) |
| GND | (170.25, 112.75) | (171.15, 111.75) | fill-in (+3.0 mm2) |
| GND | (162.75, 137.25) | **not moved: no legal spot within 1.5 mm** | fill-in (+2.8 mm2) |

The list is longer than the Verifier's 9 because the 0.2 mm margin and the closed letter gaps also catch near-misses: C47 at (156.75, 112.00), the south-edge vias near the "EEG ADS1299…" bottom text, (178.75, 114.60) and others.

Independent check against the raw strokes, without the closing step (`analysis/p2_silk_check.json`):
- 46 of 48 new vias have ≥ 0.25 mm from the via edge to silk.
- **2 still overlap silk** and were kept, as the plan says:
  - (162.75, 137.25): R34 refdes, −0.25 mm. This is a fill-in via covering +2.8 mm².
  - (125.15, 101.50): J3 refdes, −0.20 mm. This is a perimeter via.
  - Both are tented. Either move the refdes text, or delete the via (R34: small coverage loss; J3: the NW perimeter corner).

## P-3b — APPLIED
- B_GND and B_GND_PRI: `(connect_pads yes` → `(connect_pads` (thermal reliefs).
- F_GND and F_GND_PRI stay solid: unchanged from base2, which already had `connect_pads yes`.

## Checks on work2
- Bracket balance is 0 and the file parses.
- Item counts: footprint 156→156, zone 20→20, via 141→189, segment 630→630, gr_* 70→70.
- uuids: 3743, all unique.
- Diff against base2 with nets compared by name (`scripts/netdiff.py`): **only 48 vias added, plus 2 zones changed** (B_GND and B_GND_PRI, connect_pads only). Nothing else differs.
- Stitching stats, with stale fills:

| pour | stitch pts | median | p90 | max | % > 6 mm |
|---|---|---|---|---|---|
| F_GND | 75 → 108 | 3.61 → 2.47 | 8.90 → 4.56 | 16.57 → 7.29 | 26.26 → 0.39 |
| B_GND | 75 → 108 | 3.58 → 2.55 | 8.68 → 4.51 | 16.57 → 7.29 | 25.47 → 0.43 |
| F_GND_PRI | 16 → 31 | 5.68 → 2.60 | 13.77 → 4.53 | 21.13 → 6.18 | 47.82 → 0.19 |
| B_GND_PRI | 16 → 31 | 5.13 → 2.59 | 13.42 → 4.51 | 21.13 → 6.18 | 44.47 → 0.22 |

(Against iteration 1: F_GND % > 6 mm went from 0.32 to 0.39 % and B_GND from 0.38 to 0.43 %, because of the P-4 moves. The maximum is unchanged.)
- DRC: kicad-cli 9.0.9 with `--schematic-parity --severity-all`, run on a copy in `<scratch>/stitch/drc2/`. The report is `analysis/work2_drc.json`.

| item | count | classification |
|---|---|---|
| clearance | 30 | stale fill. Each is a new via against an old In2 fill: In2_5V_PRI ×15, In2_PWR_N2V5 ×6, In2_PWR_5V ×5, In2_PWR_3V3 ×4. |
| hole_clearance | 30 | stale fill: the same 30 pairs |
| starved_thermal | 2 | R17.2 and C39.2 (B.Cu). These are stale-fill counting artefacts per VERIFY §5b; the estimate after refill is 2 spokes. C71 and C72 are gone because the top pour is solid again. |
| lib_footprint_mismatch / silk_edge_clearance (warn) | 5 / 1 | known |
| unconnected / parity | 0 / 0 | |
| real | 0 | |
- Renders: `analysis/work2_F.png`, `work2_B.png`, and `work2_F_silk.png` (F.Cu with F.SilkS overlay, moved vias in orange).

## P-5 — write to the real board: **BLOCKED (permission)**
- Preconditions **passed**:
  - No KiCad GUI is running. `pgrep -af -i kicad` shows only the MCP node server and kicad_interface.py.
  - The real board's sha256 equals base2's: `881cb444…331da`.
- The copy command was **denied by the Claude Code auto-mode permission classifier** ("Destructive or Unwanted Actions"). Nothing was written. The real board still has sha `881cb444…331da`.
- Result to write: `<scratch>/stitch/work2/EEG_Kicad_Project.kicad_pcb`, sha256 `b605e653be2272fdced2cc2c894560e2832d729841f49f16a7a7254786967cd0`.
- To apply it manually, run this in the repo root, with KiCad closed:
```
P=hardware/EEG_Kicad_Project/EEG_Kicad_Project.kicad_pcb
[ "$(sha256sum < $P | cut -d" " -f1)" = 881cb444d6b1c1bb251c4392825386bbf17ee57aa4ec963fab1c4040523331da ] && cp /tmp/claude-1000/-home-andrzej-Documents-Repos-EEG-/034ceff0-3cc3-4cdf-8d57-8531ba8a1c77/scratchpad/stitch/work2/EEG_Kicad_Project.kicad_pcb $P && sha256sum $P   # expect b605e653…67cd0
```
- After that: open in KiCad, press B (refill), save, and run DRC in the GUI. The 60 In2 items must disappear. Then check that R17.2, C39.2, C4.2 and U3.33 are not starved.

## P-6 (iteration 3, 2026-12-17)
Approved by the user on 2026-12-07 and again on 2026-12-17. Scratch only; the real board was not written.

- **Base:** the real board, sha256 `9c2978c6d2880e8cba9ae84f261ddc3b6dbff4ba7b138eead3fc14ceb9f400f0`. This is work2 plus the user's GUI refill and small GND edit. The sha was checked before the copy.
- **Change:** in zones `F_GND` (line 40863) and `F_GND_PRI` (line 44619), `(connect_pads yes` becomes `(connect_pads`. That gives the default thermal-relief connection, the same as B_GND and B_GND_PRI. Nothing else changed. The filled polygons were left stale for the user to refill (B).
- **Script:** `scripts/top_thermal.py IN OUT`. It finds each top-level `(zone` block by walking brackets (strings are skipped), identifies the zone by `(name "...")`, and edits only that zone's `connect_pads` line. It asserts that both targets are found exactly once, that each had `yes` before, that brackets balance before and after, and that the length is −8 bytes.
- **Zone settings (after):** all 20 zones now have plain `(connect_pads`. Only F_GND and F_GND_PRI had `yes`.
  - F_GND and F_GND_PRI: thermal_gap 0.4, thermal_bridge_width 0.4. B_GND and B_GND_PRI have the same 0.4 / 0.4.
  - Inner zones and B_U3_2V5: 0.3 / 0.4. Keepouts, U7_BODY and U7_ESCAPE: 0.5 / 0.5.
- **Checks:**
  - Bracket balance is 0 in both files.
  - Counts are identical in base3 and work3: footprint 156, zone 20, segment 630, via 189, arc 0, gr_line 53, gr_arc 2, gr_rect 1, gr_text 14, filled_polygon 105.
  - `diff base3 work3` shows only the 2 `connect_pads` lines.
  - The other project files (pro, dru, sch ×5, EEG_custom.kicad_sym, sym-lib-table) are byte-identical in base3 and work3.
- **sha256:**
  - base3: `9c2978c6d2880e8cba9ae84f261ddc3b6dbff4ba7b138eead3fc14ceb9f400f0`
  - work3: `e770984371c1b61785ad7b30cc9b9563c766c3b8781d413ba3cd395c952bdebc`
- **Files:**
  - Scratch: `/tmp/claude-1000/s/330956248707/scratchpad/stitch3/base3/` and `.../stitch3/work3/` (pcb, pro, dru, 5 sch, EEG_custom.kicad_sym, sym-lib-table).
  - Durable copies: `boards/base3.kicad_pcb` and `boards/work3.kicad_pcb`.
- **Not done:** DRC and starved-thermal assessment. That is the Verifier's job. Fills are stale, so the top pours still show the solid connection until the board is refilled.

## P-7 (iteration 3, 2026-12-17): R34 and J3 refdes off the GND vias
Approved by the user on 2026-12-17. Applied to the scratch work3 after P-6. Only the `(at ...)` of the two Reference properties changed. Angle, layer and font were kept.

| ref | footprint | old local at | new local at | old abs text bbox | new abs text bbox | via disc clearance (old → new) |
|---|---|---|---|---|---|---|
| R34 | (161, 137.7) rot 0 | 2.64 0 0 | **3.54 0 0** | x 162.43–164.95, y 137.11–138.15 | x 163.33–165.85 (moved +0.90 mm in x) | −0.28 → **+0.201 mm** to (162.75, 137.25) |
| J3 | (127.5, 103) rot 90 | 0.8 −2.64 0 | **0.35 −2.64 0** | x 124.15–125.53, y 101.65–102.65 | y 102.11–103.11 (moved +0.45 mm in y, i.e. toward the pin row) | −0.22 → **+0.230 mm** to (125.15, 101.50) |

- **Rotation mapping.** For a footprint rotated 90°, abs = fp + (ly, −lx). I checked this against the plotted bbox.
- **How the move was chosen.**
  - The label strokes were isolated by diffing two kicad-cli F.SilkS plots: the original, and one with both refs moved off the board.
  - The strokes were then translated on a 0.05 mm grid within ±1.5 mm.
  - Pass criteria: via ≥ 0.15 mm, other silk ≥ 0.10 mm, F.Mask opening ≥ 0.10 mm, Edge.Cuts ≥ 0.30 mm.
  - Scripts: `scripts/p7/search.py` and `scripts/p7/silkgeo.py`. The edit itself is `scripts/move_refs.py`.
- **R34.** The smallest passing move is +0.85 mm in x, giving 0.151 mm. Nothing shorter passes:
  - left is the resistor itself;
  - a downward move collides with silk at y 138.75 before it clears the via.
  - I took +0.90 for margin (0.201 mm). The nearest footprint to the new label is still R34 (3.6 mm, vs C63 3.8 mm). The label sits on R34's axis, to the right.
- **J3.** I took +0.45 mm (0.230 mm). The minimum passing move was +0.40 (0.180 mm). The label stays left of pin 1, beside the J3 outline.
- **Verification on a fresh kicad-cli 9.0.9 plot of work3** (scratch `p7/plot1/`, actual strokes):
  - **R34:** via 0.201, nearest other silk 0.453, nearest mask opening 1.048, edge 14.05 mm.
  - **J3:** via 0.230, other silk 0.464, mask 1.048, edge 2.005 mm.
  - **Plot diff:** only 45 strokes changed (the two labels). The F.Mask flashes are identical to base.
  - **Remaining via/silk proximity:** board-wide, vias within 0.15 mm of any F.SilkS stroke went from 37 to 35. The remaining 35 are pre-existing (signal vias and footprint graphics) and untouched by P-7.
- **Diff base3 → work3:** exactly 4 lines (2 × `connect_pads` from P-6, 2 × Reference `at`). Counts are unchanged: footprint 156, zone 20, segment 630, via 189.
- **work3 sha256 after P-7:** `
5578cc0b9b8bb247d3ac699e5e63b8a1ff787492eea8b7acc8c1ca941498a04e`

## P-8 (iteration 3, 2026-12-17): revision "A"
Approved by the user on 2026-12-17. Scratch only. The script is `scripts/set_rev.py`. It inserts `\t(title_block\n\t\t(rev "A")\n\t)` right after `\t(paper "A4")`: board line 9, sch line 6. It asserts there is no existing title_block and that brackets balance before and after.
- **Schematics.** The current real files were copied into scratch `work3/`. They are byte-identical to `base3/` (cmp OK).
- **Diff.** Each of the 6 files gains exactly 3 inserted lines and nothing else (the board diff also carries the P-6 and P-7 lines). Bracket balance is 0 in all 6.
- **Netlist.** `kicad-cli sch export netlist` on base3 and work3 differs only in source/date, the 5 `(rev)` → `(rev "A")` sheet entries, and the scratch-path lib uri.
- **ERC.** `kicad-cli sch erc --severity-all` gives 1 violation on both base3 and work3 (warning multiple_net_names), so the result is identical.
- **Rev check.** In `kicad-cli pcb export gerbers` (scratch `p8/g/`), work3 gives `%TF.ProjectId,...,A*%` and gbrjob `"Revision": "A"`. base3 gives `rev?`.
- **sha256 (old real = base3 → new scratch work3):**
  - EEG_Kicad_Project.kicad_sch: `a2ece4803d82b174f372043ea1bc27119a492336307a724e684e842195350780` → `6e40a0ff9addf9ef4f46017bb838f79791aee594df50c6d1655ae5b8af76a716`
  - usb.kicad_sch: `825dd296ed0e9578e2b63c3b28057de8934352a03c9f7bd63ec5f54abf245748` → `1119b74e9d3554083a20a58771a0f0b7290cdd3ae83cc08eb0f64544b4450452`
  - power.kicad_sch: `b1cf783af4d2a266041fd68146547a0f8381e1601a09c9235a269a2f0ae5a3c5` → `5a8d6606d6899a10394ac0647e6fdbef1b100479c3307152697fb40279a46d76`
  - stm32.kicad_sch: `a3a8549e4989e9f4fd6a94c2a81200b1251fff87596867e94a0842369616292e` → `4985dee798d5c01636eed79abd1ee325501f847476e00530c5073a909c822863`
  - analog_in.kicad_sch: `8cc2bebdf72a35a525b0534aec727b037e10a5f09c78b374b0c89cdb1b86733a` → `8028c338720b60944cfc6ff20bdd098382c6df911d019ebe8c627ce4fe6b838b`
  - board after P-8: `93c515161ab4d3c5b2bdfadc353e98642f2e077fff2d76a93cc9d09b5e630e42`
- **Durable copies:** `boards/sch_work3/*.kicad_sch` and `boards/work3.kicad_pcb`.

## P-9 (iteration 3, 2026-12-17): GND via at (146.05, 121.45): **NOT APPLIED, a via is already there**
- **What is there.** work3, and the real board since at least base2 (2026-12-07), already has a GND via at exactly (146.05, 121.45): size **0.5**, drill 0.3, F.Cu–B.Cu, net 2 "GND", uuid `8fbb6d78-b50e-423f-9449-2ff0daf31bda`.
- **Where it came from.** It is not in git HEAD (2026-11-29), so it was added after the pre-order review of 2026-12-02. That review assumed it was missing.
- **Why I did not add one.** Adding the approved 0.6 via would put a duplicate drill on the same spot (hole-to-hole −0.3 mm). Nothing was changed. Resizing the existing via from 0.5 to 0.6 was not part of the approval, so it is left for the user.
- **Checks on the existing via** (`scripts/via_check.py`; pads as conservative rectangles, nets by name). The GND/Power class clearance is 0.2 mm.

| check | as it is (0.5) | if resized to 0.6 |
|---|---|---|
| SPI1_MOSI B.Cu seg (145.05, 120.75)–(151.05, 120.75) | 0.350 | 0.300 |
| SPI1_SCK F.Cu seg (145.525, 121.925)–(145.9, 122.3) | 0.357 | 0.307 |
| SPI1_SCK F.Cu seg (143.6, 121.9)–(145.5, 121.9) | 0.361 | 0.311 |
| ADS_CS F.Cu (146.8, 120.5)–(146.8, 128.5) | 0.400 | 0.350 |
| nearest drill, hole edge to hole edge: SPI1_MOSI via (145.05, 120.75) | 0.921 | 0.921 |

- **Placement.**
  - Not inside any courtyard.
  - The point lies in the F_GND, B_GND, In1_GND and In2_SPI_GND (GND) fills, so it connects on all 4 layers.
  - It is inside the In2_PWR_3V3 outline but not its fill.
- **Distances.**
  - U1-side layer-change vias: MOSI (145.05, 120.75) is 1.221 mm away, MISO (143.9, 121.3) 2.155 mm.
  - Nearest other GND via: (146.675, 116.3), 5.188 mm.
- **Result.** The board is unchanged by P-9. Via count stays 189, the same as base3.

## P-10 (iteration 3, 2026-12-17): SPI track ends near U1 and the U6.1 stub
Approved by the user on 2026-12-17. Applied to the scratch work3 after P-8 (P-9 was not applied). Geometry only: no net, width or layer changes. The script is `scripts/p10_cleanup.py`. It edits by uuid, asserts the old geometry and walks brackets. The checks are `scripts/p10_check.py` and `scripts/via_check.py`; nets are compared by name.

| part | item (uuid) | before | after |
|---|---|---|---|
| (a) SPI1_SCK | F.Cu seg `69fdc362-cf87-4f63-a10d-7b9c0a93ad2c` | start (145.525, 121.925), end (145.9, 122.3) | **start (145.5, 121.9)**. This is the end of the horizontal seg `da7d2436…` (143.6, 121.9)–(145.5, 121.9), and it lies on the 45° line through (145.9, 122.3). |
| (b) SPI1_MISO | via `d0c2f636-1b12-4ce5-ba16-19887140888d` | at (143.9, 121.3) | **at (143.85, 121.25)**. Moved 0.0707 mm, onto the F.Cu run end and the B.Cu run line. |
| (b) | F.Cu jog `6b60b4bb-3b67-4498-b188-cee1100d1acb` | (143.85, 121.25)–(143.9, 121.3), 0.071 mm | **deleted** |
| (b) | B.Cu jog `13b0e1b7-a120-44cc-9f47-9182a2234225` | (143.9, 121.3)–(143.85, 121.35), 0.071 mm | **deleted** |
| (b) | B.Cu seg `2bafefaf-c58d-4dd0-8906-b8e899f5f84d` | start (143.85, 121.35) | **start (143.85, 121.25)**. It is now one straight run from the via centre to (143.85, 131.25). |
| (c) U6.1 GND | F.Cu stub `f486b900-f6d9-4893-bdcd-d968464ff3ea` | (143.4, 153.25)–(143.863, 153.25) w0.4, entirely inside the pad | **deleted** |
| (c) C38.1 +3V3 | F.Cu stub `b2ec2001-11d5-4c58-9e9b-aefb479304d2` | (150.925, 134.475)–(150.55, 134.475) w0.3 | **kept** |

- **(b) The via move is 0.0707 mm**, a hair over the stated 0.07. It is the only way to remove both jogs without moving the 9.9 mm B.Cu run or the F.Cu run.
- **(c) Why the C38.1 stub stays.** Another track ends on it: the 45° seg `0baba995…` (151.4, 134.95)–(150.925, 134.475) ends at the stub's end point. That fails the "only if nothing else ends on them" condition. The diagonal end is 0.1 mm inside the pad, so deleting the stub would be electrically harmless, but that was not approved.
- **(c) U6.1 after the stub is deleted.** No other track or via ends on the stub, and the stub was inside the pad, so connectivity is unchanged. U6.1 connects through the F_GND pour. I estimated the post-P-6 thermal spokes from the current fill: a spoke is OK if fill spans ±0.2 mm at pad edge + 0.45 to 0.6 mm.
  - **−y: yes.**
  - **+x: yes, but marginal.** It is the strip between U6.1 and U6.5, about 0.3 mm wide after the 0.4 gap. Fill is lost by +0.8 mm.
  - **−x and +y: no.**
  - **Estimate: 2 spokes**, which meets the minimum, so the stub was deleted. Confirm in the GUI DRC after refill.
- **Checks:**
  - **Dangling ends** (endpoint not on a same-net track end, via centre or same-net pad on that layer):
    - SPI1_SCK 2 → **0**.
    - SPI1_MISO 0 → 0.
    - Unchanged and pre-existing: SPI1_MOSI 1 → 1, at (147.5, 120.75) B.Cu, a mid-segment overlap junction. GND 2 → 2, at (124.3, 142.0) and (153.6, 133.4) F.Cu.
  - **Clearances of the changed copper** (edge to edge, mm):
    - SCK 45° seg: 0.357 to the GND via (146.05, 121.45), 0.559 to C4.1 (+3V3), 0.700 to ADS_CS.
    - MISO B.Cu run: 0.400 to the +3V3 B.Cu seg (need 0.2), 0.495 to R15.1.
    - Moved MISO via: 0.233 to the SPI1_MOSI F.Cu segs (need 0.1), 0.250 to the +3V3 B.Cu x=144.45 seg (need 0.2; it was 0.200 before the move), 0.282 to U1.21/U1.23. Hole to hole is 1.000.
    - For reference, the unchanged SCK horizontal seg is 0.150 from U1.20 (no-connect, Default 0.15). The pad is modelled as a rectangle, so this is conservative, and it is the same as in base3.
  - **P-9 via re-check** (146.05, 121.45, as it is, 0.5): 0.350 / 0.357 / 0.361 / 0.400 mm. Unchanged.
  - **Counts, base3 → work3:** segment 630 → **627** (−3, as expected). Unchanged: via 189, footprint 156, zone 20, arc 0, gr_* the same, filled_polygon 105. title_block 0 → 1. Bracket balance is 0.
  - **diff base3 → work3** contains only:
    - P-6: 2 connect_pads lines.
    - P-7: 2 Reference at lines.
    - P-8: 3-line title_block.
    - P-10: 2 seg starts, 1 via at, 1 seg start, and 3 deleted segment blocks.
- **work3 board sha256 (final, after P-10):** `729d769787e1b98355005485254afc71e062eb8c1152872cbc05d667a7bb598c`. Saved to `boards/work3.kicad_pcb`.

## P-6b (iteration 3, 2026-12-17): replaces P-6. Top pours stay solid; thermal only on the hand-soldered parts
The user approved this on 2026-12-17 after the Verifier's iteration-3 finding: P-6 would cut off U1.18 + C4.2 and starve 5 pads. Applied to work3, on top of P-7, P-8 and P-10. The script is `scripts/p6b.py IN OUT [REF.PAD ...]` (bracket walking, asserted context).

1. **P-6 reverted.** F_GND and F_GND_PRI are back to `(connect_pads yes`, byte-identical to base3. The base3 → work3 diff no longer shows any connect_pads line.
2. **Footprint-level `(zone_connect 1)`** (thermal) was added to the F.Cu parts U3, U2, U6, Y1, U7, J1, J2, J3, J4 and J5.
   - It is inserted on the line before `(attr ...)`. That is where KiCad 9 writes it, and it matches the existing JP1 footprint in this board.
   - **Skipped (B.Cu): U10, U11, U12.**
   - None of the targets had a footprint- or pad-level zone_connect before. The only existing ones are JP1 (footprint 1, pads 1/2 = 2), which are untouched.
3. **Spoke estimate.**
   - Method: the Verifier's iter3 scripts, copied to `scripts/p6b/`. The only patch: a pad with no zone_connect of its own and no footprint-level one inherits the zone's solid mode, and the zone-mode assert expects solid. Model: base3 fresh fill, gap 0.4, spoke 0.4, min_thickness 0.2, c3b_local at 0.005 mm, then c3_spokes (anchoring and manual tracks).
   - Outputs: `analysis/p6b/` (`*_cand0` without overrides, `*_final` with them).
   - The candidate without overrides had these pads below 2:

| pad | estimate (zone spokes + manual tracks) | action |
|---|---|---|
| **U3.51** GND | 0 (1 spoke to an isolated island, 0 manual) | **pad `(zone_connect 2)` solid** |
| **Y1.4** GND | 1 (1 manual track; the spoke goes to an island) | **pad `(zone_connect 2)` solid** |
| U7.4 GND (THT) | 0. The base3 solid F_GND fill does not reach the pad: nearest fill 0.77 mm, no contact. | **no override**, see below |
| U7.2 GND_PRI (THT) | 0. Same: nearest F_GND_PRI fill 0.77 mm, no contact. | **no override**, see below |

- **Why U7 has no override.** U7.2 and U7.4 have no top-pour contact in base3 either (solid), so a solid override changes nothing on F.Cu. On a THT pad it would only turn the In1/In2/B.Cu connections from thermal to solid, which is the opposite of the hand-solder intent. Not applied; the coordinator or user can decide.
- **Pad-level override position.** `(zone_connect 2)` sits after `(pintype ...)` and before `(uuid ...)`, as in JP1's pads.
- **Final estimate (with the 2 overrides):**
  - F_GND: 22 thermal pads, totals {0: 1 (U7.4, no fill contact), 2: 6, 3: 1, ≥4: 14}.
  - F_GND_PRI: 9 thermal pads, totals {0: 1 (U7.2, no fill contact), 2: 4, 4: 4}.
- **Pads at exactly 2:**
  - U3.31, U3.41 and U3.49: 1 narrow spoke (0.21–0.30) + 1 manual track. Marginal.
  - U6.1 and Y1.2: 2 full 0.4 spokes.
  - J5.2: 2 anchored spokes, plus 2 to islands.
  - J1.A1, A12, B1 and B12: 1 spoke + 1 manual track.
- **Pads that P-6 broke are solid again:** U1.18 and C4.2 (no zone_connect), and C3.2, C8.2, C14.2 and U9.15 (not hand-soldered).
- **Inner and bottom layers.** All inner and bottom zones are already thermal (`connect_pads` default), so footprint-level thermal changes nothing there for the THT pads (J2–J5, U7, J1 S1). The 2 solid overrides are SMD (F.Cu only), so no inner-layer connection differs.
4. **Checks:**
   - Bracket balance is 0.
   - Counts, base3 → work3: footprint 156, zone 20, via 189, arc 0, gr_* and filled_polygon 105 are unchanged. segment 630 → 627 (P-10) and title_block 0 → 1 (P-8).
   - `(zone_connect` count 3 → 15 (+10 footprint, +2 pad). `connect_pads yes` count 2 = 2.
   - The diff now shows only P-6b (10 + 2 zone_connect lines), P-7, P-8, P-10 and P-12.
   - **Load test.** `kicad-cli pcb drc` and `pcb export gerbers` (27 files) on a scratch copy load the file with no parse complaints. This was a load test only, not a verdict.
   - **work3 sha256 after P-6b (before P-12):** `ac5c489ed040994764d654016f6a4c86c18d82d17e936879aafcee2cd532da41`.

## P-12 (iteration 3, 2026-12-17): U6 and U2 Value strings
Approved by the user on 2026-12-17. The script is `scripts/p12_values.py`. It walks brackets over the top-level `(symbol` instances (lib_symbols untouched) and `(footprint` blocks, and edits only the Value string.

| ref | sheet `power.kicad_sch` | board footprint |
|---|---|---|
| U6 | Value `TPS72325DBVT` → `TPS72325DBVRM3` (line 6834) | the same (line 11982) |
| U2 | Value `TPS60403DBV` → `TPS60403DBVR` (line 8560) | the same (line 18133) |

- **The cached lib_symbols entry is kept.** The `Value "TPS60403DBV"` at power.kicad_sch line 1424 belongs to the lib symbol, not the instance, and was left as is.
- **U2 properties, read only, from the exact instance block:**
  - Reference U2, Value (now TPS60403DBVR), Footprint Package_TO_SOT_SMD:SOT-23-5, Datasheet ti.com tps60401.pdf.
  - Description "Unregulated 60-mA Charge Pump…".
  - BOM Comments "Not stocked at LCSC: buy at DigiKey, consign to JLC or hand-solder".
  - Manufacturer Texas Instruments, MPN TPS60403DBVR.
  - **U2 has no LCSC property.** The board footprint carries the same set, also without LCSC.
  - The C404746 that the rough read found belongs to the neighbouring blocks L4 (lines 8285–8379) and L3 (8646–8740), and also L1 and L2: the 3.3 µH inductors.
- **Fab scripts, read only, nothing run:**
  - `hardware/fab/jlc_bom_cpl.py` reads the netlist `value` into both the JLC BOM grouping and the hand-solder CSV (`Value` column). U2, U6 and Y1 are in `NOT_AT_LCSC`, so they only appear in `EEG_HAND_SOLDER.csv`.
  - That CSV currently says `U2,…,TPS60403DBV,…,TPS60403DBVR` and `U6,…,TPS72325DBVT,…,TPS72325DBVRM3`. It will show the new values once fab files are regenerated.
  - `EEG_JLC_BOM.csv` has no U2 or U6.
- **Checks:**
  - Bracket balance is 0 in both files.
  - The diff adds only the 2 sheet Value strings and the 2 board Value strings.
  - The netlist (scratch base3 vs work3) differs only in date, source, uri, 5 × rev "A" (P-8) and the 2 `(value ...)` lines.
  - `kicad-cli pcb drc --schematic-parity` on a scratch copy gives **0 parity issues** and 0 unconnected.
- **Final sha256 (old real → new scratch work3):**
  - EEG_Kicad_Project.kicad_pcb: `9c2978c6d2880e8cba9ae84f261ddc3b6dbff4ba7b138eead3fc14ceb9f400f0` → `1ba26126317fa39207fb8f127fa7e1570ab75e45e06522e4771fc3086145bbee`
  - power.kicad_sch: `b1cf783af4d2a266041fd68146547a0f8381e1601a09c9235a269a2f0ae5a3c5` → `7145f010b2b0a553c8cea153bfe025b9a8612c2683f4be93928cd1e437beccd8`
  - The other 4 sheets are unchanged since P-8 (see the P-8 hashes).
  - Saved to `boards/work3.kicad_pcb` and `boards/sch_work3/power.kicad_sch`.
