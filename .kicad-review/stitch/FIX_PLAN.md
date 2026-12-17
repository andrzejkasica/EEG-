# Fix plan (stitching cycle) — all three APPROVED by the user for SCRATCH (2026-12-07)

Work only in `<scratch>/stitch/work/` (copy of `base/`). Never write `hardware/EEG_Kicad_Project/*`.
Scripts go in `.kicad-review/stitch/scripts/` so the result is reproducible on the real board later.
Follow pcb-design-guide lessons §5: walk brackets to find blocks, bracket-balance + item-count check (footprints, zones, vias, segments) after writing, compare by net name.

## S-1 → P-1  [x] APPROVE
Via spec: 0.6 mm pad / 0.3 mm drill, net GND (secondary, x ≥ 124.1) or GND_PRI (primary, x ≤ 117.9), through, no `free` flag needed.
A candidate centre is LEGAL only if all hold:
1. The r = 0.3 mm via disc lies fully inside the existing filled_polygon of its net on F.Cu, In1.Cu and B.Cu (fills already carry 0.25 mm clearance to other copper and the board-edge clearance).
2. In2.Cu at that point: either inside a GND fill (In2_GND_FILL / In2_SPI_GND), or inside a power-zone fill with ≥ 1.0 mm from that fill's boundary (so the 1.1 mm hole doesn't cut a neck).
3. Not inside any rule area (H1–H4_KEEPOUT, ISO_BARRIER, U7_ESCAPE, U7_BODY).
4. ≥ 1.2 mm centre-to-centre from every existing or new via; ≥ 1.0 mm from any through-hole pad edge (drill spacing).
5. Outside every footprint courtyard (F.CrtYd and B.CrtYd), with ≥ 0.2 mm margin.
6. ≥ 1.0 mm from the centreline of any B.Cu track where In2 at that point is a power zone (bottom tracks reference In2).
Placement:
- a) Perimeter: walk the outer edges (secondary N/E/S; primary N/W/S) about 1.0–1.5 mm inside the pour edge at 5 mm target pitch; for each target search ±1.5 mm for the nearest legal spot; skip if none.
- b) Fill-in: greedy. Sample F and B fills of that net at 0.25 mm; stitch points = same-net vias + same-net THT pads. While some sample is > 6.0 mm from a stitch point, add the legal candidate (0.25 mm grid) covering the most such samples. Stop when none left or no legal candidate helps.
- Report: via list, counts, before/after stats per pour (median, p90, max, % > 6 mm), remaining uncovered regions.

## S-2 → P-2  [x] APPROVE
For outer-fill regions still > 6 mm from a stitch point after P-1: if the region is a narrow finger (local pour width < ~2 mm, e.g. survives no 1 mm erosion) add a rule area on that layer only: keepout copperpour not_allowed, tracks/vias/pads/footprints allowed. Wide regions: just report them (they are solid copper, not resonant fingers). Do not remove any pour that a pad depends on (e.g. U6.1 GND).

## S-3 → P-3  [x] APPROVE
In zones F_GND, F_GND_PRI, B_GND, B_GND_PRI replace `(connect_pads yes` with `(connect_pads` (thermal reliefs; keep thermal_gap 0.4 / bridge 0.4). Inner zones unchanged.

## After apply
- kicad-cli DRC with --schematic-parity on work/ (fills are stale; GND vias in stale In2 power fills will show as clearance/short artefacts — classify them, don't fix them).
- Render F.Cu and B.Cu (PIL) with new vias highlighted.
- Log everything in FIX_LOG.md.

---
# Iteration 2 — user approvals 2026-12-07 ("move silk vias, bottom thermal/top solid, apply to real board")

## P-4 (from VERIFY new finding) [x] APPROVE — move the 9 vias off top silkscreen text
Vias: (168.00,111.75), (170.25,112.75), (178.75,114.60), (144.75,111.75), (140.75,112.25), (125.15,101.50), (159.25,105.50), (162.75,122.50), (162.75,137.25); also clear C47 label near (156.75,112.00) if a legal nearby spot exists.
Move each to the nearest spot (search ≤ ~1.5 mm) that is ≥ 0.2 mm (via edge) from any F.SilkS/B.SilkS text or graphic bbox AND still passes P-1 rules 1–6. If none exists, keep it and log it. Re-check stitching stats.

## P-3b [x] APPROVE — supersedes P-3
Bottom pours B_GND, B_GND_PRI: thermal reliefs (`(connect_pads (clearance 0.25))`).
Top pours F_GND, F_GND_PRI: back to solid (`(connect_pads yes (clearance 0.25))`).

## P-5 [x] APPROVE — write the result to the real board
Precondition: no KiCad GUI running; real board sha256 == 0b0fac498fe581f3011c7c90dd56e1aeff3d4dcdaa675a577b7499355fa03877 (base). Copy the real board to `.kicad-review/snapshots/pre-stitch-2026-12-07/` first. Write only `EEG_Kicad_Project.kicad_pcb` (not .kicad_pro/.kicad_prl). The result must be byte-identical to the verified scratch `work/` board. User then refills (B), saves, runs GUI DRC.
