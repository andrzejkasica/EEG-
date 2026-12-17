/*
 * dfu_boot.h - enter the STM32 ROM USB DFU bootloader from the application.
 *
 * The host sends the CDC command "DFU" (optionally followed by CR/LF).
 * dfu_boot_request() stores a magic word in an RTC backup register and resets the MCU.
 * dfu_boot_check(), called first thing in main(), finds the word, clears it and jumps to
 * the system-memory bootloader (AN2606: STM32F446 USB DFU on PA11/PA12, HSE 8 MHz).
 * The board then enumerates as 0483:df11 "STM32 BOOTLOADER".
 *
 * Kept outside the CubeMX-generated files so a regeneration does not remove it; the two
 * hooks live in USER CODE sections of main.c and usbd_cdc_if.c.
 */
#ifndef DFU_BOOT_H
#define DFU_BOOT_H

#include <stdint.h>

/* Call at the very start of main(), before HAL_Init(). Returns only if no DFU request is pending. */
void dfu_boot_check(void);

/* Arm the request and reset. Does not return. Safe to call from the USB interrupt. */
void dfu_boot_request(void);

/* Returns 1 if the received CDC packet is the "DFU" command. */
int dfu_boot_is_command(const uint8_t *buf, uint32_t len);

#endif /* DFU_BOOT_H */
