/*
 * dfu_boot.c - enter the STM32 ROM USB DFU bootloader from the application. See dfu_boot.h.
 *
 * Why reset first instead of jumping directly: the bootloader expects the MCU close to its
 * reset state (clocks on HSI, no interrupts, no USB core running). Jumping right after a
 * reset, before HAL_Init(), gives exactly that without undoing FreeRTOS, DMA and USB by hand.
 *
 * The request survives the reset in RTC backup register 19 (backup domain, powered as long
 * as VDD/VBAT stay up; VBAT is tied to +3V3 on this board). A power cycle clears it, so a
 * USB replug always boots the application.
 */
#include "dfu_boot.h"
#include "stm32f4xx.h"

#define DFU_MAGIC        0xDF00B007u
#define SYSMEM_BASE      0x1FFF0000u   /* STM32F446 system memory (ROM bootloader) */

static void backup_write(uint32_t value)
{
  RCC->APB1ENR |= RCC_APB1ENR_PWREN;
  (void)RCC->APB1ENR;                  /* let the clock enable take effect */
  PWR->CR |= PWR_CR_DBP;               /* unlock the backup domain */
  RTC->BKP19R = value;
  PWR->CR &= ~PWR_CR_DBP;
}

void dfu_boot_check(void)
{
  RCC->APB1ENR |= RCC_APB1ENR_PWREN;
  (void)RCC->APB1ENR;
  if (RTC->BKP19R != DFU_MAGIC)
  {
    return;
  }
  backup_write(0u);                    /* one-shot: the next reset runs the application */

  /* map system memory at 0x00000000, as after a BOOT0=1 reset */
  RCC->APB2ENR |= RCC_APB2ENR_SYSCFGEN;
  (void)RCC->APB2ENR;
  SYSCFG->MEMRMP = SYSCFG_MEMRMP_MEM_MODE_0;

  uint32_t sp = *(volatile uint32_t *)SYSMEM_BASE;
  uint32_t pc = *(volatile uint32_t *)(SYSMEM_BASE + 4u);
  __asm volatile ("msr msp, %0\n\tbx %1" : : "r" (sp), "r" (pc) : "memory");
  for (;;) { }
}

void dfu_boot_request(void)
{
  __disable_irq();
  backup_write(DFU_MAGIC);
  __DSB();
  NVIC_SystemReset();
}

int dfu_boot_is_command(const uint8_t *buf, uint32_t len)
{
  while (len > 0u && (buf[len - 1u] == '\r' || buf[len - 1u] == '\n'))
  {
    len--;
  }
  return len == 3u && buf[0] == 'D' && buf[1] == 'F' && buf[2] == 'U';
}
