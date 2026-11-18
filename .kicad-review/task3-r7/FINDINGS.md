# FINDINGS: Round 7

## R7F-001 [MEDIUM] Clock — Y1 has no MPN; spec fields CL 12 pF / ESR ≤60R don't match any stocked 8 MHz 3225 part
- **Source:**
  - TXC 7V datasheet Rev 1.06b: 8–9 MHz ESR 350 Ω max, C0 3 pF max. Pads 1/3 crystal, 2/4 NC (top view).
  - Ordering code 7V-8.000M**DDQ**-T: ±20 ppm, ±20 ppm (−20…70 °C), CL **10 pF**.
  - DigiKey 887-7V-8.000MDDQ-TCT-ND: active, 7,460 in stock (2026-11-18).
  - STM32F446 HSE Gm_crit_max = 1 mA/V (DS Table 39, per ST community answers).
- **Evidence:**
  - gmcrit = 4·ESR·(2π·8 MHz)²·(C0+CL)² = 4·350·2.527e15·(13 pF)² = **0.60 mA/V** worst case, which is < 1 mA/V.
  - The round-1 "ESR ≤60–80 Ω" was a rule of thumb, not the AN2867 criterion.
  - Alternatives considered:
    - ECS-80-12-33-JGN-TR: 1.17 mA/V, fails.
    - ABM3B (5032): 0.58 mA/V, needs a footprint change.
    - ECS-80-8-30BQ: out of stock until 2027-03.
- **Fixability:** mcp-approval (fields)
- **Fix:** see P-R7-1. Load caps follow C = 2·(CL − 5 pF) = 10 pF, so C48/C49 change (P-R7-2).

## R7F-002 [LOW] BOM — J3 has no MPN
- **Fix:** MINTRON MTP125-1105S1, LCSC C358687 (30k in stock). Same family as J5. Fits PinHeader_1x05_P2.54mm_Vertical.
