# FINDINGS (Task 4.2, before placement)
- F-42-1 [MEDIUM, routing] U8 to R21/R22: UD+/UD- arrive in the opposite order to U9.6/7, for any U8 rotation. One short via hop on B.Cu over GND_PRI (full speed, 12 Mbps). Plan 4.4 says F.Cu only.
- F-42-2 [MEDIUM, routing] U10-U12 pin order is mirrored relative to J4, so one E_CHx stub per side needs a B.Cu hop (J4 pins are through-hole). Plan 4.4 says all channels on F.Cu.
- F-42-3 [LOW] Centre-to-centre distance over the plan's 3 mm: U3 AVSS pins 20/23/25/32/57/58 3.27-3.43 (far pad of the shared +/- cap); U3 VCAP1 to C43 (100u 1206) 5.14; U1 NRST to C7 5.93; U7.1 to C53 3.07; U9.13 3.39, U9.12 4.42 (strap pins; VDD2 pin 14 is within 3 mm).
- F-42-4 [LOW] Reference texts overlap in dense areas: silk_overlap 194, silk_over_copper 109 (baseline 100/86). Clean up in 4.5.
- F-42-5 [LOW] U7 silkscreen is cut by the slot: 1 silk_edge_clearance warning.
