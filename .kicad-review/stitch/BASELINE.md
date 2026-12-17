# Baseline (2026-12-07, untouched scratch copy)

- kicad-cli DRC (saved fills): 0 errors; warnings 5 lib_footprint_mismatch + 1 silk_edge_clearance (known, excluded); 0 unconnected; 0 parity. JSON: `analysis/base_drc.json`.
- Outer-pour stitching (fill sampled at 0.25 mm, distance to nearest same-net via or THT pad):

| Pour | Fill | Stitch pts | Median | p90 | Max | >6 mm |
|---|---|---|---|---|---|---|
| F_GND | ~2170 mm² | 75 | 3.6 | 8.9 | 16.5 | 26 % |
| B_GND | ~2780 mm² | 75 | 3.6 | 8.7 | 16.5 | 25 % |
| F_GND_PRI | ~820 mm² | 16 | 5.6 | 13.7 | 21.0 | 48 % |

- GND vias: 60 total; 5 within 4 mm of the secondary pour perimeter (all on the barrier side, x ≈ 125–128). N/E/S edges: 0.
- Outer pours F_GND, F_GND_PRI, B_GND, B_GND_PRI use `connect_pads yes` (solid). Inner zones use thermal reliefs.
- EMC analyzer (pre-order run): BE-002 "ground pour covers ~69 % of perimeter".
