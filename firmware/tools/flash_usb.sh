#!/usr/bin/env bash
# Flash the EEG board over USB (STM32 ROM DFU bootloader), no ST-Link and no BOOT0 jumper needed.
#
# usage: firmware/tools/flash_usb.sh firmware.bin [/dev/ttyACM0]
# needs: dfu-util, usbreset (usbutils); a udev rule for 0483:df11 and 0483:5740 avoids sudo:
#   SUBSYSTEM=="usb", ATTR{idVendor}=="0483", ATTR{idProduct}=="df11", MODE="0666"
#   SUBSYSTEM=="usb", ATTR{idVendor}=="0483", ATTR{idProduct}=="5740", MODE="0666"
#
# Flow: send "DFU" to the running firmware -> it resets into the ROM bootloader (0483:df11).
# The ADuM3160 isolator (U9) holds the PC-side D+ pull-up while PIN is tied high, so the PC may not
# notice the reset; a USB port reset (usbreset) makes it enumerate the bootloader. Same after flashing.
# If the application is broken (no CDC port), bridge JP1 (BOOT0), replug USB, run this script, remove JP1.
set -euo pipefail
BIN=${1:?usage: $0 firmware.bin [tty]}
PORT=${2:-/dev/ttyACM0}
APP=0483:5740   # CubeMX CDC VID:PID (USB_DEVICE/App/usbd_desc.c)
DFU=0483:df11   # STM32 ROM bootloader

wait_for() { for _ in $(seq 1 30); do lsusb -d "$1" >/dev/null 2>&1 && return 0; sleep 0.1; done; return 1; }

if ! lsusb -d "$DFU" >/dev/null 2>&1; then
  echo "asking the firmware on $PORT to enter DFU"
  stty -F "$PORT" raw -echo
  printf 'DFU\n' > "$PORT"
  if ! wait_for "$DFU"; then
    echo "bootloader not enumerated yet: USB port reset"
    usbreset "$APP" || true
    wait_for "$DFU" || { echo "no DFU device (0483:df11) found"; exit 1; }
  fi
fi

dfu-util -a 0 -s 0x08000000:leave -D "$BIN"
sleep 0.5
lsusb -d "$APP" >/dev/null 2>&1 || usbreset "$DFU" || true   # make the PC see the application again
echo "done"
