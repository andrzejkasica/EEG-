# Findings (stitching cycle)

## S-1 [MEDIUM] EMC — Outer GND pours under-stitched; no perimeter stitching
- Source: own measurement 2026-12-07 + emc BE-002; plan Task 4.3 step 3 (≤5 mm along edges and around U3) not restored after the 2026-11-28 rip-up
- Location: F_GND/B_GND N, E, S edges (x 124–180), NE corner (x 155–180, y 100–118), SE corner (x 160–180, y 140–158), around U3 (x 152–165); F_GND_PRI/B_GND_PRI N, W, S edges
- Evidence: see BASELINE.md (max 16.5 mm / 21 mm to nearest via)
- Fixability: mcp-approval (scripted)
- Suggested fix: GND / GND_PRI vias 0.6/0.3 every ~5 mm along the outer edges, plus fill-in so no outer-pour point is > ~6 mm from a stitch point
- Risk if changed: GND vias cut holes in In2 power zones (+3V3, +5V, −2V5, +5V_PRI)

## S-2 [LOW] EMC — Outer-pour fingers that cannot be stitched
- Location: to be found after S-1 (fill regions still > 6 mm from a via where no via fits)
- Fixability: mcp-approval (scripted rule areas)
- Suggested fix: F.Cu/B.Cu-only "no copper pour" rule areas over narrow fingers (< ~2 mm wide)

## S-3 [LOW] DFA — Outer pours connect pads solid
- Location: zones F_GND, F_GND_PRI, B_GND, B_GND_PRI
- Evidence: `(connect_pads yes (clearance 0.25))`; bottom parts are hand-soldered by the user (C31–C37, C39, C74, U10–U12, R9–R11, R14–R17, R38–R40, TP6); 0402 tombstoning risk on top
- Fixability: mcp-approval
- Suggested fix: thermal reliefs (`(connect_pads (clearance 0.25))`, existing thermal_gap 0.4 / bridge 0.4)
- Risk: starved thermals; U6.1 reaches GND only through F_GND (needs ≥2 spokes after refill)
