# FINDINGS — Round 6 (Task 3), iteration 1

Scope: T3-1 to T3-6. Counts: CRITICAL 0 · HIGH 1 · MEDIUM 3 · LOW 2 · INFO 6.
The Orchestrator spot-checked the T3F-001 quote (ADuM3160 Rev. D text, line 530) and the T3F-006 40 mA minimum load (IF datasheet model table).

## T3F-001 [HIGH] USB — T3-4 (R21–R24 → 33 Ω) violates ADuM3160; keep 24 Ω ±1%
- **Source:**
  - ADuM3160 Rev. D p.12: "the D+ and D− lines on each side of the device require a 24 Ω ± 1% series termination resistor".
  - Table 1 p.3: ZOUTH is 4–20 Ω.
  - USB 2.0 §7.1.1.1: ZDRV must be 28–44 Ω.
- **Evidence:**

  | Series R | Total (4–20 Ω + R) | Result |
  |---|---|---|
  | 24 Ω | 28–44 Ω | fits the window exactly |
  | 33 Ω | 37–53 Ω | too high |
  | 22 Ω | 26–42 Ω | too low |

  The ADuM3160 has no internal series termination (p.11). U8 placement is correct.
- **Fixability:** mcp-approval (fields only)
- **Suggested fix:** reject T3-4 and keep 24 Ω 1%. Source it from one of:
  - (a) 0402 RTT0224R0FTH, Ralec, C159064 (97 in stock), or DigiKey.
  - (b) 0603 RS-03K24R0FT C321811 (4.2k) or Yageo AC0603FR-0724RL C144676 (2.7k). Needs the `R_0603_1608Metric` footprint and F8.
- **Risk:** at 33 Ω, the USB full-speed signal is out of spec.

## T3F-002 [INFO] Power — T3-1 C11/C15/C16/C23 → 0805 CL21A106KAYNNNE C15850: go
- The caps see 5 V class; C23 can see up to −5 V via D3 transients. 25 V X5R is OK and the footprint exists.
- **Fix:**
  - Footprint `Capacitor_SMD:C_0805_2012Metric`
  - MPN `CL21A106KAYNNNE`, Manufacturer `Samsung Electro-Mechanics`, LCSC `C15850`
  - Value stays `10u`.
  - F8 afterwards.

## T3F-003 [INFO] Analog — T3-2 C41 → 22u CL21A226MAQNNNE C45783: go (already 0805)
- **Evidence:**
  - ADS1299 pin table p.7: "minimum 10-µF" on VREFP, with no maximum.
  - 4.5 V across the cap.
  - The 22u part keeps about ≥10 µF effective at that bias.
  - Reference start-up is 150 ms typical; a bigger cap lengthens it.
- **Fix:**
  - Value `22u`
  - MPN `CL21A226MAQNNNE`, Manufacturer `Samsung Electro-Mechanics`, LCSC `C45783`
  - No footprint change.
  - Firmware note: wait about 300 ms after PD_REFBUF=1.

## T3F-004 [INFO] Analog — T3-3 C43 → 1206 CL31A107MQHNNNE C15008 (6.3 V): go
- **Evidence:**
  - Datasheet: "Connect a 100-µF capacitor to AVSS".
  - VCAP1 is a band-gap node. It must exceed 1.1 V before RESET, and it is at most AVDD−AVSS+0.3 V. 6.3 V is OK.
  - τ is about 1 s; TP7 is there to check it.
- **Fix:**
  - Footprint `Capacitor_SMD:C_1206_3216Metric`
  - MPN `CL31A107MQHNNNE`, Manufacturer `Samsung Electro-Mechanics`, LCSC `C15008`
  - Value stays `100u`.
  - F8 afterwards.

## T3F-005 [MEDIUM] Power/Library — T3-5 U7: TMU3 symbol pins (1 −Vin, 2 +Vin, 3 −Vout, 4 +Vout) don't match IF0505S-2WR3
- **Evidence:**
  - The IF0505S-2WR3 pinout (datasheet p.4) is 1 +Vin, 2 −Vin, 4 −Vout, 6 +Vout.
  - Pitch 2.54 mm, hole ⌀1.0 mm, body 19.65×7.00×10.16 mm.
  - Swapping only the footprint would reverse the input polarity.
  - Stock symbol `Converter_DCDC:TMA-0505S` has the same pin names and positions as TMU3, so there is zero re-wiring.
  - Stock footprint `Converter_DCDC_TRACO_TMA-05xxS_12xxS_Single_THT` has pads 1/2/4/6, drill 1.0 mm, and matching length.
- **Fixability:** mcp-approval
- **Fix:**
  - Swap U7's lib_id to `Converter_DCDC:TMA-0505S`.
  - Footprint: the TMA footprint above.
  - Value and MPN `IF0505S-2WR3`, Manufacturer `EVISUN`, LCSC `C7465212`.
  - Datasheet: the LCSC URL.
  - Description: `2W isolated regulated DC/DC, 4.75-5.25V in, 5V 400mA out, 3kVDC, SIP (pins 1,2,4,6)`.
  - Expected netlist: U7.1 +5V_PRI, U7.2 GND_PRI, U7.4 GND, U7.6 +5V.
  - F8 afterwards.
  - If you buy the Mornsun original instead, re-verify its pinout.
- **Risk:** medium (polarity). Verify via the netlist.

## T3F-006 [MEDIUM] Power — IF0505S-2WR3 minimum load is 40 mA (10%); light-load regulation is unspecified
- **Evidence:**
  - Model table: 400/40 mA. Load regulation is specified only from 10% to 100% load.
  - Usage note: add a 5–10% dummy load if the load can fall below 10%.
  - Typical load is 60–80 mA, but the reset or idle state may be below 40 mA.
  - Worst-case output within spec is about 5.38 V, against the 5.5 V limit of U2/U4/U5.
- **Fixability:** mcp-approval (DNP part) plus bring-up check.
- **Fix:**
  - Add a DNP dummy load on +5V–GND: about 120 Ω (2×240 Ω 1206, or 1×120 Ω 2512).
  - At bring-up, measure TP8 with U1 in reset. Populate only if +5V > 5.3 V.

## T3F-007 [MEDIUM] Power — module output cap 2 µF vs datasheet 10 µF
- **Evidence:**
  - The datasheet recommends Cout 10 µF/16 V for a 5 V output; maximum capacitive load is 2400 µF.
  - The isolated side holds about 216 µF.
  - Ripple is 100–150 mVp-p at 240 kHz.
  - U5 sits directly on +5V with no LC filter.
- **Fixability:** mcp-approval
- **Fix:**
  - Add a new 10u 0805 CL21A106KAYNNNE (C15850) on +5V/GND at U7 +Vout, using the next free C reference.

## T3F-008 [LOW] Power — input range is 4.75–5.25 V (not 4.7); hot-plug "not supported"; Mornsun datasheet not verified
- **Evidence:**
  - Out of spec below 4.75 V of VBUS.
  - Input current is 580 mA at full load, 6 mA at no load.
  - Isolation capacitance 20 pF, 3 kVDC, efficiency 66–70%.
- **Fixability:** info-only
- **Fix:**
  - Correct the decisions doc.
  - At bring-up, scope +5V_PRI and +5V during cable plug-in.
  - Re-verify everything if the Mornsun original is bought.

## T3F-009 [LOW] Footprint — TMA body/courtyard is about 1 mm shallower than the IF body (7.0 mm)
- Pads and drill are correct; only the courtyard, silk and 3D model are affected.
- **Fixability:** manual / info-only
- **Fix, either:**
  - (a) keep the stock footprint plus a ≥1.5 mm keep-out on the non-pin face; or
  - (b) build a custom `EEG_custom.pretty` footprint after checking a physical sample.

## T3F-010 [INFO] USB power — VBUS budget unchanged
- C53 4.7u is the module's Cin. Do not add the datasheet's EMC filter, because it would push VBUS capacitance to the 10 µF limit and add Y-capacitance across the barrier.
- Layout: place C53 at U7 pins 1/2.

## T3F-011 [INFO] Sourcing — T3-6: genuine TI TPD4E1B06DCKR is not at LCSC/JLC; pinout matches
- **Evidence:**
  - Only clones are listed: TECH PUBLIC C2923390, and UMW C19723972, which is *unidirectional* and must not be used.
  - The TI DCK pinout is identical to the current symbol.
- **Fixability:** mcp-approval (fields)
- **Fix:**
  - U10–U12: MPN `TPD4E1B06DCKR`, Manufacturer `Texas Instruments`. Clear LCSC.
  - Add a BOM comment: DigiKey, consigned.

## T3F-012 [INFO] Housekeeping
- C53 has `Voltage`=`10V`, but its MPN is a 25 V part. Optional: set it to `25V`.
- Stale PCB lock file with spaces in the name: delete it before F8 if no PCB editor is open.
