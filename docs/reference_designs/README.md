# ADS1299 reference designs

Fetched 2026-11-28. Use these as references when checking the analog front end, power and layout.

## 1. TI ADS1299EEG-FE (official EVM): `ti_slau443/`
- `slau443.pdf`: SLAU443B (Rev. B, Jan 2016), from https://www.ti.com/lit/pdf/slau443
- Schematics: pp. 50-53 (Fig. 58-62). PCB layout: pp. 54-56 (4 layers: top, In1, In2, bottom). BOM: p. 57.
- `pages/p-50.png` … `p-57.png`: those pages rendered at 300 dpi.
- TI notes the layout images are not to scale. No CAD source; TI gives out Gerbers only on request.
- Most relevant to us: bipolar ±2.5 V AVDD/AVSS supply, input RC filters, BIAS drive and SRB1 reference buffers (OPA376).

## 2. OpenBCI Cyton (V3/V4) + Daisy: `openbci_v3/repo/`
- Source: https://github.com/OpenBCI/V3_Hardware_Design_Files @ 6bce559 (2023-02-06), with `.git` removed.
- License: CC-BY-SA 4.0 (see `LICENSE.md`). The repo README says MIT, but the license file says CC-BY-SA.
- `OpenBCI Cyton Designs/OBCI_V3_32bit-Schematic.jpg`: schematic image.
- `OBCI_Cyton_Plots/*.gbr`: Gerbers for a 4-layer board. Open them in KiCad GerbView.
- `*.sch` / `*.pcb`: DesignSpark PCB format. KiCad can't open these; use the free DesignSpark PCB.
- Daisy board: the PCB has a known error (see the OpenBCI docs). A fixed fork is at https://github.com/ak1n/V3_Hardware_Design_Files.
- Very close to our architecture. Bipolar AVDD = +2.5 V / AVSS = −2.5 V: an LM2664 charge-pump inverter feeds a TPS72325 for −2.5 V, and an LDO gives +2.5 V. DVDD = 3.3 V.
- Input protection: TPD4E1B06 TVS (the same part as ours) plus 2.2 kΩ resistor arrays and capacitor arrays on every input.
- Runs from a battery with no USB isolation (it uses an RFduino BLE link). MCU is a PIC32MX250. Sheet is "Draft_03".
