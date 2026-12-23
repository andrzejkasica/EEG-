# EEG board — ordering rules and design decisions

This is the record of what to order where, what must not be substituted, and why the key design choices were made. **Read it before placing any order and before changing a part.**

- **Last updated:** 2026-12-23 (V2 layout on branch `V2`, section 4.6; sections 1 and 4.4–4.5 describe the ordered V1 board, tag `v1.0`). Before that 2026-12-21 (no JLC assembly: bare PCBs, all parts from LCSC except four lines, section 1.0; first build is 4-channel: U3 = ADS1299-4PAGR, section 2.4b). Before that 2026-12-17 (revision A fab files; JLC BOM basic parts only, section 1.0; via distances in 4.5).
- **Source of truth for part numbers:** the schematic symbol fields `MPN`, `Manufacturer`, `LCSC` and `BOM Comments`.
- **Evidence trail:** `.kicad-review/` (rounds 1–7) and `docs/superpowers/plans/2026-11-18-task3-bom-gaps.md`.

---

## 1. Ordering

### 1.0 Current split (2026-11-29, supersedes 1.1 where they differ)
- **2026-12-21, supersedes the JLC PCBA bullets below: no JLC assembly.** The user orders **bare PCBs** from JLC (Gerbers only, HASL, no stencil) and hand-solders every part. All parts come from LCSC via `hardware/fab/orders/LCSC_BOM_ALL.csv`, except four lines bought elsewhere: CL10A106KP8NNNC (C19/C20/C27), CGA3E1C0G2A103JT0Y0E (C63, any 10 nF C0G 0603 ≥ 25 V), and USB4105-GF-A (J1). **Y1 is bought at LCSC as YXC XL2EL89CMI-111YLC-8M (C42388155)** instead of the TXC 7V-8.000MDDQ-T (see 2.3). U3 ADS1299-4PAGR is bought at LCSC too (user, 2026-12-21). LCSC's MPN matches for U2 (TPS60403DBVR) and U10–U12 (TPD4E1B06DCKR, C840093) were checked by the user: genuine Texas Instruments. `EEG_JLC_BOM.csv` and `EEG_JLC_CPL.csv` are not used.
- **LCSC cart, ordered (2026-12-22, user confirmed the order is placed):**
  - **One complete board for now (user, to minimise cost):** U1 STM32F446RET6 ×1, U9 ADuM3160 ×1, U3 ADS1299-4PAGR ×1 (C2651574). Every other part is bought for 2 boards, so board 2 needs only U1, U9 and the 8-channel ADS1299 later.
  - **Substitutions in the cart:** C19/C20/C27 = Taiyo Yuden **TMK107BBJ106MA-T** (C386081, 10 µF 25 V X5R 0603) instead of CL10A106KP8NNNC. C63 = Murata **GRM1885C1H103JA01D** (C85973, 10 nF 50 V C0G 0603) instead of CGA3E1C0G2A103JT0Y0E. U2 = TPS60403DBVR C11338 (TI). Y1 = YXC C42388155.
  - **TME:** only J1 USB4105-GF-A ×2.
- **Thermal reliefs for hand-soldering (2026-12-21):** the 47 top-side parts JLC would have placed now connect to the top GND/GND_PRI pours through thermal spokes (footprint-level zone connection), like the other hand-soldered parts since iteration 3. C3.2, C4.2, C6.2 and C14.2 stay solid: with spokes they would get fewer than 2 (estimate). Details: `.kicad-review/handsolder/NOTES.md`.
- **JLCPCB Economic PCBA, top side, SMD only, basic parts only** (2026-12-17: no extended-part fee). Files: `hardware/fab/EEG_JLC_BOM.csv` and `EEG_JLC_CPL.csv` (66 parts, 22 lines). Gerbers: `hardware/fab/EEG_gerbers.zip`. Regenerate with `hardware/fab/jlc_bom_cpl.py`. Last regenerated 2026-12-17 from the revision A board (GND stitching, thermal reliefs on hand-soldered parts); Gerbers plotted with drill marks off (Edge_Cuts has no flashes). Pre-fab check: `.kicad-review/prefab/REVIEW.md`.
- **The user hand-solders the rest:** `hardware/fab/EEG_HAND_SOLDER.csv` (64 parts), i.e.:
  - the 11 JLC *extended* lines (decided 2026-12-17, saves the ~$34 extended fee; hot air): U1 STM32F446, U4, U5, U8 USBLC6, U9 ADuM3160, R21–R24, R25–R33, C55–C62, C63, L1–L4, D4. List in `EXTENDED_HAND` in `jlc_bom_cpl.py`. Buy them at LCSC by their LCSC code;
  - U3 ADS1299 (**2026-12-21: buy ADS1299-4PAGR at ti.com for the first board, see 2.4b.** History: LCSC stock was 0 on 2026-11-29, LCSC's own page showed In-Stock: 1 at $192.55 each on 2026-12-01 (the JLC catalog's 1,262 was wrong). Do not buy it at LCSC: get a TI sample or buy at TI/DigiKey/Mouser);
  - J1 USB4105-GF-A (LCSC C3020560 was 0 on 2026-11-29, now 12,768 on 2026-12-01; DigiKey/Mouser also fine);
  - all bottom-side parts (C31–C37, C39, C74, R9–R11, R14–R17, R38–R40, U10–U12);
  - through-hole parts U7, J2, J3, J4, J5 (Economic PCBA places SMD only);
  - U2, U6, Y1 (not at LCSC, see 1.1).
- **Parts to buy yourself (2026-12-17, 2 boards, 1 ADS1299):** `hardware/fab/orders/`, made by `hardware/fab/shopping_list.py`: one complete file per shop (LCSC, DigiKey, Mouser, TME, Farnell; all 26 hand-solder lines each, Western equivalents for LCSC-only brands) and `COMPARE.csv` to pick the cheapest shop per line. **Recommended split (price/stock check 2026-12-17, U3 changed 2026-12-21): `BUY_LCSC.csv` (21 lines incl. STM32) + `BUY_DIGIKEY.csv` (U2, U10–U12, Y1, J1) + U3 ADS1299-4PAGR ×1 at ti.com (`BUY_TI.csv`).** ICs, crystal and connectors: no spares (user decision). Summary: `orders/SHOPPING_LIST.md`.
- **Part changes on 2026-11-29 (schematic updated):** R21–R24 → UNI-ROYAL 0402WGF240JTCE, LCSC C270625 (Ralec C159064 out of stock; still 24 Ω ±1%). J4 → Megastar ZX-PZ2.54-2-10PZZ, LCSC C7501280 (2×10 straight male, gold).
- **Before ordering:** check the part rotations in JLC's placement preview (D1, D2, D3, SW1; U1, U4, U5, U8, U9 and D4 are now hand-soldered: check their pin 1 when you solder them), and choose **HASL** as the surface finish (decided 2026-12-17: the cheaper option, not ENIG; lead-free HASL if you want RoHS). HASL leaves domed pads on the 0.5 mm-pitch U1/U3: JLC places U1; for hand-soldering U3 use flux and drag-solder, then check for bridges.


### 1.1 Split: JLCPCB assembly vs DigiKey (consigned)
- **JLCPCB/LCSC** covers 40 of the 44 active BOM lines. They have LCSC codes in the schematic.
- **DigiKey** covers the 4 lines with no LCSC code: 6 parts per board. Buy them at DigiKey and either consign them to JLCPCB or hand-solder them.

| Ref | MPN | Qty per board | Why DigiKey |
|---|---|---|---|
| U2 | TPS60403DBVR (TI) | 1 | Not stocked at LCSC at all |
| U6 | **TPS72325DBVR** (TI; LCSC C69932) | 1 | Changed 2026-12-17: the TPS72325DBV**RM3** (new-die) orderable does not exist (TI lists only DBVR / DBVRG4), so either die may ship. S5-003 (ramp order) and S5-008 (legacy die: input cap 0.1–2.2 µF vs 12.2 µF here) accepted as LOW; see bring-up check in section 3. Now bought at LCSC. |
| U10, U11, U12 | TPD4E1B06DCKR (**genuine TI**) | 3 | LCSC/JLC list only clones (see 1.2) |
| Y1 | TXC 7V-8.000MDDQ-T (DigiKey 887-7V-8.000MDDQ-TCT-ND) | 1 | Chosen for oscillator margin; not at LCSC |

**Optional DigiKey/Mouser item:** the Mornsun original IF0505S-2WR3 for U7, instead of the EVISUN clone at LCSC (C7465212). See 2.2 before you buy it.

Order spares of the small parts: at least 2 extra of U10–U12 and Y1.

### 1.2 Do NOT substitute

| Ref | Rule | Reason |
|---|---|---|
| R21–R24 | **24 Ω ±1% only.** Never 22 Ω or 33 Ω. | ADuM3160 datasheet p.12 requires 24 Ω ±1% series termination on D+/D− on both sides. Its driver impedance is 4–20 Ω, so 24 Ω puts the line exactly in the USB full-speed window of 28–44 Ω. A 33 Ω proposal was rejected in review round 6 (T3F-001). |
| U10–U12 | **Genuine TI TPD4E1B06DCKR only.** | These are the ESD parts on the patient electrode inputs, where leakage matters: TI specifies 0.5 nA max. Do not accept the TECH PUBLIC "-TP" or UMW parts. The UMW one is **unidirectional**, which is wrong for ±2.5 V electrode signals. |
| U6 | TPS72325DBVR (TI only) | −2.5 V fixed negative LDO, pin-compatible SOT-23-5. The M3 suffix is not orderable; see 1.1. |
| U7 | A **regulated** 5 V-in isolated converter with pinout 1 +Vin / 2 −Vin / 4 −Vout / 6 +Vout | An unregulated module (the old TMU3-0511) can push +5V above the 5.5 V absolute maximum of U2, U4 and U5 at light load (F-002). |
| Y1 | 8 MHz, CL 10 pF, ESR ≤ 350 Ω, C0 ≤ 3 pF, 3225 4-pad | C48/C49 are sized for CL = 10 pF: C = 2 × (CL − 5 pF) = 10 pF. Any other CL needs new load caps. Check gmcrit < 1 mA/V. |
| C48, C49 | 10 pF **C0G** | Must match Y1's CL, and the dielectric must be C0G. |
| C55–C63 | **C0G** | Analog input filter and BIAS loop. X7R adds distortion and microphonics. |
| C11, C15, C16, C23, C73 | 10 µF, **≥ 16 V (25 V chosen), 0805** | These sit on 5 V-class rails. A 6.3 V/10 V 0603 part loses most of its capacitance at that bias (S6-002). |

### 1.3 Low-stock and lead-time watch (stock as of 2026-12-01, from the cdfer in-stock JLCPCB catalog dated 2026-12-01; the catalog can overstate LCSC's live stock, as it did for U3, so confirm on the LCSC page before ordering)
All 44 LCSC-coded lines in `EEG_JLC_BOM.csv` and `EEG_HAND_SOLDER.csv` were in stock on 2026-12-01. Stock is high except for these parts:
- **U7, C7465212:** **49** at LCSC (about 150 on 2026-11-18). The lowest on the list: order it with the PCBA, or buy the Mornsun original at DigiKey (see 2.2).
- **U3 ADS1299IPAGR, C476817** (8-channel; not bought for the first build, see 2.4b): LCSC page on 2026-12-01: In-Stock 1, $192.55 each ($186.51 at 30+). The JLC catalog said 1,262, which was wrong; the old "about $47" was out of date. Buy elsewhere (TI sample, TI store, DigiKey, Mouser). It is the biggest cost item.
- **U1 STM32F446RET6, C69336:** 910 (341 on 2026-11-18).
- **U4 TPS73225DBVR, C2758473:** 749.
- **L1–L4 MLZ2012M3R3HTD25, C404746:** 2,758.
- **C0G C55–C62, C1518204:** 282,420. **C63, C432938:** 5,911.
- **J1 USB4105-GF-A, C3020560:** 12,768 (0 on 2026-11-29).
- **R21–R24, C270625:** 51,948 (33,600 on 2026-11-29). **J4, C7501280:** 4,382.
- Not covered by this check: U2, U6, U10–U12 and Y1 have no LCSC code (DigiKey).

### 1.4 Not fitted (DNP) by default
- **C64–C72** (470 pF C0G): optional input common-mode caps.
- **R43** (120 Ω 2512): U7 dummy load. **Fit it only if** +5V at TP8 reads above 5.3 V with U1 held in reset, because U7's minimum load is 40 mA.

### 1.5 Not on the BOM but needed
- A USB-C cable.
- An SWD probe (3.3 V) for J3.
- An electrode cable that mates with the J4 **2×10** (20-pin) 2.54 mm header: odd pins 1–15 = CH1–CH8, 17 = REF, 19 = BIAS, all even pins GND (see the J4 decision below).
- Mounting hardware for the enclosure.

---

## 2. Key design decisions (with reasons)

### 2.1 Architecture
- **Bipolar ±2.5 V analog supply** for the ADS1299. It follows the TI ADS1299EEG-FE EVM (SLAU443B, Fig. 60). EEG signals are centred on 0 V, so they sit in the symmetric common-mode range.
- **USB-powered with full galvanic isolation.** This was chosen over TI's battery recommendation. The chain is:
  1. J1 USB-C
  2. U8 USBLC6 (ESD)
  3. U9 ADuM3160 for data, and U7 isolated DC-DC for power
  4. the isolated side: STM32, ADS1299, and the LDO chain
- The isolation is **functional, not medical-grade.** U7 is rated 3 kVDC and U9 2.5 kV; there is no 2×MOPP certification target (F-023). The board is not certified for patient use.
- **The SWD (J3) and UART (J2) headers are on the isolated, patient side.** Connecting a mains-powered PC through them bypasses the isolation. Use them only with no electrodes on a person, or through a USB isolator.
- **GND and GNDA are merged** on the isolated side. ADS1299 §12.1 makes the split optional. This is the one intentional ERC warning.

### 2.2 U7: isolated DC-DC (F-002, closed in round 6)
- **Chosen part:** IF0505S-2WR3. Regulated, 4.75–5.25 V in, 5 V / 400 mA out, 3 kVDC, isolation capacitance 20 pF.
- **Rejected:**
  - TMU3-0511: unregulated, so it could overvolt the LDOs.
  - TRN 3-0511: a 9 V-nominal input module.
  - IB0505LS-1WR3: only 200 mA, which fails the ≥ 300 mA margin rule.
- **Symbol and footprint:** KiCad stock `TMA-0505S` symbol and footprint. The pinout differs from TMU3, so the symbol was swapped, not just the footprint. Doing only one of them would reverse the input polarity.
- **Known limits:**
  - minimum load 40 mA (R43 is the fallback);
  - out of spec below 4.75 V of VBUS;
  - hot-plug is "not supported" per its datasheet, so scope the rails during plug-in at bring-up;
  - the EVISUN part is a clone, and the Mornsun original's datasheet has not been checked.
- **The 5 V caps around U7:**
  - C53 4.7 µF is the module's Cin, and also part of the 10 µF USB VBUS budget (4.9 µF used).
  - C73 10 µF is the recommended Cout.
  - Do not add the datasheet's EMC filter, because it would exceed the VBUS budget and add Y-capacitance.

### 2.3 Clock (Y1)
- **2026-12-21: Y1 = YXC XL2EL89CMI-111YLC-8M (YSX321SL series, LCSC C42388155).** 8 MHz, CL 10 pF, ESR ≤ 180 Ω, C0 ≤ 3 pF, drive level ≤ 200 µW, ±10 ppm, −40…+85 °C. Same 3225 land pattern (1.4 × 1.2 mm pads, 0.8/0.5 mm gaps) and pinout (1/3 crystal, 2/4 GND) as the footprint, so C48/C49 stay 10 pF. gmcrit = 4 · 180 Ω · (2π · 8 MHz)² · (13 pF)² ≈ 0.31 mA/V < 1 mA/V. Fallback at LCSC: Yajingxin TAXM8M4RDBCCT2T (C400090, ESR 250 Ω, gmcrit ≈ 0.43 mA/V). The schematic still names the TXC part; the order files override it (`shopping_list.py` ORDER_OVERRIDE).
- **Criterion:** ST AN2867. gmcrit = 4·ESR·(2πf)²·(C0+CL)² must be below Gm_crit_max = 1 mA/V (STM32F446 DS, HSE table). That limit already includes ST's safety margin.
- **TXC 7V-8.000MDDQ-T:** worst case 0.60 mA/V.
- **Rejected:**
  - ECS-80-12-33-JGN: 1.17 mA/V, fails.
  - ABM3B: 5×3.2 mm, needs a footprint change.
  - ECS-80-8-30BQ: out of stock until 2027-03.
- The round-1 rule of thumb "ESR ≤ 60 Ω" was dropped, because no 8 MHz 3225 part meets it.

### 2.4 Analog front end (Step 3)
- **Electrode inputs:** 4.99 kΩ series resistors plus 4.7 nF C0G to SRB1_F, with TPD4E1B06 ESD protection.
- **Shared reference:** IN1N–IN8N are tied to SRB1.
- **BIASIN (U3.62) is tied to the bias electrode E_BIAS** (electrode side of R35, so the 100 kΩ patient-current limit stays in every path; added 2026-11-29). It lets firmware measure the bias electrode on a channel (CONFIG3.BIAS_MEAS = 1, CHnSET.MUX = 010) and reroute the bias drive to another electrode if the bias electrode falls off (MUX = 110/111). Leave BIAS_MEAS = 0 and avoid those MUX codes in normal use.
- **BIAS drive:** 1 MΩ with 10 nF in feedback, and 100 kΩ in series.
- **C41 VREFP: 22 µF.** The datasheet gives a 10 µF minimum and no maximum; 22 µF keeps at least 10 µF effective at 4.5 V bias. After enabling the reference, firmware waits about 300 ms.
- **C43 VCAP1: 100 µF**, with τ about 1 s. Firmware must wait until VCAP1 > 1.1 V before RESET; TP7 is there to measure it. See `docs/firmware/ads1299-power-up.md`.

### 2.4b First build is 4-channel: U3 = ADS1299-4PAGR (user decision 2026-12-21)
- **Why:** the 8-channel ADS1299IPAG/IPAGR is out of stock at ti.com (2026-12-18) and costs far more elsewhere (LCSC $192, DigiKey PL 401.80 PLN). The ADS1299-4PAGR was in stock at ti.com for $40.56. The first board is for proving the hardware, measuring noise and writing firmware; 4 channels are enough for that.
- **No board or schematic change.** ADS1299-4, -6 and ADS1299 share the TQFP-64 package and pinout (SBAS499C pin table). The schematic stays the 8-channel design (U3 MPN ADS1299IPAGR); only the order files (`shopping_list.py` ORDER_OVERRIDE) buy the -4.
- **Plan:** board 1 gets the ADS1299-4. Board 2 stays without U3 until the 8-channel ADS1299 is bought, so no TQFP-64 has to be desoldered.
- **CH5–CH8 on the -4:** these pins (1–8) are documented as inputs only on the -6/ADS1299. On this board they stay wired to J4 through their filters and ESD parts, which are fitted on both boards. Leave J4 pins 9, 11, 13 and 15 unplugged. The datasheet's "tie unused inputs to AVDD" can't be done without cutting traces, and the -4 has no channel behind those pins.
- **Firmware:** read NU_CH from the ID register (ID & 0x1F = 0x1C on the -4, 0x1E on the ADS1299), use n channels everywhere, and read 3 + 3·n bytes per DRDY (15 on the -4, 27 on the ADS1299). On the -4, CH5SET–CH8SET and the bit 4–7 parts of BIAS_SENSP/N, LOFF_SENSP/N and LOFF_FLIP read 0 (Table 11 notes): do not write or verify them. See `docs/firmware/ads1299-power-up.md`.
- **BIAS loop:** C63 = 10 nF is sized for 8 channels in BIAS_SENSP/N. With 4 the loop has more phase margin, so nothing changes.

### 2.4a USB ESD channel order (U8, Task 4.2)
- **U8 channels are swapped:** D− on U8.1 and D+ on U8.3, with UD− on U8.6 and UD+ on U8.4 (labels only; the two channels are electrically identical and the nets keep their names). This was decided on 2026-11-24 during placement, because with the original order D+/D− and UD+/UD− each needed an extra layer change.
- J1's contacts still run D−, D+, D−, D+, so one B.Cu tie hop at J1 is unavoidable (see the Task 4 plan, Task 4 Step 1).
- **Open for the order:** the board has no fiducials (analyzer FD-001), and U1 and U3 have 0.5 mm pitch. Confirm with JLCPCB assembly before ordering.

### 2.5 Sourcing conventions
- Use JLC **Basic** parts where possible (no feeder fee). Samsung CL-series MLCCs and UNI-ROYAL 0402 resistors.
- Every part carries `MPN`, `Manufacturer`, and `LCSC` where one exists.
- Datasheets live in `docs/datasheets/` but are **not in git**; only `manifest.json` is tracked. To re-download: `python3 <kicad-happy>/skills/lcsc/scripts/sync_datasheets_lcsc.py hardware/EEG_Kicad_Project/EEG_Kicad_Project.kicad_sch --output docs/datasheets`.
- **Hand-picked datasheets** are not in the manifest. Their sources:

  | File | Source |
  |---|---|
  | `ads1299_datasheet.pdf` | TI ADS1299 (SBAS499), ti.com |
  | `ADS1299_EEG_KitDemo.pdf` | TI ADS1299EEG-FE user guide (SLAU443), ti.com |
  | `rm0390-…pdf` | ST RM0390, STM32F446 reference manual, st.com |
  | `tlv757p_datasheet.pdf` | TI TLV757P, ti.com |
  | `TRN3.pdf` | Traco TRN 3, tracopower.com. Historical; this part was rejected. |

---

## 3. Bring-up checks that come from these decisions
1. **U7 light load:** hold U1 in reset and measure +5V at TP8. It must be ≤ 5.3 V, or else fit R43.
2. **USB plug-in:** scope +5V_PRI and +5V. There must be no overshoot above 5.5 V; note any VBUS dips below 4.75 V.
3. **VCAP1 (TP7):** confirm it passes 1.1 V before the firmware issues RESET to the ADS1299.
4. **HSE:** confirm HSERDY sets within the firmware timeout across the operating temperature range.
5. **USB:** check enumeration at full speed through the isolator, on several hosts and cables.
6. **−2V5 (U6 TPS72325DBVR, either die):** scope −2V5 and +2V5 at power-up (no overshoot past GND, AVDD−AVSS ≤ 5.5 V) and −2V5 under load (no oscillation, ripple). If it misbehaves, remove C16 (10 µF) so U6's input sees only C22 (2.2 µF), the legacy die's range.

### 4.3a U7.2 escape (Task 4.3, 2026-11-25)
Decision: extend the `U7_ESCAPE` rule area north (strip x 116.9–117.6, y 138.2–142.7) so the `GND_PRI` escape track from U7.2 may run 5.4 mm (instead of 6 mm) from U7.4 for about 3.6 mm. Reason: pin 1 blocks a westward escape and the fills are carved 6 mm from the opposite pad. Creepage stays above 6 mm around the slot. Rated isolation of IF0505S-2WR3 and ADuM3160 is far above the 5 V rails.

### 4.4 Re-layout around the ADS1299 (2026-11-28)
Reviewed against the ADS1299 datasheet (§11, §12) and two reference designs in `docs/reference_designs` (TI ADS1299EEG-FE SLAU443B, OpenBCI Cyton).
- **J4 is now a 2×10 header** (`PinHeader_2x10_P2.54mm_Vertical`). Odd pins 1–15 = CH1–CH8, 17 = REF, 19 = BIAS; all even pins = GND, which matches TI J6's GND-interleaved connector and gives cable shields a return. MPN/LCSC: Megastar ZX-PZ2.54-2-10PZZ, C7501280 (2026-11-29).
- **Supply decoupling caps sit on the bottom, directly under U3**, as both reference designs do: C31–C37 and C39. ESD parts U10–U12 are also on the bottom, next to the J4 pads. **These 11 parts are hand-soldered by the user.** Exclude them from the JLC assembly order and CPL, or order bottom-side assembly.
- **On top, without vias:** the VCAP1, VCAP2, VCAP4 and VREFP caps face their pins on the north side. The VCAP3 caps, the bias feedback parts and the CLKSEL resistor are on the south side.
- **In2 under U3 is one solid AVSS (−2V5) area** (x 152–164.9, y 116.5–143). +2V5 under the chip is fed from a B.Cu pour (`B_U3_2V5`). The input section east of x 164.9 has GND on both inner layers.
- **Input lanes:** one lane per J4 row, 2.54 mm pitch. Each runs J4 → R (4.99 kΩ) → C to GND (470 pF) → C to SRB1 (4.7 nF), then fans in at 45° to the U3 pins. SRB1_F is collected on a B.Cu bus at x = 170.
- All copper (tracks and vias) was ripped up for a clean re-route. The snapshot from before the rip-up is in `.kicad-review/snapshots/pre-ripup-2026-11-28/`, and the scripts are in `.kicad-review/ripup/scripts`.

### 4.5 STM32 pin remap and SPI-area layout (2026-11-28, user-approved)
Reason: with the old pin assignment, the J2/J5 header lines and the ADS control lines crossed the SPI bundle, which forced many layer changes. The remap makes the U1→U3 bundle a single top-layer ribbon.
- **ADS1299:** PWDN PB12→**PB2** (BOOT1, held low by R18). CS PA4→**PC4**. DRDY PC4→**PA3**. RESET PB1, START PB0 and SPI1 PA5/6/7 are unchanged.
- **J2 (debug UART):** USART3 PB10/PC5 → **USART1 PA9 TX / PA10 RX**. **J2.1 = RX, J2.2 = TX** (swapped).
- **J5:** I2C1 PB6/PB7 → **I2C3 PA8 SCL / PC9 SDA**. USART2 PA2/PA3 → **USART6 PC6 TX / PC7 RX**, with **J5.5 = RX and J5.6 = TX** (swapped). PA0_WKUP is unchanged.
- **Firmware and CubeMX updated 2026-11-29:** `firmware/firmware.ioc` (the only .ioc; the old `hardware/MX_Files` copy and the empty `firmware/Stm32Project` template were removed) uses the new pins; code regenerated into `firmware/` (STM32CubeIDE project, FW_F4 1.28.3). Added: SWD on PA13/PA14, HAL timebase on TIM6 (SysTick left to FreeRTOS), SPI1 TX DMA (DMA2 Stream3; HAL needs it for master RX DMA). `docs/firmware/ads1299-power-up.md` is already updated.
- **SPI routing:**
  - MOSI and MISO hop to the bottom layer at U1 and come back up at U3 (4 vias). STM32 SPI1 has MISO between MOSI and SCK, while the ADS1299 has SCK between MOSI and MISO, so one crossing is unavoidable.
  - Pull resistors are kept. R15–R17, R38 and R14 form a via ladder on the bottom side. R39 and R40 sit at the MOSI/MISO hops. R18 and R12 are on top.
  - R9–R11 (GPIO2–4) are separate resistors on the bottom side, at 1 via each.
  - Bottom-side hand-solder list is now: C31–C37, C39, C74, U10–U12, R9–R11, R14–R17, R38–R40, TP6.
- **SPI reference planes (A″, 2026-11-28):**
  - In2 under the SPI area is GND (zone `In2_SPI_GND`, x 142.85–151.95, y 118.75–132.25, priority 3). The bottom-layer MOSI/MISO tracks therefore run over GND, not +3V3.
  - Non-GND via holes are kept ≥1.0 mm from the SCK/MOSI/MISO centrelines. Exceptions (hole centre to track centreline, measured 2026-12-17 on the board with the iteration-3 SPI clean-up):
    - At the U1 pin escape, the MISO hop (143.85, 121.25) is 0.64 mm from SCK and 0.58 mm from MOSI (0.5 mm before the 2026-12-02 fixes). This is unavoidable at a 0.5 mm pin pitch.
    - The MOSI hop at U1 (145.05, 120.75) is 0.80 mm from ADS_CS (was 0.5 mm).
    - The CS pull via (146.8, 124.9) is 0.90 mm from SCK.
    - The SCK via (145.9, 126.6) is 0.90 mm from ADS_CS.
  - DRDY no longer passes the SCK via; it is 1.2 mm away.
  - **User edit 2026-12-21:** RESET, START, DRDY, GPIO3 and MISO jog away from the via holes in front of U3, and the MOSI hop moved to (150.9, 126.55). Closest control-line track to a foreign via hole went from 0.50 to 0.65 mm (centre to centreline), so the tracks now pass beside the 1.0 mm plane holes instead of over their edges. U7 ground escapes widened: pin 4 to 0.5 mm, pin 2 to 0.4 mm. DRC 0, parity 0; Gerbers regenerated.
  - GND return vias at the layer changes:
    - U1 side: GND via (146.05, 121.45), 1.22 mm from the MOSI hop and 2.21 mm from the MISO hop.
    - U3 side: a GND via 0.74 mm from the MISO hop (147.4, 131.25), and one 0.97 mm from the MOSI hop (150.9, 126.55; moved 2026-12-21).
  - The R15 CS pull-up is fed +3V3 by a bottom-layer track to a via outside the corridor.
  - C4 is routed straight to U1 pins 19 and 18.

### 4.6 V2: Signal/GND/GND/Signal (2026-12-23, branch `V2`, not ordered)
V1 (tag `v1.0`, S-G-P-S) is the ordered board. It is built first and measured for noise as the baseline. V2 uses the same schematic and components and the same JLC04161H-7628 stackup.
- **In2 is solid GND / GND_PRI**, like In1. This removes the In2 power zones and the `In2_SPI_GND` patch. Tracks on both outer layers now reference an unsplit GND plane.
- **Rails on the outer layers:**
  - B.Cu pours `B_PWR_3V3`, `B_PWR_5V` and `B_5V_PRI`, with thermal reliefs for hand-soldering.
  - -2V5: B.Cu trunk `B_PWR_N2V5` from U6 to two vias at y 143.45, then F.Cu only: `F_N2V5_S` (south capacitors), `F_U3_N2V5` (under the U3 body) and `F_N2V5_N` (north capacitors), joined through pins 57/58, 20 and 32.
  - +2V5: one B.Cu strip `B_PWR_2V5` from its source under U3 to the north pins, with vias between the pin rows and the capacitors.
- **U3 decoupling on top (user request 2026-12-23, after TI's ADS1299 layout figure):** C31-C37, C39 and C74 moved from B.Cu to F.Cu, next to their pins; C41-C43, C45, C46, C63, R13 and R34 shifted to make room.
  - No supply or signal via is under the U3 body or pads; only GND vias are. In1 and In2 have no foreign holes there. B.Cu under U3 is GND except the +2V5 strip.
  - +2V5 pins to nearest capacitor: 2.2-2.7 mm on one layer (before: 4.0-4.3 mm through vias).
  - Accepted cost: C41 (22 uF, VREFP) is 5.4 mm from its pin instead of 3.2 mm, C45 (1 uF, VCAP3) 5.2 mm instead of 2.5 mm. The 100 nF C42 and C46 stay at 2.2-2.3 mm.
  - C42's -2V5 return crosses under the VREFP track on B.Cu, (158.02, 119.4) to (160.75, 119.4).
  - V2 bottom-side parts are now only U10-U12, R9-R11, R14, R17, R39 and R40.
- **SPI:** the MISO hop at U1 moved inside the footprint, to (141.4, 121.25), so MOSI and SCK no longer pass its plane hole. The MOSI hop at U3 is at (150.9, 126.45). This supersedes the MISO and MOSI hop distances in 4.5.
- **SPI/ADS control pull resistors on top (user request 2026-12-23):** R15 (CS), R16 (START), R38 (SCK) and test point TP6 (SCLK) moved from B.Cu to F.Cu, so SCK, CS and START have no vias. R15 and R16 sit between the CS and START tracks (pitch widened to 1.4 mm). Still on the bottom: R39/R40 on the MOSI/MISO bottom tracks (two vias each, needed for the U1/U3 pin-order crossing) and R17 (RESET, one via).
- **Hand soldering (user request 2026-12-23):** the top GND pours connect solid by default, so 20 parts got a footprint-level thermal relief (C31-C34, C39, C64-C72, D4, R43, U4, U5, U8, U9). GND pads still solid: C3.2, C4.2, C6.2, C14.2 (too few spokes otherwise), Y1.4, TP4, U3.51 and five U1 pins. All vias are tented and at least 0.18 mm from every SMD pad. V1 has the solid pads on C64-C72, D4, R43, U4, U5, U8 and U9. Check: `.kicad-review/v2/viapads.py`.
- **Plane holes:** every critical track (electrodes, SRB1, BIAS, VREF/VCAP, SPI/ADS control, crystal, USB) clears the plane holes of other nets by at least 0.10 mm, copper edge to hole edge. E_BIAS runs on F.Cu all the way from U3.62 to J4 (between the C63 pads, no via), with GND copper between it and BIASOUT. V1's worst was -0.02 mm. Check: `.kicad-review/v2/critholes.py`.
- **DC drop** at assumed worst-case loads: at most 2.0 mV (+3V3, 0.57 A) and at most 0.6 mV on +/-2V5. Check: `.kicad-review/v2/pourdrop.py`.
- **Placement options compared for U3:** (A) capacitors closest to the pins: no room for the +2V5 vias outside the chip; (B) C41 kept beside the pins: the -2V5 return goes round the chip corner; (C, chosen) A with the supply rows moved out 0.3-0.45 mm.
- **U7 input (user edit 2026-12-23):** the +5V_PRI via at C53 and the GND_PRI via between C53 and U7 are removed. The B.Cu pour feeds U7.1 directly, and the C53 loop to U7 pins 1/2 stays on F.Cu. A second GND_PRI via at (116.35, 138.0) backs up the one at (117.2, 137.6).
- **Isolation rule:** still 6 mm across the barrier. The condition now needs a real second item, which stops KiCad drawing 6 mm outlines round every USB-side item. It catches the same violations as before.
- **Revision B (2026-12-23, layout approved by the user):** the title blocks and the bottom silkscreen say REV B ("EEG ADS1299 8CH  REV B  2026-12", moved to (142.75, 153.5), clear of via holes). On this branch `hardware/fab/EEG_gerbers.zip` is the **V2 / rev B** package; the ordered V1 / rev A package is in tag `v1.0`. Plotted with the same commands as V1 (`.kicad-review/prefab/BASELINE.md`), drill marks off, pours confirmed current by a full refill. DRC 0, unconnected 0, parity 0.
- **Silkscreen (2026-12-23):** no reference is under a part, on a pad or cut by a via hole, and each sits by its own part. C42, C74, C35, C46 and C26 have leader lines. Corrected: `C42` was printed on C43; the J4 filter column is C55..C62 (C63 is at U3). C26 and R2 are now labelled. Scripts: `.kicad-review/v2-silk/` (`silk_place.py` places, `silk2.py` checks).
- **Not regenerated for V2:** `EEG_JLC_BOM.csv`, `EEG_JLC_CPL.csv` and `EEG_HAND_SOLDER.csv` still describe V1 positions and sides. Do not use the CPL for V2. The parts to buy are the same.

### 4.7 V2: SPI2 pins, SPI without vias (2026-12-23, merged into `V2` from `V2-spi2`, not ordered)
- **Reason:** on SPI1 the STM32 pin order (MOSI, MISO, SCK) does not match the ADS1299 (MOSI, SCK, MISO), so MOSI and MISO needed two vias each.
- **STM32 pins:** MOSI PB15 (36), SCK PB10 (29), MISO PC2 (10), PWDN PB14 (35), RESET PB13 (34), CS PB12 (33), START PB2 (28, BOOT1, held low by R16). DRDY stays on PA3 (17). Now free: PA5, PA6, PA7, PC4, PB0, PB1. Net names are `SPI2_*` (renamed 2026-12-23, copper unchanged).
- **Firmware (done 2026-12-23):** `firmware.ioc` and the CubeMX code on this branch use the V2 pins (SPI2 at 2.25 MHz, RX DMA1 Stream3, TX DMA1 Stream4). It compiles; not run on hardware. V1 firmware is in tag `v1.0`. The EXTI entry for DRDY in the .ioc was incomplete (`SH.GPXTI3.ConfNb=0`), so a regeneration silently removed the interrupt and made it rising-edge; fixed here, **still present in the V1 .ioc**.
- **Routing:** MOSI, MISO, SCK, CS, RESET and PWDN are on F.Cu only. START and DRDY hop to B.Cu once (two vias each). Longest SPI track: MOSI 31 mm.
- **Placement:** all SPI/ADS pull resistors are on top. Y1, C1-C3, C48 and C49 moved by up to 2.5 mm so MISO can pass between the crystal and C3. TP5 and TP6 sit on their tracks. Bottom-side parts: U10-U12, R9-R11, R14. This replaces the SPI routing and bottom-side list in 4.6.
- Scripts: `.kicad-review/v2-spi2/`.

### 4.8 V2 schematic redraw (2026-12-23)

- **Drawing only:** same parts, IDs and net names. The netlist matches the previous one pin for pin (127 nets, 149 parts), ERC 0, schematic parity 0, board file unchanged.
- **Overview page:** the sheets are now wired through sheet pins. The global labels on those wires keep the board net names (`ADS_CS`, not `/ADS_CS`). Do not delete them.
- **ADS1299 module:** `analog_in.kicad_sch` has 8 sheet pins and no global labels. To reuse it, add it as a sheet in another project that has `+2V5`, `-2V5`, `+3V3` and `GND`.
- **GNDA symbols removed:** GNDA was already tied to GND, and the board has only GND.
- Generator and netlist comparison: `.kicad-review/v2-sch/` (`draw.py`, `cmp.py`). Do not run `draw.py` over later hand edits, it redraws the sheets.
