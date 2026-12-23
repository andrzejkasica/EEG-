# ADS1299 power-up and STM32 firmware notes

This is the firmware procedure the EEG board's hardware requires. It comes from the Step 5 power-sequencing review (`.kicad-review/step5/FINDINGS.md`, S5-INFO-FW / S5-INFO-TL), with references to ADS1299 SBAS499C §11.1, Fig. 67, Fig. 76 and Table 30.

## Hardware assumptions

The hardware the firmware relies on:
- **ADS1299 (U3) runs on its internal 2.048 MHz oscillator.** CLKSEL is strapped high by R13, so the CLK pin is unused (CONFIG1.CLK_EN = 0, with R14 pulling it down).
- **Hardware pulls hold the control lines while the STM32 is in reset:** START, RESET and PWDN are pulled down by 100k each (R16–R18), and CS is pulled up to +3V3 by R15. SCLK, DIN and MISO also get 100k pull-downs (Step 5).
- **Supplies:** DVDD = +3V3 is final about 1 ms after the isolated +5V. AVDD/AVSS = ±2.5 V reach 99 % at about 125 ms and 184 ms, because of the large NR caps C24/C25 (kept for low noise). These times are estimates, so measure them at bring-up.
- **VCAP1 has a 100 µF cap (C43).** Its charge to 1.1 V is estimated at 1.5–2.4 s. A test point is planned on VCAP1 so this can be measured.

## STM32 pin map (V2 / rev B, remapped 2026-12-23, matches the KiCad schematic and `firmware/firmware.ioc`)

> This is the **V2** board. The V1 board (rev A) uses SPI1 and other control pins: use the firmware and this file from tag `v1.0` for it. The schematic nets are named `SPI2_*`.

| Function | Pin | Mode / AF | Notes |
|---|---|---|---|
| SPI2_SCK / MISO / MOSI | **PB10 / PC2 / PB15** | AF5, medium GPIO speed | Mode 1 (CPOL 0, CPHA 1). Prescaler 16 → 2.25 MHz at 36 MHz APB1. RX DMA1 Stream3, TX DMA1 Stream4, **normal** mode |
| ADS_CS | **PB12** | GPIO out, initial **high** | R15 pull-up to +3V3 |
| ADS_DRDY | **PA3** | EXTI3, falling edge | NVIC EXTI3 priority 5 (FreeRTOS-safe) |
| ADS_START | **PB2** | GPIO out, initial low | R16 pull-down. Also BOOT1; held low by R16 at reset |
| ADS_RESET | **PB13** | GPIO out, initial low | R17 pull-down |
| ADS_PWDN | **PB14** | GPIO out, initial low | R18 pull-down |
| J2 debug UART | **PA9 TX / PA10 RX** (USART1, AF7) | 3-pin header | J2.1 = RX, J2.2 = TX, J2.3 = GND |
| J5 UART | **PC6 TX / PC7 RX** (USART6, AF8) | expansion | J5.5 = RX, J5.6 = TX |
| J5 I2C | **PA8 SCL / PC9 SDA** (I2C3, AF4) | open-drain | R36/R37 4.7k pull-ups |
| J5 wake | PA0 | WKUP1 / GPIO | J5.7 |
| LED_1 / LED_2 | PB4 / PB3 | GPIO out | see LED note below |
| USB FS | PA11 / PA12 | OTG_FS device | via ADuM3160 isolator |
| HSE | PH0 / PH1 | 8 MHz crystal | |
| Free | PA2, PA4, PA5, PA6, PA7, PB0, PB1, PB6, PB7, PC4, PC5 | analog (unused) | |

## STM32 setup (once / at boot)

- **Option bytes:** BOR_LEV = 3 (2.92 V rising). Code then runs only once VDD is close to 3.3 V.
- **USB:** disable VBUS sensing. PA9 is now USART1_TX, so it must not be used as VBUS sense (round-1 F-021).
- **Unused pins:** set every no-connect GPIO to analog mode.
- **SPI2:** mode 1 (CPOL = 0, CPHA = 1), MSB first. Start at SCLK ≤ 4 MHz.
  - The .ioc uses prescaler 16 on the 36 MHz APB1 clock (2.25 MHz). Down to prescaler 4 (9 MHz) is allowed later; prescaler 2 (18 MHz) is close to the 20 MHz maximum.
  - Above 4 MHz, keep ≥ 4 tCLK (about 2 µs) between command bytes (tSDECODE).
- **LED pins (S6-006):** configure PB4 (D1) and PB3 (D2) as GPIO outputs early in init.
  - After reset, PB4 is NJTRST with its internal pull-up on, so D1 glows faintly (about 30 µA) until the pin is reconfigured.
  - PB3 is JTDO/SWO, so SWO trace is unavailable. That's fine, because J3 is 2-wire SWD.
- **J5 expansion header (pins remapped 2026-11-28):** PA8 = I2C3_SCL, PC9 = I2C3_SDA (AF4, open-drain; external 4.7k pull-ups R36/R37). PC6 = USART6_TX, PC7 = USART6_RX (AF8). J5.5 is RX and J5.6 is TX. PA0 = WKUP/GPIO.
- **J2 debug UART (remapped 2026-11-28):** PA9 = USART1_TX, PA10 = USART1_RX (AF7). J2.1 = RX, J2.2 = TX, J2.3 = GND. USART3 is not used (PB10 is SPI2_SCK).
- **SPI2 MISO:** R40 pulls it down externally. Enabling the PC2 internal pull-down is optional.

## ADS1299 power-up procedure

1. **Earliest in `main()`.** Write the output data latches first, then switch the pin modes, so nothing glitches:
   - PWDN (PB14), RESET (PB13) and START (PB2): push-pull outputs driven **low**. PB2 is also BOOT1; R16 holds it low at reset.
   - CS (PB12): push-pull output driven **high**.
   - Configure SPI2 as above, and DRDY (PA3) as an EXTI input on the falling edge (EXTI3).
2. **Wait ≥ 250 ms from boot.** AVDD/AVSS must settle (§11.1, "allow time for the supply voltages to reach their final value"). The MCU can't see the analog rails, so this is a fixed delay. Shorten it only after measuring the rails.
3. **Set PWDN = 1, then RESET = 1.** The internal oscillator starts within 20 µs, and tPOR starts counting here.
4. **Wait max(tPOR, VCAP1 > 1.1 V).**
   - tPOR = 2^18 tCLK = 128 ms (131 ms at the −2.5 % oscillator limit), so wait ≥ 150 ms.
   - VCAP1 > 1.1 V: use **3 s** until it has been measured. After bring-up, use 2× the measured time, and never less than 150 ms.
   - Most example code waits only tPOR. On this board that would reset too early.
5. **Reset pulse.** Hold RESET low for ≥ 2 tCLK (use 10 µs), release it, then wait ≥ 18 tCLK (use ≥ 20 µs). Sending the RESET command (0x06) also works.
6. **Set CS = 0 and send SDATAC (0x11).** The device wakes up in RDATAC mode and ignores RREG/WREG until SDATAC is sent. Keep ≥ 4 tCLK between bytes and before CS goes high, and keep CS high pulses ≥ 2 tCLK.
7. **Read RREG ID (0x20 0x00).** Expect `(ID & 0x1C) == 0x1C` (bit 4 = 1, DEV_ID = 11). NU_CH = `ID & 0x03` gives the channel count: 00 = 4 (ADS1299-4, the first board since 2026-12-21), 01 = 6, 10 = 8 (ADS1299). Store n and use it everywhere below, so one firmware runs on both boards.
8. **Write CONFIG3 = 0xEC** (PD_REFBUF = 1, BIASREF_INT = 1, PD_BIAS = 1), then wait ≥ 150 ms for the internal reference.
9. **Write the remaining registers:**
   - MISC1 = 0x20, which routes SRB1 to all channel N inputs. IN1N–IN8N are also tied to SRB1_F, so the reference still works if this is 0.
   - CHnSET (n = 1…NU_CH): MUX = 000, SRB2 = 0, plus the gain. On the -4, CH5SET–CH8SET and bits 4–7 of BIAS_SENSP/N, LOFF_SENSP/N and LOFF_FLIP are fixed at 0: don't write them, and don't flag them in a write-read-back check.
   - CONFIG1 (data rate) and CONFIG2.
   - BIAS_SENSP = the channels used for bias drive. C63 = 10 nF is compensated for all 8.
   - Lead-off: current ≤ 24 nA (ILEAD_OFF 6 or 24 nA). One LOFF_SENSN bit detects a loose REF electrode.
   - Optionally, run an input-short noise check first (CHnSET = 0x01).
10. **Start conversions.** Send RDATAC (0x10), then set START = 1. In this order RDATAC cannot fall into the keep-out window around DRDY (Fig. 46), and the first sample is kept. On every DRDY falling edge, read 24 status bits plus n × 24 data bits (3 + 3·n bytes: 15 on the ADS1299-4, 27 on the ADS1299).

## Driver (2026-12-23, not yet run on hardware)

- **`firmware/Core/Src/ads1299.c`**: steps 1-10 above, register setup with read-back, and one DMA read per DRDY into a 64-sample buffer. Rates 250 SPS to 4 kSPS. It has no board-specific code, so V2 uses the same file.
- **`firmware/Core/Src/ads_task.c`**: the RTOS task and interrupt hooks. LED_1 toggles every second while samples arrive. LED_2 on means an error; the task then power-cycles the chip and retries.
- **Defaults:** 250 SPS, gain 24, all channels on and used for bias, lead-off detection off. Set `bias_channels` to the connected electrodes only: an open input disturbs the bias drive.
- **Debugging over SWD:** watch `ads_last_status`, `ads_last_sample`, and in `ads_dev`: `id`, `num_channels`, `bad_reg`, `overruns`, `frame_errors`, `spi_errors`.
- **First check at bring-up:** `receiver.py /dev/ttyACM0 --input short --csv noise.csv --seconds 60` for noise, then `--input test` for a square wave of about 1 Hz.
- **After measuring VCAP1:** change `T_VCAP1_MS` in `ads1299.c` (now 3 s).
- **USB:** samples go out on the USB serial port while a program has it open (`usb_stream.c`). The byte format is in `firmware/Core/Inc/eeg_frame.h`: channel count, rate, gain, sample counter, lead-off bits, CRC. If the PC stops reading, samples are dropped (`usb_stream_dropped`) and the counter shows the gap.
- **App with a guide:** `software/app/run.sh` (see `software/app/README.md`).
- **On the PC:** `python3 software/acquisition/receiver.py /dev/ttyACM0` prints the samples in uV and counts lost ones.
- **Settings from the PC:** `--input electrode|short|test`, `--gain`, `--rate`. The commands behind them are in `firmware/Core/Inc/ads_command.h`. They last until the board loses power.
- **Recording:** `--csv FILE --seconds N`. The summary gives offset, RMS noise and peak-to-peak for each channel.
- **PC tests:** `make -j4 -C firmware/tests` runs the driver against a simulated ADS1299 that checks the datasheet timing, and decodes the firmware's frames with the PC code.

## Power-down and wake

- **Enter power-down:** send SDATAC, then set PWDN = 0.
- **Wake:** set PWDN = 1, then repeat steps 4–9. The oscillator and reference need wake-up time, and VCAP1 may have discharged.
- Never drive START, RESET or PWDN high before step 2 has completed.

## Bring-up measurements that refine this procedure

- Scope VCAP1 against AVSS (VCAP1 test point vs TP3 −2V5) after PWDN↑, and record the time to 1.1 V. Use it for step 4.
- Capture +5V, +2V5 and −2V5 at power-on, with no load and with a dummy load. Accept if +2V5 ≤ 2.6 V and AVDD − AVSS ≤ 5.2 V (S5-006). The measured settle times can shorten step 2.
- Before fitting the 0 Ω link to U2/U4, measure the isolated +5V with no load. It must be ≤ 5.25 V, the TPS60403 recommended maximum (S5-001 / F-002).
- Capture U6 IN and OUT at power-down to confirm that the Schottky clamps the reverse condition (S5-007).
