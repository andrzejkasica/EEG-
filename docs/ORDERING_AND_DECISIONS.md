# EEG board — ordering rules and design decisions

This is the record of what to order where, what must not be substituted, and why the key design choices were made. **Read it before placing any order and before changing a part.**

- **Last updated:** 2026-11-18, at the end of Task 3 (commit `cac1f62` plus the follow-up commit).
- **Source of truth for part numbers:** the schematic symbol fields `MPN`, `Manufacturer`, `LCSC` and `BOM Comments`.
- **Evidence trail:** `.kicad-review/` (rounds 1–7) and `docs/superpowers/plans/2026-11-18-task3-bom-gaps.md`.

---

## 1. Ordering

### 1.1 Split: JLCPCB assembly vs DigiKey (consigned)
- **JLCPCB/LCSC** covers 40 of the 44 active BOM lines. They have LCSC codes in the schematic.
- **DigiKey** covers the 4 lines with no LCSC code: 6 parts per board. Buy them at DigiKey and either consign them to JLCPCB or hand-solder them.

| Ref | MPN | Qty per board | Why DigiKey |
|---|---|---|---|
| U2 | TPS60403DBVR (TI) | 1 | Not stocked at LCSC at all |
| U6 | **TPS72325DBVRM3** (TI) | 1 | Only the M3 (new die) orderable has a defined AVSS ramp and input-cap range (review S5-003/S5-008). The plain TPS72325DBVR can ship either die. |
| U10, U11, U12 | TPD4E1B06DCKR (**genuine TI**) | 3 | LCSC/JLC list only clones (see 1.2) |
| Y1 | TXC 7V-8.000MDDQ-T (DigiKey 887-7V-8.000MDDQ-TCT-ND) | 1 | Chosen for oscillator margin; not at LCSC |

**Optional DigiKey/Mouser item:** the Mornsun original IF0505S-2WR3 for U7, instead of the EVISUN clone at LCSC (C7465212). See 2.2 before you buy it.

Order spares of the small parts: at least 2 extra of U10–U12 and Y1.

### 1.2 Do NOT substitute

| Ref | Rule | Reason |
|---|---|---|
| R21–R24 | **24 Ω ±1% only.** Never 22 Ω or 33 Ω. | ADuM3160 datasheet p.12 requires 24 Ω ±1% series termination on D+/D− on both sides. Its driver impedance is 4–20 Ω, so 24 Ω puts the line exactly in the USB full-speed window of 28–44 Ω. A 33 Ω proposal was rejected in review round 6 (T3F-001). |
| U10–U12 | **Genuine TI TPD4E1B06DCKR only.** | These are the ESD parts on the patient electrode inputs, where leakage matters: TI specifies 0.5 nA max. Do not accept the TECH PUBLIC "-TP" or UMW parts. The UMW one is **unidirectional**, which is wrong for ±2.5 V electrode signals. |
| U6 | TPS72325DBV**R M3** | See 1.1. |
| U7 | A **regulated** 5 V-in isolated converter with pinout 1 +Vin / 2 −Vin / 4 −Vout / 6 +Vout | An unregulated module (the old TMU3-0511) can push +5V above the 5.5 V absolute maximum of U2, U4 and U5 at light load (F-002). |
| Y1 | 8 MHz, CL 10 pF, ESR ≤ 350 Ω, C0 ≤ 3 pF, 3225 4-pad | C48/C49 are sized for CL = 10 pF: C = 2 × (CL − 5 pF) = 10 pF. Any other CL needs new load caps. Check gmcrit < 1 mA/V. |
| C48, C49 | 10 pF **C0G** | Must match Y1's CL, and the dielectric must be C0G. |
| C55–C63 | **C0G** | Analog input filter and BIAS loop. X7R adds distortion and microphonics. |
| C11, C15, C16, C23, C73 | 10 µF, **≥ 16 V (25 V chosen), 0805** | These sit on 5 V-class rails. A 6.3 V/10 V 0603 part loses most of its capacitance at that bias (S6-002). |

### 1.3 Low-stock and lead-time watch (stock as of 2026-11-18; re-check before ordering)
- **R21–R24, Ralec C159064:** only 97 at LCSC, about 24 boards' worth. Fallback: buy 24 Ω 1% 0402 at DigiKey and consign.
- **U7, C7465212:** about 150 at LCSC.
- **U3 ADS1299IPAGR, C476817:** about 222 at LCSC, at about $47 each. It is the biggest cost item.
- **U1 STM32F446RET6, C69336:** about 341.

### 1.4 Not fitted (DNP) by default
- **C64–C72** (470 pF C0G): optional input common-mode caps.
- **R43** (120 Ω 2512): U7 dummy load. **Fit it only if** +5V at TP8 reads above 5.3 V with U1 held in reset, because U7's minimum load is 40 mA.

### 1.5 Not on the BOM but needed
- A USB-C cable.
- An SWD probe (3.3 V) for J3.
- An electrode cable that mates with the J4 1×10 2.54 mm header.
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
- **BIAS drive:** 1 MΩ with 10 nF in feedback, and 100 kΩ in series.
- **C41 VREFP: 22 µF.** The datasheet gives a 10 µF minimum and no maximum; 22 µF keeps at least 10 µF effective at 4.5 V bias. After enabling the reference, firmware waits about 300 ms.
- **C43 VCAP1: 100 µF**, with τ about 1 s. Firmware must wait until VCAP1 > 1.1 V before RESET; TP7 is there to measure it. See `docs/firmware/ads1299-power-up.md`.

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

### 4.3a U7.2 escape (Task 4.3, 2026-11-25)
Decision: extend the `U7_ESCAPE` rule area north (strip x 116.9–117.6, y 138.2–142.7) so the `GND_PRI` escape track from U7.2 may run 5.4 mm (instead of 6 mm) from U7.4 for about 3.6 mm. Reason: pin 1 blocks a westward escape and the fills are carved 6 mm from the opposite pad. Creepage stays above 6 mm around the slot. Rated isolation of IF0505S-2WR3 and ADuM3160 is far above the 5 V rails.
