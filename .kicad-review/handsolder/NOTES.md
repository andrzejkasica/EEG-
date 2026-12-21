# Hand-solder build: thermal reliefs on the formerly JLC-placed parts (2026-12-21)

User decision: no JLC assembly, no stencil, everything soldered by iron/hot air.
- Footprint-level `(zone_connect 1)` on the 47 F.Cu parts whose GND/GND_PRI pads joined
  F_GND/F_GND_PRI solid (list: `refs.txt`). Script: `scripts/thermal_all.py` (same insertion
  points as stitch P-6b; bracket-balance, footprint and zone counts asserted).
- Spoke estimate with the stitch P-6b model (`../stitch/scripts/p6b/c3b_local.py` at 0.01 mm,
  then `c3_spokes.py`; base = board saved 2026-12-21 with solid fills). Needs numpy + Pillow.
  - Without overrides: C3.2, C4.2, C6.2 = 0 spokes, C14.2 = 1 (the U1 corner where P-6 failed).
  - Pad-level solid `(zone_connect 2)` on C3.2, C4.2, C6.2, C14.2. Then every new thermal pad
    has >= 2 (F_GND: 9 at 2, 12 at 3, 17 at >= 4; F_GND_PRI: 2 at 3, 4 at >= 4).
  - Pads at exactly 2: C8, C23, C40, D1, D2 (2 spokes); C12, C18, C22, C38, R12 (1 spoke + 1 track).
  Result: `analysis/c3_spokes.json`.
- Then: user refills (B) and saves; kicad-cli DRC must show 0 starved_thermal; Gerbers re-plotted.
- 2026-12-21 after user refill+save (user also moved SW1's GND via to 125.0,131.3): kicad-cli DRC 0 violations (6 known exclusions), 0 unconnected, 0 starved_thermal, schematic parity 0. Gerbers re-plotted (F.Cu thermals, In2/drill for the SW1 via).
