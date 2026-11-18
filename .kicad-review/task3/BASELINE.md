# BASELINE — Round 6 (Task 3 design-change batch), iteration 1

- Date: 2026-11-18. Base commit `df196ff`. kicad-cli 9.0.9.
- **ERC:** 0 errors, 1 warning (`multiple_net_names` GND/GNDA, intentional). Raw: `analysis/baseline_erc.json`.
- Netlist: `analysis/baseline.net`.
- Locks: no `~*.kicad_sch.lck`. A stale `~EEG Kicad Project.kicad_pcb.lck` (with spaces) exists and matches no file name. Check it before F8.

## In-scope refs

| Ref | Sheet | Value | Footprint | lib_id | Pin → net |
|---|---|---|---|---|---|
| C11 | power | 10u | C_0603_1608Metric | Device:C | `5V_REG` / GND |
| C15 | power | 10u | C_0603_1608Metric | Device:C | `Net-(U2-OUT)` / GND |
| C16 | power | 10u | C_0603_1608Metric | Device:C | `-5V` / GND |
| C23 | power | 10u | C_0603_1608Metric | Device:C | `Net-(D3-K)` / GND |
| C41 | analog_in | 10u | **C_0805_2012Metric (already)** | Device:C | VREFP / -2V5 |
| C43 | analog_in | 100u | C_1210_3225Metric | Device:C | VCAP1 / -2V5 |
| R21 | usb | 24 (1%) | R_0402…HandSolder | Device:R | `UD-` (U8.4) / `U9-UD-` (U9.6) |
| R22 | usb | 24 | same | Device:R | `UD+` (U8.6) / `U9-UD+` (U9.7) |
| R23 | usb | 24 | same | Device:R | `USB_OTG_FS_DP` (U1.45) / `U9-DD+` (U9.10) |
| R24 | usb | 24 | same | Device:R | `USB_OTG_FS_DM` (U1.44) / `U9-DD-` (U9.11) |
| U7 | power, at (48.26,170.18) rot 0 | TMU3-0511 | Converter_DCDC_TRACO_TMU3-05xx_12xx_THT | Converter_DCDC:TMU3-0511 | 1 −Vin GND_PRI, 2 +Vin +5V_PRI, 3 −Vout GND, 4 +Vout +5V |
| U10 | analog_in | TPD4E1B06DCKR | SOT-363_SC-70-6 | EEG_custom:TPD4E1B06DCK | 1 E_CH1, 2 E_CH2, 3 GND, 4 E_CH3, 5 E_CH4, 6 NC |
| U11 | analog_in | same | same | same | E_CH5–E_CH8 |
| U12 | analog_in | same | same | same | 1 E_REF, 2 E_BIAS, 4/5 unconnected |

## U7 symbol pin positions
- +Vin (38.1,167.64), −Vin (38.1,172.72)
- +Vout (58.42,167.64), −Vout (58.42,172.72)

## Capacitance on the rails
- `+5V_PRI`: C30 + C51 + C53 = **4.9 µF** (USB limit is 10 µF).
- `+5V` at the U7 output: C10 + C28 = **2 µF**.
- Whole isolated side: about 216 µF.

## Libraries
- Footprints `C_0805_2012Metric` and `C_1206_3216Metric` exist.
- Stock `Converter_DCDC:TMA-0505S` symbol: pins 1/2/4/6, at the same coordinates as TMU3.
- Stock `Converter_DCDC_TRACO_TMA-05xxS_12xxS_Single_THT` footprint: pads 1/2/4/6, 2.54 mm pitch, drill 1.0 mm.
- The project has no footprint library.

## Datasheets (untrusted copies, scratchpad `review6/ds/`)
- IF0505S-2WR3: EVISUN version, from LCSC C7465212.
- ADuM3160: Rev. D (ADI) and Rev. C (LCSC).
- TI TPD4E1B06: SLVSBQ8E.
- Clone TPD4E1B06DCKR-TP: image-only PDF.
- Mornsun original IF_S-2WR3: **not obtained**.
