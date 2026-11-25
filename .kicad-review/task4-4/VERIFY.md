# VERIFY Task 4.4 / early 5 (fresh-context Verifier, 2026-11-25, HEAD 4b9767d), condensed by Orchestrator
PASS: DRC 0 errors / parity 0 (23 unconnected = known list); crystal F.Cu only, 0 vias (8.69 / 5.28 mm), In1 GND solid under it; isolated USB DD pair routed part 0.28/0.2, skew 0.32 mm, over solid In1 GND; no digital net within 1 mm of AFE tracks; SPI corridor >=19 mm from input region, >18 mm from U2/U7; In1 GND is one polygon, no splits.
Findings (no CRITICAL/HIGH):
- F1 MEDIUM AFE channel asymmetry: path length 14.8-33.5 mm (ch7 shortest, ch2 longest), vias 0-4 per channel (ch1 4, ch5 3, ch2/ch3/ch7 2, ch4/6/8 0).
- F2 MEDIUM B.Cu AFE jumps run under other AFE channels (CH2 under CH3/CH4/SRB1_F/E_CH4; SRB1_F under CH4/CH5; E_CH1 under E_CH2-4; E_CH5 under E_CH6; E_CH7 under E_CH8).
- F6 MEDIUM SPI uses much B.Cu (SCK 10.6, CS 14.1, PWDN 11.3, DRDY 5.0, RESET 7.3 mm) with a signal-via cluster at x 146-148 punching ~2 mm voids in In1; SCK/CS/DRDY/PWDN/RESET centrelines cross those voids; B.Cu SPI referenced to split In2.
- F3 LOW -2V5 F.Cu over VCAP1 B.Cu at (156.8,121.075). F5 LOW no continuous GND guard around crystal (In1 solid). F7 LOW power nets routed 0.2-0.3 vs 0.4 class width (Net-(U2-OUT) 6.2 mm at 0.2). F8 LOW 16 duplicate segments + fold-backs. F9 LOW many sub-0.1 mm staircase segments. F10 LOW U7.4 escape / GND_PRI end 1.24 mm from C53.2 (check in GUI). F11 LOW 2 vias touching C31.1/C34.2.
Analyzer: via annular ring 0.1 mm (< IPC class 2 0.125), no fiducials (FD-001), 5/122 nets with test points.
