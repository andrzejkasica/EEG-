# Verify: stitching cycle, iteration 1 (2026-12-07, independent Verifier)

I wrote my own scripts in `<scratch>/verify/` (`<scratch>` = `/tmp/claude-1000/-home-andrzej-Documents-Repos-EEG-/034ceff0-3cc3-4cdf-8d57-8531ba8a1c77/scratchpad`). I did not reuse the Fixer's code.
- `vsexp.py`: tokenizer/parser, bracket balance and bracket-walk block finder. Board model with footprint transforms, pad shapes, courtyards, Edge.Cuts and fills.
- `vraster.py`: exact even-odd scanline raster, disc erosion and run-length component labelling. numpy only, no scipy.
- `c1_diff.py`, `c2_legal.py`, `c3_in2.py`, `c4_metric.py`, `c4b_regions.py`, `c5_drc.py`, `c5b_spokes.py`, `c6_silk_gerber.py` (+ JSON outputs next to them).
- I ran kicad-cli 9.0.9 only on fresh copies: `verify/drc/` (work) and `verify/drc_base/` (base). I also exported the silk gerbers into `verify/silk/`.
- Real board sha256 is still `0b0fac498fe581f3011c7c90dd56e1aeff3d4dcdaa675a577b7499355fa03877` at the end. Its mtimes (2026-12-02) are unchanged.

Zone fills are stale: the file was not refilled. Every fill-based check therefore uses the fills as saved.

## Summary

| # | Check | Verdict |
|---|---|---|
| 1 | Diff base→work (by geometry + net name) | **PASS** |
| 2 | P-1 legality of 48 new vias (plan rules 1–6 + edge + SMD) | **PASS**, with 10 values exactly at a limit (see 2b). 0 real violations. |
| 3 | In2 power-plane integrity | **PASS**: no plane split and no new neck under 1 mm. The thinnest web left beside a new hole is 0.455 mm. |
| 4 | Stitching metric (S-1 goal) | **PASS**: matches FIX_LOG to within 0.1 mm |
| 5 | kicad-cli DRC | **No REGRESSION from real copper**: 64 new items = 60 stale-fill artefacts + 4 starved_thermal (stale-fill counting artefact, see 5b) |
| 6 | Renders + silk | Renders look clean. **NEW finding:** 9 vias sit on F.SilkS text (tented, so no DRC hit). Cosmetic, but includes the J4 and patient-safety legends. |
| P-2 | Finger keep-outs | Not applied. I agree with deferring. My grid does not reproduce the north-edge strip as a region > 6 mm. |
| P-3 | Outer pours → thermal reliefs | **PASS** structurally. Post-refill spoke estimate: the 4 flagged pads are probably OK. C4.2 and U3.33 may become starved after refill. |

## 1. Diff (c1_diff.py)

- Bracket balance: base (0, min 0), work (0, min 0). The whole file parses.
- Net tables: 128 nets in each, and code→name is identical.
- Top-level counts are unchanged except vias: footprint 156→156, zone 20→20, segment 630→630, arc 0→0, via 141→189.
- The canonical item multiset (net codes replaced by names) differs only in:
  - 48 added `via` blocks;
  - 4 zones changed (F_GND, F_GND_PRI, B_GND, B_GND_PRI). In each, `(connect_pads yes (clearance 0.25))` became `(connect_pads (clearance 0.25))`. With connect_pads removed, the rest of each zone, fills included, is byte-identical after canonicalising.
- All 141 base vias are present and unchanged. Keep-out zones: 7 → 7. No P-2 rule areas were added.
- New vias:
  - 33 GND, all with x ≥ 124.1; 15 GND_PRI, all with x ≤ 117.9.
  - All are size 0.6, drill 0.3, layers "F.Cu" "B.Cu", with no extra fields.
  - All uuids are unique: 3743 uuids in the file, 0 duplicates, and none clashes with base.

## 2. Legality per new via (c2_legal.py, exact geometry, no raster)

### 2a. Minimum margins over all 48 vias

| Rule | Requirement | Worst value | Where |
|---|---|---|---|
| R1 | disc inside same-net fill on F, In1, B | +0.10 mm margin | (144.75, 111.75) F.Cu |
| R2 | In2: GND disc inside GND fill, or ≥ 1.0 mm inside a power fill | GND fill: +0.045 mm. Power fill: 0.999 mm (see 2b) | (165.50, 136.00) and (165.50, 122.50) are in the In2 GND fill |
| R3 | rule areas | via edge ≥ 0.85 mm outside | — |
| R4 | via c-c ≥ 1.2 | 1.915 mm | (172.00, 129.50) |
| R4 | THT pad edge ≥ 1.0 (from via centre) | 1.563 mm | (178.75, 146.00) – J4.20 |
| R4 | hole-to-hole | 1.763 mm | — |
| R5 | courtyard: via edge ≥ 0.2 mm (centre ≥ 0.5) | centre 0.52 mm | (178.75, 146.00) – J4 F.CrtYd |
| R6 | B.Cu track centreline ≥ 1.0 where In2 is power | 1.000 mm | (140.75, 112.25) – /STM32/PA0_WKUP, In2 +3V3 |
| Edge | copper-to-Edge.Cuts ≥ 0.5 | 0.95 mm | north/east/south perimeter vias |
| SMD | no overlap; gap to SMD pad copper | 0.41 mm (no overlap) | (172.00, 129.50) – R28.2 (/ANALOG_IN/CH4) |

### 2b. Values exactly at a limit (not counted as violations)

- **R2, 9 vias: 0.999 mm vs 1.0 mm.** The 1 µm gap is rounding from the Fixer's 0.05 mm raster.
  - Vias: GND (125.15, 101.50) in +3V3; GND_PRI (116.65, 101.50), (111.45, 101.50), (101.50, 111.80), (101.50, 117.00), (101.50, 122.20), (101.50, 137.80), (101.50, 143.00), (101.50, 148.20) in +5V_PRI.
  - In every case the nearest fill boundary is the board-edge pull-back, so the remaining 0.455 mm web is a dead-end edge strip, not a current neck (check 3).
- **R6: (140.75, 112.25) is 1.000 mm from the B.Cu PA0_WKUP centreline.** That track's return runs on In2 +3V3. The hole edge sits 0.45 mm from the track centreline.

### 2c. Full per-via table

The full table is in `verify/c2_rows.json`. Columns: R1 margins on F/In1/B, In2 fill and its distance to edge, nearest via, THT, courtyard, B track, edge and SMD.

## 3. In2 power-plane integrity (c3_in2.py)

Method:
- Raster the In2 fill at 0.05 mm, sampled exactly at pixel centres.
- Subtract an r = 0.55 mm disc (0.6/2 + 0.25) for every other-net via: old vias only, then old + new.
- Count 4-connected components, ignoring specks under 0.05 mm².
- Repeat after a disc erosion of r = 0.5 mm, so any neck under 1 mm disappears.
- Sanity check: subtracting the old-via holes removes 0.00 mm² from every stale fill, so my holes line up with the antipads already in the file.

| In2 zone (net) | fill mm² | new vias cutting | hole area | components old → new | eroded (1 mm neck) comps old → new | min web beside a new hole |
|---|---|---|---|---|---|---|
| In2_PWR_3V3 (+3V3) | 762.3 | 4 | 3.84 mm² | 1 → 1 | 1 → 1 | 0.455 (125.15, 101.50, edge strip) |
| In2_PWR_5V (+5V) | 649.3 | 5 | 4.80 | 1 → 1 | 1 → 1 | 0.505 (all 5 on the south edge strip, y 158.45) |
| In2_PWR_N2V5 (−2V5) | 454.7 | 6 | 5.76 | 1 → 1 | 1 → 1 | 0.455 at (163.75, 115.50) and (153.25, 115.50), interior fill edge; 0.705 at (162.50, 141.75) |
| In2_5V_PRI (+5V_PRI) | 896.0 | 15 | 14.40 | 1 → 1 | 1 → 1 | 0.455 (8 west/north edge vias), 0.505 (2 south) |

Result:
- No power net splits, and no neck under 1 mm is created.
- All webs stay above the zone min_thickness of 0.2, so the refill keeps them.
- The two −2V5 vias at y 115.5 each leave a 0.455 mm web to the −2V5 fill edge, but erosion shows the plane stays connected without that web.

## 4. Stitching metric (c4_metric.py, c4b_regions.py)

Method: fill sampled on the 0.25 mm lattice; distance to the nearest same-net via centre or THT pad centre.

| Pour | stitch pts | median | p90 | max | % > 6 mm | FIX_LOG (after) |
|---|---|---|---|---|---|---|
| F_GND | 75 → 108 | 3.62 → 2.47 | 8.94 → 4.54 | 16.57 → 7.29 | 26.5 → 0.3 | 2.5 / 4.6 / 7.3 / 0.3 ✔ |
| B_GND | 75 → 108 | 3.58 → 2.55 | 8.69 → 4.50 | 16.57 → 7.29 | 25.4 → 0.4 | 2.6 / 4.5 / 7.3 / 0.4 ✔ |
| F_GND_PRI | 16 → 31 | 5.63 → 2.61 | 13.74 → 4.53 | 20.99 → 6.18 | 47.6 → 0.2 | 2.6 / 4.5 / 6.2 / 0.2 ✔ |
| B_GND_PRI | 16 → 31 | 5.08 → 2.60 | 13.34 → 4.51 | 20.99 → 6.18 | 44.1 → 0.2 | 2.6 / 4.5 / 6.2 / 0.2 ✔ |

Remaining > 6 mm regions (work):
- **Under U3** is the only real one: F_GND 6.44 mm² (x 159.5–162, y 128.25–132), B_GND 8.50 mm² (x 161.75–166, y 128.5–131), max 7.29 mm.
- B_GND barrier edge: 0.69 mm² at (124.25–125, 148–149), max 6.34 mm.
- Everything else is ≤ 0.44 mm² at ≤ 6.18 mm: the GND_PRI barrier edge at x 117.75, and single-sample specks.
- The Fixer's P-2 north-strip candidate above J3 (x 131.25–131.5, y 100.5) does **not** show up at my sampling. It sits at the 6.0–6.1 mm noise level.

## 5. DRC (kicad-cli 9.0.9 `pcb drc --format json --schematic-parity --severity-all`, stale fills)

Base copy: 6 items, all warnings: 5 lib_footprint_mismatch and 1 silk_edge_clearance. 0 unconnected, 0 parity.
Work copy: 70 items. 0 unconnected, 0 parity. My work report is identical, item for item, to the Fixer's `analysis/work_drc.json`.

| New in work | count | classification |
|---|---|---|
| clearance (error) | 30 | **stale-fill artefact**. Each one pairs a new via with an old In2 power fill: In2_5V_PRI 15, In2_PWR_N2V5 6, In2_PWR_5V 5, In2_PWR_3V3 4. |
| hole_clearance (error) | 30 | **stale-fill artefact**, same 30 pairs |
| starved_thermal (error) | 4 | **artefact of the stale solid fill** (see 5b). Pads: R17.2 B.Cu (150.20, 122.50), C39.2 B.Cu (154.63, 132.90), C71.2 F.Cu (170.95, 139.59), C72.2 F.Cu (170.95, 142.13); all GND, "min 2, actual 1". |
| real | **0** | |

- The 30 flagged vias are exactly the set that c2 found inside an In2 power fill, and each is flagged exactly twice.
- No item involves a track, pad, courtyard, rule area, the isolation barrier or another via.

### 5b. starved_thermal: what the stale DRC can and cannot tell

KiCad counts spokes from where the pad outline crosses the zone-fill outline. The saved fill was made with solid connection:
- A pad fully inside that fill gives 0 crossings, and DRC skips it as "not connected".
- A pad on the fill edge gives 1 "spoke".
- So the 4 reports only say that these pads sit on the edge of the old solid fill. They do not predict the refill.

I estimated the real post-refill spokes with `c5b_spokes.py`. Assumptions: gap 0.4, spoke 0.4, orthogonal spokes. A spoke survives if fill copper spans the full spoke width at pad edge + 0.5 mm. Tracks whose far end lies in the fill are counted as manual spokes, as KiCad does. This covers 102 GND/GND_PRI SMD pads on the outer pours.

| Pad | est. spokes (+ manual) | verdict |
|---|---|---|
| C71.2, C72.2 | 3 | probably OK after refill |
| R17.2, C39.2 | 2 | probably OK, exactly at the minimum of 2 |
| U6.1 | 3 + track | OK |
| **C4.2** (144.70, 123.58) | 1 + 0 | **may be starved after refill** (track ends inside the gap) |
| **U3.33** (152.34, 126.25) | 1 + 0 | **may be starved after refill** |
| U3.31, U3.51 | 0 (track only) | not reported by DRC. Track-only connection, the same as with solid connect. |
| other 95 pads | ≥ 2 | OK |

These are estimates; only a refill plus DRC in the GUI settles them.

Design note: P-3 also moves the GND pins of U3 (ADS1299) and U1 onto thermal reliefs, not only the hand-soldered bottom parts named in S-3.

## 6. Renders and silk (after_F.png, after_B.png, gerber-based check)

Renders:
- The new (orange) vias sit in open pour on both sides.
- None is on a pad, inside a connector row (J2/J3/J5 north, J4 east), in a mounting-hole keep-out or in the barrier.
- The east-edge vias at x 178.75 lie between J4 and the board edge (courtyard margin ≥ 0.52 mm centre).

Silk: I plotted F/B.SilkS with kicad-cli on the scratch copy and tested each via's 0.6 mm disc against the actual strokes. **9 GND vias overlap F.SilkS text.** Vias are tented on both sides (`tenting front back`), so there is no DRC hit and no exposed copper. The risk is legibility only.

| via | text overlapped (overlap depth) |
|---|---|
| (168.00, 111.75) | "J4: 1,3..15 CH1..CH8" (0.04) |
| (170.25, 112.75) | "J4: 1,3..15 CH1..CH8" (0.17) |
| (178.75, 114.60) | "17 REF  19 BIAS" (0.14) |
| (144.75, 111.75) | "WITH ELECTRODES ATTACHED" (0.17) |
| (140.75, 112.25) | "WITH ELECTRODES ATTACHED" (0.03) |
| (125.15, 101.50) | J3 refdes (0.22) |
| (159.25, 105.50) | J5 refdes (0.19) |
| (162.75, 122.50) | C41 refdes (0.15) |
| (162.75, 137.25) | R34 refdes (0.28) |

(156.75, 112.00) also clears the C47 refdes by only 0.03 mm.

## Open decisions for the user

1. **Silk overlap (new).** Choose one: accept it (vias are tented), or nudge the 9 vias about 0.5 mm off the text. The J4 legend and the "WITH ELECTRODES ATTACHED" safety text are the ones that matter.
2. **P-3 thermals:**
   - Confirm after refill whether C4.2 and U3.33 (estimate: 1 spoke) and R17.2 and C39.2 (estimate: exactly 2) pass.
   - Decide whether U3 and U1 should keep solid GND connection through a per-footprint zone-connection override.
3. **P-2.** No action needed in my view. The only residual is the wide pour under U3 (max 7.3 mm), where no legal spot exists.
4. **Before applying to the real board:**
   - Refill (B) and run DRC in the GUI. The 60 clearance/hole_clearance items must disappear.
   - Re-check the 0.455 mm In2 webs. They are expected to stay, being ≥ the 0.2 mm min_thickness.

---

# Iteration 2 — base2 vs work2 (2026-12-07, independent Verifier)

Scripts: copies of the iteration-1 scripts in `<scratch>/verify/it2/`. Only the input paths changed (base2 and work2).
I ran kicad-cli only on fresh scratch copies: `it2/drc` (work2), `it2/drc_base` (base2) and `it2/silk` (silk gerbers of work2).

Hashes:

| Board | sha256 | Status |
|---|---|---|
| base2 | `881cb444d6b1c1bb251c4392825386bbf17ee57aa4ec963fab1c4040523331da` | as expected |
| real board | `881cb444…331da` | still equal to base2, **not written** |
| **work2** | `b605e653be2272fdced2cc2c894560e2832d729841f49f16a7a7254786967cd0` | **as expected** |

The old base differs from base2 in one line only: the C30 Reference, `(at 0.8 -1.335 0)` → `(at 0.8 -1.2 0)`.

## Summary

| # | Check | Verdict |
|---|---|---|
| 1 | Diff base2→work2 by net name | **PASS** |
| 2 | P-1 rules 1–6 + edge + SMD, 48 vias | **PASS**: 0 real violations. The 10 at-limit values are the same ones as in iteration 1. |
| 3 | In2 power-plane integrity | **PASS** |
| 4 | Stitching stats | **PASS**: matches FIX_LOG iteration 2 |
| 5 | Silk overlap (plotted silk) | **Confirmed**: exactly 2 vias overlap, as the Fixer said |
| 6 | DRC classification | **PASS**: 30 + 30 stale-fill, 2 starved_thermal (stale artefact), 0 real |
| 7 | Bottom-pad spoke estimate | **PASS (estimate)**: every bottom pad gets ≥ 2. Six are exactly at 2. |

## 1. Diff

- Brackets balance (0/0). Net tables are identical by code and name (128).
- Counts: footprint 156, zone 20, segment 630 and arc 0, all unchanged; via 141 → 189.
- The only differences:
  - 48 added vias: 33 GND with x ≥ 124.1 and 15 GND_PRI with x ≤ 117.9. All 0.6/0.3 F.Cu–B.Cu, no extra fields.
  - **B_GND and B_GND_PRI only**: `(connect_pads yes (clearance 0.25))` → `(connect_pads (clearance 0.25))`. The rest of both zones is identical.
- **F_GND and F_GND_PRI are still `connect_pads yes` (solid)** and unchanged.
- All 141 base vias are unchanged. Keep-outs: 7 → 7, so no P-2 areas. uuids: 3743, 0 duplicates, none clashes with base2.

## 2. Legality (exact geometry)

| Rule | Worst value | Where |
|---|---|---|
| R1 disc inside same-net fill on F/In1/B | +0.10 mm | (145.70, 112.55) F; (179.10, 114.60) on all three layers |
| R2 In2 GND-fill disc margin | +0.045 mm | (165.50, 136.00), (165.50, 122.50) — unchanged |
| R2 power fill ≥ 1.0 mm | 0.999 mm | same 9 edge vias as iteration 1, none moved (rounding, board-edge pull-back) |
| R3 rule areas | ≥ 0.85 mm | |
| R4 via c-c | 1.965 mm | |
| R4 THT pad edge | 1.563 mm | (178.75, 146.00) J4.20 |
| R5 courtyard (centre ≥ 0.5) | 0.52 mm | (178.75, 146.00) J4 |
| R6 B.Cu track over In2 power | 1.000 mm (at limit) | (140.75, 112.55), PA0_WKUP |
| Board edge (copper) | **0.60 mm** (≥ 0.5) | (179.10, 114.60), the moved via |
| SMD pad gap | 0.39 mm | (171.95, 129.50) C67.2, same net GND |

Moved vias, checked at their new positions: (179.10, 114.60), (140.60, 158.45), (135.60, 158.25), (156.50, 112.00), (168.35, 111.75), (163.25, 122.50), (159.25, 106.45), (154.30, 139.75), (145.70, 112.55), (171.95, 129.50), (140.75, 112.55), (171.15, 111.75). All pass.

## 3. In2 integrity

| In2 zone | vias cutting | components old→new | 1 mm-neck (eroded) comps | min web |
|---|---|---|---|---|
| +3V3 | 4 | 1→1 | 1→1 | 0.455 (125.15, 101.50, edge strip) |
| +5V | 5 | 1→1 | 1→1 | 0.505 (south edge strip) |
| −2V5 | 6 | 1→1 | 1→1 | 0.455 at (163.75, 115.50) and (153.25, 115.50), unchanged |
| +5V_PRI | 15 | 1→1 | 1→1 | 0.455 (W/N edge strip) |

## 4. Stitching (0.25 mm lattice)

| Pour | median | p90 | max | % > 6 mm |
|---|---|---|---|---|
| F_GND | 3.62 → 2.46 | 8.94 → 4.56 | 16.57 → 7.29 | 26.5 → 0.4 |
| B_GND | 3.58 → 2.55 | 8.69 → 4.51 | 16.57 → 7.29 | 25.4 → 0.4 |
| F_GND_PRI | 5.63 → 2.61 | 13.74 → 4.53 | 20.99 → 6.18 | 47.6 → 0.2 |
| B_GND_PRI | 5.08 → 2.60 | 13.34 → 4.51 | 20.99 → 6.18 | 44.1 → 0.2 |

Residuals:
- Under U3: 6.6 mm² on F and 8.2 mm² on B, max 7.29 mm.
- New small residual from the J5 move (159.25, 105.50 → 106.45): north edge x 161.25–162.25, y 100.75–101, 0.44 mm², max 6.33 mm.
- B_GND barrier edge: 0.69 mm². Everything else ≤ 0.5 mm² at ≤ 6.2 mm.

## 5. Silk (kicad-cli plot of work2 F/B.SilkS, raw strokes)

Exactly **2** vias overlap silk, both tented:
- **(162.75, 137.25)** on the R34 refdes, overlap depth 0.28 mm.
- **(125.15, 101.50)** on the J3 refdes, 0.22 mm.

No other via comes within 0.1 mm of silk. The Fixer's claim is confirmed.

## 6. DRC (kicad-cli 9.0.9, `--schematic-parity --severity-all`)

base2: 6 warnings (5 lib_footprint_mismatch, 1 silk_edge_clearance). work2: 68 items. 0 unconnected, 0 parity. My report is identical to the Fixer's `analysis/work2_drc.json`.

| New in work2 | count | class |
|---|---|---|
| clearance | 30 | stale fill: In2_5V_PRI 15, N2V5 6, 5V 5, 3V3 4 |
| hole_clearance | 30 | stale fill, same pairs |
| starved_thermal | 2 | R17.2 (150.20, 122.50), C39.2 (154.63, 132.90), B.Cu. Stale-fill counting artefact (see §5b of iteration 1). |
| real | **0** | |

The 30 flagged vias are exactly the set that sits in an In2 power fill, two items each. C71 and C72 are gone because the top pours are solid again.

## 7. Bottom thermal spokes after refill (estimate, c5b_spokes.py, B.Cu only)

17 GND SMD pads on B_GND; no GND_PRI SMD pads on B.Cu.

| spokes (+ track) | pads |
|---|---|
| 2, no track | C39.2, R11.2 (148.55, 134.80), R17.2, R40.2 (142.30, 123.00): **exactly at the minimum** |
| 1 + 1 track | U10.3 (173.25, 124.15), U11.3 (173.25, 134.31) = 2 |
| ≥ 3 | C31.2, C32.2, C33.1, C34.1, R9.2, R10.2, R14.2, R16.2, R38.2, R39.2, U12.3 |

No bottom pad is estimated below 2. Top-side C4.2 and U3.33 are no longer a concern, since the top is solid again.

## Open decisions for the user

1. The 2 silk overlaps (both tented). Options:
   - move the R34 and J3 refdes text;
   - delete the via. Losing (162.75, 137.25) costs about 2.8 mm² of coverage. Losing (125.15, 101.50) removes the NW perimeter corner via of the secondary pour.
   - accept them as they are.
2. P-5 is blocked by permission. The user must copy work2 over the real board, using the sha-guarded command in FIX_LOG. Then:
   - refill (B), save and run DRC in the GUI;
   - the 60 In2 items must disappear;
   - check R17.2, C39.2, R11.2, R40.2, U10.3 and U11.3, which are estimated at exactly 2 spokes.

---

## Iteration 3 (2026-12-17)

Independent Verifier, fresh context. I wrote my own scripts and reused none of the Fixer's code or numbers. Copies are in `analysis/iter3/scripts/`:
- `vlib.py`: parser, board model, exact raster and labelling.
- `gerber.py`: RS-274X reader.
- `c1_diff.py`, `c3_spokes.py`, `c3b_local.py`, `c3c_exact.py`, `c4_silk.py`, `c5_p10.py`, `svgcrop.py`.

Scratch: `/tmp/claude-1000/s/330956248707/scratchpad/verify3/`, with full project copies `base3/` and `work3/` (pcb, pro, dru, 5 sheets, sym lib, sym-lib-table). kicad-cli 9.0.9 ran only there. Nothing under `hardware/` was written.

| file | sha256 | status |
|---|---|---|
| real board | `9c2978c6…f400f0` | = base3 (checked at start and end) |
| `boards/base3.kicad_pcb` | `9c2978c6…f400f0` | as expected |
| `boards/work3.kicad_pcb` | `729d7697…a598c` | as expected |
| `boards/sch_work3/*.kicad_sch` | `6e40a0ff…`, `1119b74e…`, `5a8d6606…`, `4985dee7…`, `8028c338…` | match FIX_LOG P-8 |

### Summary

| Fix | Verdict | One line |
|---|---|---|
| Diff | **PASS** | Only the approved edits (see 1) |
| P-6 top pours thermal | **REGRESSION (predicted, post-refill)** | U1.18 + C4.2 lose their only GND path. 5 more pads will report starved_thermal. |
| P-7 R34/J3 labels | **PASS** | Via 0.201 / 0.230 mm, other silk ≥ 0.45, mask ≥ 1.05, no other silk change |
| P-8 rev "A" | **PASS** | Board + 5 sheets + all 26 gerbers + gbrjob |
| P-9 GND via | **PASS (no change needed)** | Via 0.5/0.3 GND at (146.05, 121.45) exists and sits in all 4 GND fills |
| P-10 SPI ends / U6.1 stub | **PASS** | SCK dangling 2 → 0, MISO jogs gone, clearances ≥ netclass, U6.1 still connected by 2 spokes |

### 1. Diff base3 → work3, by net name (`c1_diff.txt`)

- **Brackets:** balance 0/0 (min 0) in both files.
- **Nets:** 128 in each, same names.
- **Counts:**
  - segment 630 → 627 and title_block 0 → 1. uuids 3743 → 3740, which matches the 3 deleted segments.
  - Unchanged: footprint 156, zone 20, via 189, arc 0, gr_line 53, gr_arc 2, gr_rect 1, gr_text 14, filled_polygon 105.
- **Items that differ.** I compared uuid-keyed canonical items with net codes replaced by names. These are the only differences:
  - P-6: zones `F_GND` and `F_GND_PRI`, `connect_pads yes` → `connect_pads` (thermal, gap 0.4, bridge 0.4, min_thickness 0.2). Nothing else changed in those zones. All 13 copper zones are now thermal.
  - P-7: J3 Reference `(at 0.8 -2.64 0)` → `(at 0.35 -2.64 0)` and R34 `(at 2.64 0 0)` → `(at 3.54 0 0)`. Layer F.SilkS; nothing else in either footprint changed.
  - P-8: `(title_block (rev "A"))` added after `(paper "A4")`.
  - P-10:
    - SPI1_SCK seg `69fdc362` start (145.525, 121.925) → (145.5, 121.9).
    - SPI1_MISO via `d0c2f636` (143.9, 121.3) → (143.85, 121.25).
    - SPI1_MISO B.Cu seg `2bafefaf` start (143.85, 121.35) → (143.85, 121.25).
    - Removed: SPI1_MISO F.Cu `6b60b4bb` (0.0707 mm), SPI1_MISO B.Cu `13b0e1b7` (0.0707 mm), and GND F.Cu `f486b900` (143.4, 153.25)–(143.863, 153.25), the U6.1 stub.
- **Sheets:** `sch_work3` vs the current real sheets: each of the 5 differs only by the inserted 3-line `title_block (rev "A")`.
  - Netlist export differs only in date, source, `(rev "A")` and uri.
  - ERC: 1 warning (multiple_net_names) on both base3 and work3.

### 2. DRC (kicad-cli 9.0.9, `--schematic-parity --severity-all`, json): `drc_base3.json`, `drc_work3.json`

| type | base3 | work3 | new | classification |
|---|---|---|---|---|
| lib_footprint_mismatch (warn) | 5 | 5 | 0 | pre-existing (TP6, J1, U10–U12) |
| silk_edge_clearance (warn) | 1 | 1 | 0 | pre-existing (U7 silk) |
| clearance (err) | 0 | 3 | 3 | **stale fill.** The MISO via against the B_GND, In1_GND and In2_SPI_GND fills: 0.1798 vs 0.25. I measured the via edge to fill boundary at 0.2505 (old position) and 0.1798 (new). That is exactly the 0.0707 mm move toward an antipad cut for the old position, and refill moves the cut. F_GND gets farther (0.2814). |
| starved_thermal (err) | 0 | 3 | 3 | **stale-fill counting artefact** (solid fill read with a thermal setting): C3.2, U1.18 (actual 1), Y1.4. **But** my post-refill estimate (section 3) predicts real problems at these same pads. |
| unconnected | 0 | 0 | | |
| schematic parity | 0 | 0 | | |

**Real DRC issues on the current data: 0.** After refill I predict:
- **1 regression:** U1.18/C4.2 loses its GND path, reported as unconnected items, or as 1 spoke if a 10 µm-marginal spoke survives.
- **5 starved_thermal:** C3.2, C8.2, C14.2, U3.51, Y1.4.
- **U9.15** may also be reported, depending on whether KiCad checks a pad with no zone crossing.

### 3. P-6 thermal spokes after refill (estimate): `c3_spokes.json`, `c3b_hr_all.json`, `c3c_exact_marginal.json`

**Model.** It follows the KiCad 9 zone filler and the starved-thermal DRC.

Fill model:
- **Fe** = the fresh base3 fill of the pour, minus work3 other-net F.Cu copper ⊕ 0.25.
- **testAreas** = opening(Fe ∖ ⋃ same-net pad ⊕ 0.4, r = 0.1).

Spoke rule:
- A spoke (0.4 wide, along the pad axes, or at 45° for circles) is kept if its test point lies in testAreas. The test point sits on the spoke axis at the pad bbox edge + 0.4 + ε.
- A kept spoke is then cut by clearance holes and opened again. It counts if its cross-section is ≥ 0.2 mm along the whole gap and it lands in a fill component that reaches a GND via (not an "isolated island").

Manual spokes (KiCad DRC rule): a track segment with one end inside the pad and the other end inside the fill.

Resolution and checks:
- Global raster 0.025 mm (connectivity). Per pad, 0.005 mm. For the marginal test points I also computed a vector-exact margin (depth) for ε = 0.005, 0.04 and 0.045.
- The P-10 via move removes 0 mm² from the F pours, so P-10 does not affect the top fills.

Coverage: 105 thermal pads (87 F_GND, 18 F_GND_PRI). Predicted count (zone spokes + manual tracks):

| count | pads |
|---|---|
| ≥ 3 | 64 |
| 2 | 30 |
| 1 | 4 |
| 0 | 7 |

**Pads below 2:**

| pad | (x, y) | zone spokes | to island | manual | count | base3 fill touched pad | still connected after refill | verdict |
|---|---|---|---|---|---|---|---|---|
| **U1.18** | (142.675, 123.250) | 0 (inner-end spoke misses testAreas by 8–25 µm, depth −0.008/−0.009/−0.025) | 0 | 0 | 0 | yes (single neck at inner end) | **NO**: only a track to C4.2 | **REGRESSION** |
| **C4.2** | (144.700, 123.580) | 0 | 0 | 0 | 0 | no (track to U1.18 only, in base3 too) | **NO**: hangs on U1.18 | **REGRESSION** (via U1.18) |
| C3.2 | (138.520, 127.250) | 0 | 1 | 0 (track goes to U1.12 pad, not fill) | 0 | yes | yes, track to U1.12 | starved ("spoke to isolated island") |
| U3.51 | (155.250, 135.662) | 0 (270° misses by 4–6 µm) | 1 | 0 | 0 | yes | yes, track | starved |
| Y1.4 | (134.400, 127.900) | 0 | 1 | 1 | 1 | yes | yes | starved |
| C8.2 | (129.400, 123.020) | 1 | 0 | 0 | 1 | yes | yes, tracks | starved |
| C14.2 | (133.975, 153.950) | 1 | 0 | 0 | 1 | yes | yes, track | starved |
| U9.15 | (125.650, 112.825) | 0 | 0 | 1 (track ends in fill) | 1 | yes | yes | zone contact lost; DRC may skip it (no crossing) or report starved |
| C6.2 | (133.580, 112.600) | 0 | 0 | 0 | 0 | no (same as base3) | yes, tracks | unchanged, no DRC item expected |
| U7.4 (THT) | (123.540, 142.000) | 0 | 0 | 0 | 0 | no (same as base3) | yes (THT, other layers) | unchanged |
| U7.2 (THT, GND_PRI) | (118.460, 142.000) | 0 | 0 | 0 | 0 | no (same as base3) | yes, track | unchanged |

Why U1.18 + C4.2 is a regression:
- In base3 the cluster {U1.18, C4.2} reaches GND only through the solid neck of F_GND at U1.18's inner (under-body) end.
- With thermal relief, the only spoke that could reach fill is the inner-end one. Its test point is 0.008–0.025 mm outside testAreas.
- Neither pad has a via, and the only track (`c6b9b483` + `41ca661a`) joins the two pads to each other.
- So after refill the pair is expected to be unconnected from GND. In the best case it gets 1 spoke and is reported as starved.
- Render: `analysis/iter3/spokes/spoke_wide_U1_18_C4_2.png`.

**Pads at exactly 2 (30):**
- C12.2, C18.2, C2.2, C22.2, C38.2, C5.2, R12.2, U4.2, U5.2, U9.2 (GND_PRI), J1.A1/A12/B1/B12 (GND_PRI), U1.12, U1.47, U1.63, U3.31, U3.41, U3.49: 1 spoke + 1 manual track.
- C23.2, C40.2, C70.2, D1.1, D2.1, D4.1, J5.2, U1.31, U6.1, Y1.2: 2 spokes.

Narrow counted spokes (cross-section close to min_thickness 0.2, so they could vanish): U1.31 (0.21, 0.22), U1.12, U1.47, U1.63 (0.22), U3.31, U3.41 (0.225).

Pads asked about specifically:
- **C4.2:** see above (REGRESSION through U1.18).
- **U3.33:** 2 spokes (180°: depth +0.020, 270°) + 1 manual track, so 3. The 0° spoke misses by 0.02. OK.
- **U6.1:** 2 spokes (0° and 90°, both full 0.40 wide). **No track and no via** after the stub deletion; it never had a via. It is connected, at the minimum count.
- **C71.2, C72.2:** 3 spokes each. OK.

Note on method: the iteration-1 estimate (C4.2/U3.33 "1 spoke") was made on an older fill and with a looser rule. This one uses the user-refilled base3 fill and KiCad's test-point rule. Both are estimates; only a GUI refill settles them.

### 4. P-7 silk (kicad-cli F.SilkS gerber, actual strokes): `c4_silk.json`

- **Strokes:** 6140 in both base3 and work3. Exactly 45 strokes changed: 27 R34 + 18 J3. The 9 silk regions are identical.

| label | via disc (old → new) | other silk | silk region | F.Mask opening | Edge.Cuts | nearest pads (label centre) |
|---|---|---|---|---|---|---|
| R34 | −0.280 → **+0.201** (162.75, 137.25) | 0.453 (C63 label) | 2.45 | 1.138 (C63.2) | far | R34 2.99, C63 3.10, U3 3.45 |
| J3 | −0.220 → **+0.230** (125.15, 101.50) | 0.464 (J3 outline) | — | 1.048 (J3.1) | 2.005 | J3 2.69, D2 5.25 |

- **Board-wide vias within 0.15 mm of F.SilkS:** 45 → 43. The only two removed are these two vias; no via was added to the list. There are 28 pre-existing via/footprint-graphic overlaps, all unchanged; I did not review them here.
- **Renders:** `p7_R34_{base3,work3}_F.png` and `p7_J3_{base3,work3}_F.png`.
  - J3 sits just left of pin 1 and is unambiguous.
  - R34 now sits 1.8 mm right of R34, past the via, at the top of the "R34 / C63 / C72" label column. It is on R34's row, so it still reads as R34, but the nearest-pad margin over C63 is only 0.1 mm. **The user should eyeball it.**

### 5. P-8 revision

- **Board and sheets:**
  - Board: `(title_block (rev "A"))` at line 10.
  - 5 sheets: the same block. Netlist: 5 × `(rev "A")`.
- **Scratch gerber export** (`kicad-cli pcb export gerbers`):
  - work3: all 26 layer files carry `%TF.ProjectId,EEG_Kicad_Project,…,A*%`, and the gbrjob has `"Revision": "A"`.
  - base3: `rev?`.

### 6. P-10 SPI near U1 (`c5_p10.json`; renders `p10_U1_SPI_{base3,work3}_{F,B}.png`, 140 px/mm)

- **SPI1_SCK:**
  - The 45° seg now starts exactly at the end of `da7d2436`, (145.5, 121.9). Dangling ends 2 → **0**, no T-junctions, no segment < 0.1 mm.
  - Clearances: 0.357 to the GND via (146.05, 121.45), need 0.2; 0.616 to C4.1 (+3V3); 0.700 to ADS_CS.
- **SPI1_MISO:**
  - The via is at (143.85, 121.25). F.Cu `025074a5` (142.675, 121.25)–(143.85, 121.25) and B.Cu `2bafefaf` (143.85, 121.25)–(143.85, 131.25) both end exactly at the via centre.
  - Segment count 10 → 8. No segment < 0.1 mm (base3 had two of 0.0707). Dangling 0 → 0.
- **Moved via clearances:**
  - Copper:
    - +3V3 B.Cu x=144.45: 0.250, need 0.2.
    - SPI1_MOSI F.Cu: 0.233, need 0.1.
    - SPI1_SCK F.Cu: 0.290 and 0.300.
    - U1.21 / U1.23 to the F run: 0.25, need 0.1.
  - Holes:
    - Hole to copper: ≥ 0.333, need 0.25.
    - Hole to hole: 1.000 (MOSI via), need 0.25.
  - MISO B run: 0.400 to +3V3 B, 0.495 to R15.1.
- **Unchanged pre-existing items:**
  - SPI1_MOSI T-junction at (147.5, 120.75) B.Cu.
  - GND dangling end (124.3, 142.0) F.Cu and GND T-junction (153.6, 133.4) F.Cu: the same in base3 and work3.
  - No new dangling ends on SCK, MISO or GND.
- **Look** (F and B crops): MISO is now one straight F run → via → one straight B run, with no staircase.
  - A pre-existing 0.21 mm 45° SCK jog at (143.45, 121.75)–(143.6, 121.9) right at the U1 pad row is outside P-10. It is cosmetic.
- **C38.1 stub:** kept, as logged. It is unchanged in the diff.

### 7. P-9

- The via at (146.05, 121.45) exists in both base3 and work3: 0.5/0.3, F.Cu–B.Cu, GND, uuid `8fbb6d78…`.
- Its disc lies fully inside the fills of F_GND, B_GND, In1_GND and In2_SPI_GND (priority 3).
- Clearances: 0.350 (MOSI B.Cu), 0.357 (SCK 45° seg, after P-10), 0.361 (SCK horizontal), 0.400 (ADS_CS). All need 0.2. PASS, nothing to add.

### Must check in the GUI after refill (B) + save + DRC

1. **U1.18 / C4.2:** check the ratsnest and unconnected items.
   - Expected: unconnected, or 1 spoke. **Fix before fab.** Options:
     - pad-level zone connection "Solid" on U1.18;
     - or a short GND track from U1.18 or C4.2 into the F_GND fill or to a GND via;
     - or revert F_GND to solid for U1 (footprint-level override).
2. **Starved thermals expected:** C3.2, C8.2, C14.2, U3.51, Y1.4, and maybe U9.15. All are still track-connected. Decide per pad: Solid override, or a DRC exclusion with a comment.
3. **Pads estimated at exactly 2** (30, listed in section 3). Check that none drops to 1, especially the narrow-spoke pads U1.12/31/47/63 and U3.31/41, and U6.1, which now has no track.
4. **The 3 MISO-via clearance errors** (B_GND, In1_GND, In2_SPI_GND) must disappear after refill.
5. **Look at the R34 label** next to the R34/C63 group (`p7_R34_work3_F.png`).
6. **Regenerate the fab files** only from the refilled, saved board. The rev "A" title block is confirmed in the plot output.

## Iteration 3b (2026-12-17): P-6b, P-12

This was an independent Verifier run with a fresh context. Nothing under `hardware/` was written. The real board and real power.kicad_sch have the same sha256 at the start and at the end.

- **Scratch:** `/tmp/claude-1000/s/330956248707/scratchpad/verify3b/`. It holds full project copies:
  - `base3/`
  - `work3/`
  - `iter3w/`: the iteration-3 verified work3 `729d7697…`, taken from `verify3/`
  - `probeA/` and `probeP/`
- **kicad-cli:** 9.0.9, run only in the scratch copies.
- **Outputs:** `analysis/iter3b/`.
- **Scripts:** `analysis/iter3b/scripts/`.
  - `d1_diff.py`
  - `d4_spokes.py`: my iter3 c3/c3b model, rewritten for effective per-pad modes.
  - `d4b_checks.py`
  - `d4c_exact.py`: iter3 c3c, with the thermal set restricted to pads whose effective mode is thermal.
  - `zc_enum_probe.py`
  - `vlib.py`: my iter3 parser.
- I did not use the Fixer's `scripts/p6b/` copies.

| file | sha256 | status |
|---|---|---|
| real board | `9c2978c6…f400f0` | = base3 (start and end) |
| `boards/base3.kicad_pcb` | `9c2978c6…f400f0` | as expected |
| `boards/work3.kicad_pcb` | `1ba26126…45bbee` | as expected |
| `boards/sch_work3/power.kicad_sch` | `7145f010…beccd8` | as expected |
| other 4 sheets | `6e40a0ff…`, `1119b74e…`, `4985dee7…`, `8028c338…` | byte-identical to the iter3-verified sheets; vs real: rev A block only |

### Summary

| Fix | Verdict | One line |
|---|---|---|
| Diff | **PASS** | base3 → work3 = P-6b + P-7 + P-8 + P-10 + P-12 only. iter3-work3 → work3 = P-6 revert + P-6b + P-12 only. |
| P-6b | **PASS** (estimate; GUI refill confirms) | F_GND and F_GND_PRI are solid, identical to base3. fp `zone_connect 1` is on exactly U3, U2, U6, Y1, U7 and J1–J5. Pad `zone_connect 2` is on U3.51 and Y1.4. KiCad honours both (DRC probe). 0 pads become unconnected. No pad that touches the fill is below 2. |
| P-12 | **PASS** | Netlist differs only in 2 values (+ rev/date/source/uri). Parity is 0, and parity does detect a Value mismatch (probe). The cached lib_symbol Value does not appear on the sheet or in the BOM. |
| P-7 | **PASS (no regression)** | byte-identical to the iter3 version |
| P-8 | **PASS (no regression)** | byte-identical to the iter3 version |
| P-10 | **PASS (no regression)** | byte-identical to the iter3 version |
| P-9 | unchanged (no-op) | via `8fbb6d78` untouched |

**Real DRC issues: 0.**

### 1. Diff (`d1_diff.txt`, `rawdiff_base3_work3.txt`, `rawdiff_iter3work3_work3.txt`)

**Integrity checks:**
- **Brackets:** balance 0, min 0, in base3, iter3w and work3.
- **Nets:** 128 in each; the name sets are equal.
- **Counts, base3 → work3:**
  - Changed: segment 630 → 627 (P-10) and title_block 0 → 1 (P-8). uuids 3743 → 3740.
  - Unchanged: footprint 156, zone 20, via 189, arc 0, gr_line 53, gr_arc 2, gr_rect 1, gr_text 14, filled_polygon 105.
- **Tokens:** `(zone_connect` 3 → 15. `(connect_pads yes` 2 → 2.

**Comparison by uuid and net name, base3 → work3.** Footprints were compared with zone_connect removed to show that nothing else changed.
- **P-6b:**
  - Zones: none changed. The F_GND and F_GND_PRI blocks are canonically identical to base3, with `connect_pads yes`.
  - Footprint-level `(zone_connect 1)` was added to U3, U2, U6, Y1, U7, J1, J2, J3, J4 and J5, all on F.Cu. In each it sits after `(sheetfile …)` and before `(attr …)`. That is the same position as JP1 in this board and as the KiCad 9 stock library (e.g. `Jumper.pretty/SolderJumper-*`: `(zone_connect 1)` right before `(attr …)`).
  - Pad-level `(zone_connect 2)` was added to U3.51 (GND, "DGND") and Y1.4 (GND, "G"). Each sits after `(pintype …)` and before `(uuid …)`, the same as JP1's pads.
  - Nothing else in these 10 footprints changed, apart from P-7 (J3) and P-12 (U2, U6).
  - U10, U11 and U12 are on B.Cu and have no zone_connect, which is correct. The only other zone_connect is JP1 (fp 1, pads 2), which is unchanged.
- **P-7:** J3 Reference at 0.8 → 0.35, and R34 2.64 → 3.54. Same as iter3.
- **P-8:** title_block rev "A". Same as iter3.
- **P-10:** the SCK seg start, the MISO via move, the MISO B.Cu seg start, and the removal of `6b60b4bb`, `13b0e1b7` and `f486b900`. Same as iter3.
- **P-12:** footprint Value U6 `TPS72325DBVT` → `TPS72325DBVRM3` and U2 `TPS60403DBV` → `TPS60403DBVR`. Only the string changed; at, layer and effects are unchanged.

**Iter3-verified work3 (`729d7697…`) → work3 (raw text diff):**
- 2 × `(connect_pads` → `(connect_pads yes` (the P-6 revert).
- 10 fp-level and 2 pad-level zone_connect lines.
- 2 Value lines.
- Nothing else.

**Sheets:**
- power.kicad_sch, iter3 → work3: only the 2 instance Value lines (6834 and 8560).
- The other 4 sheets are byte-identical to the iter3 versions.

### 2. Does KiCad 9 accept zone_connect here, and does it mean what is intended?

- **Enum.** Read from the installed KiCad 9.0.9 `pcbnew` Python bindings (`zc_enum_probe.py`). `PrintZoneConnection` gives:
  - INHERITED = −1
  - NONE = 0
  - THERMAL = 1, "thermal reliefs"
  - FULL = 2, "solid"
  - THT_THERMAL = 3

  So fp-level `1` = thermal and pad-level `2` = solid. `LoadBoard` segfaults on this machine (known), so no per-pad query was possible.
- **Load test.** `kicad-cli pcb drc` loads work3 with no parse message.
- **Placement matches KiCad's own writer:** JP1 in this board and the stock libraries.
- **The setting takes effect: DRC probe `probeA`** (`drc_probeA.json`).
  - probeA is work3 with only the two pad-level `(zone_connect 2)` lines removed. Its fills are stale and solid.
  - DRC then reports `starved_thermal` on **Y1.4**: "1 spokes connected to isolated island", the same text as iteration-3 P-6.
  - The F_GND zone is solid in probeA, so this pad can only be checked as thermal because of Y1's footprint-level `zone_connect 1`.
  - work3 itself gives no starved_thermal. So the pad-level `2` overrides the footprint and makes Y1.4 solid.
  - U1.18 and C3.2, both flagged under P-6, are not flagged in probeA or work3. So pads outside the 10 footprints follow the solid zone again.

### 3. DRC (kicad-cli 9.0.9, `pcb drc --schematic-parity --severity-all --format json`, saved fills)

Files: `drc_base3.json`, `drc_work3.json` (work3 board + work3 sheets).

| type | base3 | work3 | new | classification |
|---|---|---|---|---|
| lib_footprint_mismatch (warn) | 5 | 5 | 0 | pre-existing: TP6, J1, U10–U12. Adding fp zone_connect created no new mismatch. |
| silk_edge_clearance (warn) | 1 | 1 | 0 | pre-existing (U7 silk) |
| clearance (err) | 0 | 3 | 3 | **stale fill.** P-10 MISO via (143.85, 121.25) against B_GND, In1_GND and In2_SPI_GND: 0.1798 vs 0.25. These are identical to iteration 3. Refill moves the antipad. |
| starved_thermal (err) | 0 | 0 | 0 | with stale solid fills, none (compare probeA above) |
| unconnected | 0 | 0 | 0 | |
| schematic parity | 0 | 0 | 0 | |

**Real DRC issues: 0.**

**Parity probe (`probeP`, `drc_probeP.json`).**
- The work3 board with the base3 (old-Value) sheets gives 2 `footprint_symbol_mismatch` (U2, U6).
- So the 0 with the work3 sheets is a real match, not a check that is blind to Value.

### 4. Thermal spokes after refill (estimate): `d4_spokes.json`/`.txt`, `d4b_checks.json`, `d4c_exact.json`

**Model.** This is my iter3 model with the effective connection resolved per pad: pad → footprint → zone (solid).
- **Fill:**
  - Fresh base3 fill, minus work3 other-net copper ⊕ 0.25.
  - Minus a knockout (pad ⊕ 0.4) **only around effectively-thermal pads**.
  - Then opened by min_thickness/2 (≈ testAreas).
- **Spoke test:**
  - The KiCad test point is at the pad-local bbox edge + 0.4 + 0.04, tested at 0.005 mm.
  - A counted spoke has a cross-section ≥ 0.2 along the gap.
  - It must also end in a component that holds a GND via or another THT pad. Spokes are drawn from the pad edge, so a pad's own spokes cannot join each other through the pad.
- **Manual spoke:** a same-net track with one end inside the pad and the other in the estimated fill.
- **Connectivity:** every GND/GND_PRI F.Cu pad, compared base3 vs estimate.

**Coverage.** All 31 thermal pads: F_GND 22 and F_GND_PRI 9.
- These are all GND/GND_PRI F.Cu pads of the 10 footprints, minus U3.51 and Y1.4.
- 29 touch the fill. U7.2 and U7.4 do not; they are included anyway.

| zone | totals (spokes + manual) |
|---|---|
| F_GND (22) | 0: 1 (U7.4, no fill contact), 2: 6, 3: 1, 4: 13, 5: 1 |
| F_GND_PRI (9) | 0: 1 (U7.2, no fill contact), 2: 4, 3: 2, 4: 2 |

This agrees with the Fixer's histogram. The only difference: I get 3 rather than 4 for the two J1 S1 shield pads at x = 106.78. Their 0°/180° spoke points into the connector body, depth −0.85. This is irrelevant to the ≥ 2 rule.

**Pads below 2 that touch the fill: none.**

**Pads that would become unconnected: none.**
- The connectivity check finds 0 GND/GND_PRI F.Cu pads that lose their anchored connection versus base3 (`lost_connection = []` for both zones).
- Every pad at 2 also has a track to a GND via (see "marginal" below). So even losing a spoke cannot disconnect it.

**Pads with total 0 (no fill contact, the same as base3):**

| pad | nearest fill on F (pad edge) | inner / bottom | connected by |
|---|---|---|---|
| U7.4 GND (THT Ø1.5) | 0.923 mm | In1_GND 0.923, In2 GND 1.953, B_GND 0.923; ring contact 0 on every layer | F.Cu track `51b97920` (124.3, 142)–(125.8, 142) w0.3: its end cap overlaps the pad by 0.14 mm |
| U7.2 GND_PRI (THT Ø1.5) | 1.121 mm | In1_GND_PRI 1.121, B_GND_PRI 1.121; no In2 zone; ring contact 0 on every layer | F.Cu track `7193a03e` to (117.2, 142) |

**Pads at exactly 2:**

| pad | counted spokes (dir: width, test-point depth at eps 0.04) | manual track → via | note |
|---|---|---|---|
| U3.31 | 90°: **0.225**, +0.038 | `1d595c9b` → `0fe159f5`/`217bc64a` → GND via (155.05, 125.7) | marginal width |
| U3.41 | 180°: **0.225**, +0.040 (0°: 0.215, goes to an island) | `cf31cbb0` → GND via (153.6, 130.25) | marginal width |
| U3.49 | 0°: 0.300, +0.040 (270° just misses, −0.006) | `fa0928d6` → GND via (153.6, 134.75) | |
| U6.1 | 0°: 0.40, 90°: 0.40, both +0.040 | none (stub deleted in P-10) | 2 full spokes |
| Y1.2 | 0°: 0.40, 270°: 0.40 | `553c4670` → GND via (136.9, 130.6); the far end is not in fill, so not counted | 2 full spokes + via track |
| J5.2 | 135° and 225°: 0.395 (45° and 315° go to islands) | none | THT; also In1 and B layers |
| J1.A1 / J1.B12 (same spot) | 90°: 0.40, +0.040 | `62fa14b7` → GND_PRI via (108.45, 126.8) | |
| J1.A12 / J1.B1 (same spot) | 90°: 0.40, +0.040 | `8168077e` → `1196fcac` → GND_PRI via (108.4, 133.675) | |

At 3: U3.33 (180°: 0.26, depth only +0.0196; 270°: 0.30) + track, J1 S1 ×2. All the others have ≥ 4.

**The six pads P-6 broke are back to solid and unchanged from base3:**

| pad | effective mode | nearest P-6b knockout | fill contact ring, base3 → estimate |
|---|---|---|---|
| U1.18 | zone solid (no fp/pad override) | 6.98 mm (Y1.2) | 0.059 → 0.059 |
| C4.2 | zone solid | 6.62 mm (U3.33) | 0 → 0 (track to U1.18, as in base3) |
| C3.2 | zone solid | 1.47 mm (Y1.2) | 0.181 → 0.181 |
| C8.2 | zone solid | 8.18 mm (Y1.2) | 0.182 → 0.182 |
| C14.2 | zone solid | 4.33 mm (U2.4) | 0.235 → 0.235 |
| U9.15 | zone solid | 13.35 mm (J3.5) | 0.072 → 0.072 |

Solid pads within 1 mm of a new knockout:
- C7.2 and C22.2: contact unchanged (0.364 and 0.117).
- U3.51 and Y1.4: contact unchanged (0.120 and 0.082). Their override works as intended.

**The Fixer's U7.2/U7.4 decision (no override): agreed.**
- On F.Cu the solid base3 fill already stops 0.92 mm (U7.4) and 1.12 mm (U7.2) from the pad edge. The test-point miss is 0.77 mm, which is where the "0.77" figure comes from. The fill ends at the U7 keep-outs.
- The inner and bottom GND/GND_PRI fills also never reach these pads: 0.92 to 1.95 mm, ring contact 0.
- So a pad override (solid or thermal) changes no copper on any layer. Both pads are connected by their F.Cu tracks, which are unchanged from base3.
- One correction to the Fixer's reasoning: a solid override would **not** have made the inner and bottom connections solid either, because there is no fill contact there.

**Inner and bottom layers.** All 11 non-keepout inner/bottom zones are already `thermal` (default `connect_pads`). So fp-level thermal on the THT pads (J1 S1, J2–J5, U7) changes nothing there. The two solid overrides are SMD F.Cu pads. The .kicad_dru has no zone_connection rules, and the project setting is min_resolved_spokes = 2.

### 5. P-12 (`netlist_diff.txt`, `bom_diff.txt`)

- **Netlist** (`kicad-cli sch export netlist`, scratch base3 vs work3). The differences are:
  - source, date and uri;
  - 5 × `(rev)` → `(rev "A")`, from P-8;
  - `(value "TPS60403DBVR")` and `(value "TPS72325DBVRM3")`.
  - Nothing else.
- **Parity:** 0 (section 3). The probe shows it detects a Value mismatch.
- **BOM.** `kicad-cli sch export bom` differs only in the U2 and U6 Value cells. `sch export python-bom` (XML) differs only in the 2 `<value>` lines (plus date/source/uri/rev).
- **The cached lib_symbol Value is harmless.**
  - power.kicad_sch line 1424 (`Regulator_SwitchedCapacitor:TPS60403DBV`, Value "TPS60403DBV") and line 1085 (`TPS72325DBV`) are only the library defaults.
  - U6 already differed in base3 (cache "TPS72325DBV" vs instance "TPS72325DBVT"). That is normal KiCad behaviour.
  - The PDF plot of the sheets (`pdftotext`) shows exactly one `TPS60403DBVR` and one `TPS72325DBVRM3`, and no bare `TPS60403DBV`.
  - The cached value only appears in the netlist `libparts` section (`(field (name "Value") "TPS60403DBV")`), which `hardware/fab/jlc_bom_cpl.py` does not use; it reads the component `value`.
- **Fields.** U2 MPN is TPS60403DBVR and U6 MPN is TPS72325DBVRM3, matching the new Values. U2 has no LCSC property, as the Fixer said; C404746 is on L3 just below it.
- **ERC.** 1 warning (multiple_net_names GND/GNDA) on both. The representative #PWR item differs between runs, even between two runs of base3, so the result is identical.

### 6. Regression check (P-7, P-8, P-10)

The raw diff from the iteration-3 verified work3 (`729d7697…`, the file the iter-3 PASS was given on) to the current work3 touches no P-7, P-8 or P-10 line. All of those items, and the 4 non-power sheets, are byte-identical to the verified version. P-9's via `8fbb6d78` is unchanged.

### Must check in the GUI after refill (B) + save + DRC

1. **starved_thermal should be 0.** If anything is reported, it is most likely one of:
   - U3.31 or U3.41: one counted spoke of only 0.225 mm vs min 0.2, + 1 track;
   - U3.49;
   - J1.A1/A12/B1/B12: 1 spoke + track each.

   All of these have a track to a GND/GND_PRI via, so they cannot be disconnected. The fix would be a pad-level Solid override (pre-approved under P-6b) or a DRC exclusion.
2. **Unconnected items = 0.** In particular U6.1 (2 full spokes, no track), Y1.2 and J5.2 (2 spokes to the main fill + 2 to islands).
3. **U7.2 and U7.4 should show no zone spokes** (no fill within 0.9 mm on any layer), the same as before. They are connected by their F.Cu tracks.
4. **The 3 MISO-via clearance errors** (B_GND, In1_GND, In2_SPI_GND) must disappear after the refill.
5. **Visual check of the thermal ring:**
   - The 10 hand-soldered parts (U3, U2, U6, Y1, U7, J1–J5) get thermal reliefs on F.Cu.
   - U3.51 and Y1.4 and all JLC parts (U1, C3, C4, C8, C14, U9 …) stay solid.
   - Pad properties of U3.51 and Y1.4 should read "Solid". Footprint properties of the 10 parts should read "Thermal reliefs".
6. **Do not run "Update Footprints from Library" on these 10 parts.** The footprint and pad zone-connection overrides are local to the board and would probably be reset. If it is ever run, re-check the footprint properties.
7. **The R34 label** (open from iteration 3).
8. **Regenerate the fab files** only from the refilled, saved board. The hand-solder CSV will then carry the new U2 and U6 Values.
