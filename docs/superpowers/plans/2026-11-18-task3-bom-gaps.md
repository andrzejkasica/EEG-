# Task 3 Step 1 — BOM gap analysis (2026-11-18)

Source: `kicad-happy:bom` analyze (recursive), LCSC/jlcsearch lookups on 2026-11-18. Stock figures are from that day and go stale.
No DigiKey/Mouser API keys are configured, so only LCSC was searched. The project convention is the `MPN`, `Manufacturer` and `LCSC` fields; the preferred distributor is LCSC/JLCPCB.

**Coverage:** 44 active lines (128 parts) plus 1 DNP line. 15 lines are sourced and 29 have no MPN. The two 100k lines (R15–R18 and R35/R38–R40) merge once R15–R18 get C25741.

## Voltage stress per capacitor (S6-002)

Highest DC across the caps:
- 5 V class: `+5V`, `5V_REG`, `+5V_PRI`, `-5V`, U2 OUT, D3-K, and C35–C37 (+2V5 to -2V5).
- 4.5 V: C41 VREFP to AVSS.
- 2.5 V class and below: everything else.

Rule applied: ≥16 V X5R/X7R on 5 V-class nets, ≥10 V on 2.5 V-class nets. Prefer JLC Basic parts.

## Proposed picks: passives (all JLC Basic unless marked)

| Line | Refs | Pick | LCSC | Notes |
|---|---|---|---|---|
| 1u 0603 | 18 (C1, C10, C12–C14, C17, C24, C28, C29, C31, C33, C35–C37, C40, C44, C45, C47) | Samsung CL10A105KB8NNNC, 50 V X5R | C15849 | covers every rail, including the 5 V across C35–C37 |
| 100n 0402 | C2–C8, C30, C50–C52 | Samsung CL05B104KO5NNNC, 16 V X7R | C1525 | |
| 100n 0603 | C21, C25, C32, C34, C38, C39, C42, C46 | Yageo CC0603KRX7R9BB104, 50 V X7R | C14663 | |
| 4.7u 0603 | C9 (STM32 VCAP_1, about 1.2 V) | Samsung CL10A475KO8NNNC, 16 V X5R | C19666 | MLCC ESR is well under 1 Ω |
| 2u2 0603 | C18, C22, C26 | Samsung CL10A225KO8NNNC, 16 V X5R | C23630 | C22 and C26 sit on -5V |
| 4.7u 0805 | C53, C54 | Samsung CL21A475KAQNNNE, 25 V X5R | C1779 | |
| 10u 0603, 2.5 V nets | C19, C20, C27 | Samsung CL10A106KP8NNNC, 10 V X5R | C19702 | |
| **10u, 5 V nets** | **C11, C15, C16, C23** | Samsung CL21A106KAYNNNE, 25 V X5R | C15850 | **footprint 0603 → 0805** (S6-002); no 16 V 0603 10u in Basic |
| **C41 VREFP** | C41 | Samsung CL21A226MAQNNNE, 22u 25 V X5R | C45783 | **value 10u → 22u**, about 10 µF effective at 4.5 V |
| **C43 VCAP1** | C43 | Samsung CL31A107MQHNNNE, 100u 6.3 V X5R | C15008 | **footprint 1210 → 1206**; VCAP1 is about 1 V above AVSS. No in-stock 1210 found |
| 15p C0G | C48, C49 | Samsung CL10C150JB8NNNC | C1644 | |
| 10k | R1, R2, R9–R14 | UniOhm 0402WGF1002TCE | C25744 | |
| 5k1 | R7, R8 | UniOhm 0402WGF5101TCE | C25905 | |
| 100k | R15–R18 | UniOhm 0402WGF1003TCE | C25741 | merges with the existing R35/R38–R40 line |
| **24 Ω** | R21–R24 | Ralec RTT0224R0FTH (Ext) | C159064 | **only 97 in stock** (4 per board). must stay 24 Ω ±1% (ADuM3160 p.12); do not use 22 Ω or 33 Ω |
| 3.3uH 0805 | L1–L4 | Sunlord MLZ2012M3R3HTD25 (Ext) | C404746 | 350 mA, 200 mΩ. L1 carries the whole +5V load; fine up to about 300 mA |

## Proposed picks: ICs, connectors, electromechanical

| Ref | Value | Pick | LCSC | Stock | Notes |
|---|---|---|---|---|---|
| U1 | STM32F446RETx | STM32F446RET6 | C69336 | 341 | $7.53 |
| U2 | TPS60403DBV | TPS60403DBVR | **none** | — | **Not on LCSC.** Use DigiKey/Mouser plus JLC global sourcing or consigned parts |
| U3 | ADS1299 | ADS1299IPAGR | C476817 | 222 | $46.80, the single biggest cost |
| U4 | TPS73225DBVT | TPS73225DBVR (TI) | C2758473 | 775 | DBVT → DBVR is reel size only. Skip the "-TP" clone C41348297 |
| U5 | TLV75733PDBV | TLV75733PDBVR | C485517 | 20 k | |
| U6 | TPS72325DBVT | TPS72325DBVR | C69932 | 11.9 k | **M3 die not listed on LCSC** (S5-003/S5-008). Either buy TPS72325DBVRM3 at DigiKey, or accept the undefined die and keep the 12.2 µF input caps |
| U7 | TMU3-0511 | **F-002 replacement, see below** | | | |
| U8 | USBLC6-2SC6 | ST USBLC6-2SC6 | C7519 | 35 k | genuine ST; skip the clones C2827654 and C3029034 |
| U9 | ADUM3160 | ADUM3160BRWZ-RL | C284149 | 8.2 k | |
| J1 | USB-C 16P | GCT USB4105-GF-A | C3020560 | 15 k | check the 16P footprint against the GCT drawing; LCSC text says "12P" |
| J2 | UART 1x03 | 2.54 mm 1x3 male header | C49257 | 175 k | |
| J3 | SWD 1x05 | 2.54 mm 1x5 male THT | tbd | | none found in stock by search; take it from the J5 MTP125 family or cut a 1x40 strip (C2337) |
| Y1 | 8 MHz | SX3B8.000F1210F30 (maker not shown by the API), CL 12 pF, ESR 300 Ω | C2901645 | 2.6 k | gm_crit ≈ 0.6 mA/V, under the F4 HSE Gm_crit_max of 1 mA/V but with little margin. Better: an 8 MHz 3225 crystal with ESR ≤ 100 Ω (DigiKey: Abracon ABM8, ECS-80-12-33) |
| SW1 | SW_Push | XKB TS-1187A-B-A-B | C318884 | 852 k | Basic |

## F-002: isolated DC-DC shortlist (replaces U7 TMU3-0511)

Load estimate on +5V:
- STM32F446 at 180 MHz: ≤ 100 mA
- ADuM3160 VDD2: about 10 mA
- ADS1299 AVDD/AVSS through the LDOs and the charge pump (×2): about 20 mA
- LEDs: about 6 mA

**About 140 mA worst case; about 60–80 mA typical.**

| Option | Spec | LCSC (stock) | Fit |
|---|---|---|---|
| **A. IF0505S-2WR3** (Mornsun-pattern, EVISUN on LCSC) | 4.75–5.25 V in (datasheet; the LCSC listing says 4.7), 5 V regulated, **400 mA / 2 W**, 3 kVDC, SIP 19.7×7 | C7465212 (150) | meets M-001 (≥ 300 mA, ≥ 1.5 kV). Low LCSC stock; Mornsun originals are at DigiKey/Mouser |
| B. IB0505LS-1WR3 | 4.75–5.25 V in, 5 V regulated, 200 mA / 1 W, 1.5 kVDC, SIP 19.6×6 | C5369607 (4.6 k, YLPTEC), C7465205 (2 k, EVISUN) | about 1.4× worst-case margin; **fails the ≥ 300 mA rule** in M-001 |
| C. IB0505S-1WR3 | 4.5–5.5 V in, regulated, 200 mA, **1 kV**, SIP 11.6×6 | C46641478 (208) | fails 1.5 kV and 300 mA |

Not on LCSC: TI UCC12050 (500 mW), ADI ADuM5020 (500 mW). Both are too small for 300 mA anyway.

Before P-002 is re-planned, check the datasheet of the chosen module for:
- pinout and footprint (the TMU3 SIP footprint must be replaced)
- recommended input cap, which must fit the USB 10 µF VBUS budget (4.9 µF used now)
- whether it needs a minimum load
- output ripple into U2/U4/U5

## Decisions (user, 2026-11-18)

1. **F-002:** use **IF0505S-2WR3** (400 mA, 3 kVDC). Next: get its datasheet (pinout, footprint, input cap, ripple) and re-plan P-002.
2. **S6-002:** apply every cap change. C11/C15/C16/C23 move to 0805 C15850. C43 moves to 1206 C15008. C41 becomes 22u 0805 C45783. After these, run F8 on the PCB again.
3. **U2 and U6:** buy TPS60403DBVR and TPS72325DBVRM3 at DigiKey and send them to JLC as consigned parts (or hand-solder them). S5-003 and S5-008 close once M3 is ordered.
4. **R21–R24:** ~~33 Ω~~ **reverted by review round 6 (T3F-001).** ADuM3160 p.12 requires 24 Ω ±1%; 33 Ω puts USB full-speed out of the 28–44 Ω window. Keep 24 Ω 0402 RTT0224R0FTH (Ralec C159064, 97 in stock), with DigiKey as fallback.

## Next

- **No-design-change lines:** write MPN, Manufacturer and LCSC with `edit_properties.py`. Dry run first.
- **Design changes:** run these through the kicad-review-loop with per-fix approval.
  - footprint and value changes (S6-002)
  - R21–R24 sourcing fields (value stays 24 Ω)
  - U7 swap
- **Still to pick:** J3 1x05 header, and optionally a lower-ESR Y1.

## Review round 6 notes (2026-11-18)

IF0505S-2WR3 datasheet facts:
- minimum load 40 mA (10%)
- Cout 10 µF recommended
- isolation capacitance 20 pF
- pinout 1 +Vin / 2 −Vin / 4 −Vout / 6 +Vout

This pinout differs from the TMU3, so the symbol swaps to the stock TMA-0505S. U10–U12 genuine TI parts are not at LCSC; buy them at DigiKey and consign them. See `.kicad-review/task3/FINDINGS.md`.
