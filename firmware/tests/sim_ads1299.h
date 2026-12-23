/*
 * Simulated ADS1299 with the HAL functions the firmware calls. Written from the datasheet
 * (SBAS499C), not from the driver. Fails the test on any broken rule: power-up order and
 * waits, tCSH, tSCCS, register access in RDATAC, writes to read-only or absent registers,
 * commands close to DRDY.
 *
 * Define SIM_DRDY(), SIM_SPI_DONE() and SIM_SPI_ERROR() (the interrupts) before including.
 */
#include <stdio.h>
#include <string.h>
#include "ads1299.h"
#include "main.h"
#include "cmsis_os.h"

#define NS_BYTE   3556u                 /* 8 bits at 2.25 MHz */
#define TCLK_NS   500u                  /* 2.048 MHz: 488 ns, rounded up */
#define MS        1000000ull

static const char *test_name;
static int failures;
#define CHECK(c) do { if (!(c)) { printf("FAIL %s, line %d: %s\n", test_name, __LINE__, #c); failures++; } } while (0)
#define RULE(c, msg) do { if (!(c)) { printf("FAIL %s: chip rule broken: %s\n", test_name, msg); failures++; } } while (0)

/* ---------------- simulated chip ---------------- */
static struct
{
  uint64_t now, pwdn_up, reset_low, reset_up, cs_up, last_sclk, next_drdy, last_drdy;
  int pin[8], channels, alive, por_reset_done, rdatac, absent, stuck_reg, dma_fail, dma_hang;
  uint8_t reg[0x18];
  int pos, cmd, addr, count;            /* command decoder */
  int32_t code[8];
  uint8_t statp, statn, sync;
  int converting, conversions;
  uint8_t *dma_rx; uint16_t dma_len; uint64_t dma_end;
} c;
static SPI_HandleTypeDef spi;

static uint64_t period(void) { return (uint64_t)MS * 4u >> (6 - (c.reg[1] & 7)); }

static void chip_defaults(void)
{
  memset(c.reg, 0, sizeof c.reg);
  c.reg[0] = (uint8_t)(0x3C | ((c.channels - 4) / 2));
  c.reg[1] = 0x96; c.reg[2] = 0xC0; c.reg[3] = 0x60; c.reg[0x14] = 0x0F;
  for (int i = 0; i < c.channels; i++) c.reg[5 + i] = 0x61;
  c.rdatac = 1;
}

static void chip_new(int channels)
{
  memset(&c, 0, sizeof c);
  c.channels = channels; c.stuck_reg = -1; c.pin[ADS_CS_Pin] = 1; c.sync = 0xC0;
}

static void run_until(uint64_t t)
{
  for (;;)
  {
    uint64_t next = t; int ev = 0;
    if (c.dma_rx && !c.dma_hang && c.dma_end <= next) { next = c.dma_end; ev = 1; }
    if (c.converting && c.next_drdy <= next && (!ev || c.next_drdy < c.dma_end)) { next = c.next_drdy; ev = 2; }
    if (next > c.now) c.now = next;
    if (!ev) return;
    if (ev == 1)
    {
      uint8_t f[27] = { (uint8_t)(c.sync | c.statp >> 4), (uint8_t)(c.statp << 4 | c.statn >> 4), (uint8_t)(c.statn << 4) };
      for (int i = 0; i < c.channels; i++)
        for (int b = 0; b < 3; b++) f[3 + 3 * i + b] = (uint8_t)((uint32_t)c.code[i] >> (16 - 8 * b));
      memcpy(c.dma_rx, f, c.dma_len);
      c.dma_rx = NULL; c.last_sclk = c.now;
      if (c.dma_fail) { c.dma_fail = 0; SIM_SPI_ERROR(); } else SIM_SPI_DONE();
    }
    else
    {
      c.last_drdy = c.now; c.next_drdy += period(); c.conversions++;
      if (!c.pin[ADS_START_Pin]) c.converting = 0;
      SIM_DRDY();
    }
  }
}

void HAL_GPIO_WritePin(int port, uint16_t pin, GPIO_PinState s)
{
  (void)port;
  if (c.pin[pin] == (int)s) return;
  c.pin[pin] = s;
  if (pin == ADS_PWDN_Pin)
  {
    if (s) { RULE(c.now >= 250 * MS, "PWDN high before the rails settled"); c.pwdn_up = c.now; }
    else c.por_reset_done = c.converting = 0;
  }
  if (pin == ADS_RESET_Pin && !s) c.reset_low = c.now;
  if (pin == ADS_RESET_Pin && s)
  {
    c.reset_up = c.now;
    if (c.pin[ADS_PWDN_Pin] && c.now - c.pwdn_up >= 3000 * MS)
    {
      RULE(c.now - c.reset_low >= 2 * TCLK_NS, "reset pulse too short");
      c.por_reset_done = 1; chip_defaults();
    }
  }
  if (pin == ADS_START_Pin && s) { RULE(c.por_reset_done, "START before reset"); c.converting = 1; c.next_drdy = c.now + period(); }
  if (pin == ADS_CS_Pin && !s) { RULE(!c.cs_up || c.now - c.cs_up >= 2 * TCLK_NS, "tCSH"); c.pos = 0; }
  if (pin == ADS_CS_Pin && s) { RULE(c.now - c.last_sclk >= 4 * TCLK_NS, "tSCCS"); c.cs_up = c.now; }
}

static uint8_t chip_byte(uint8_t in)
{
  uint8_t out = 0;
  RULE(!c.pin[ADS_CS_Pin], "SCLK with CS high");
  RULE(c.now - c.reset_up >= 18 * TCLK_NS, "command within 18 tCLK of reset");
  if (c.absent || !c.por_reset_done) return 0;
  if (c.pos == 0)
  {
    c.cmd = in; c.addr = in & 0x1F;
    if (in == 0x10 || in == 0x11)
    {
      RULE(!c.converting || c.now - c.last_drdy > 4 * TCLK_NS, "RDATAC/SDATAC at DRDY");
      RULE(!c.converting || c.next_drdy - c.now > 4 * TCLK_NS + NS_BYTE, "RDATAC/SDATAC at DRDY");
      c.rdatac = (in == 0x10);
    }
    else RULE((in & 0xE0) == 0x20 || (in & 0xE0) == 0x40, "unknown command");
  }
  else if ((c.cmd & 0xE0) == 0x20 || (c.cmd & 0xE0) == 0x40)
  {
    RULE(!c.rdatac, "register access in RDATAC mode");
    if (c.pos == 1) c.count = in + 1;
    else if (c.pos - 2 < c.count && !c.rdatac)
    {
      int r = c.addr + c.pos - 2;
      if ((c.cmd & 0xE0) == 0x20) out = c.reg[r] | (r == 3);    /* BIAS_STAT reads 1 */
      else
      {
        uint8_t have = (uint8_t)((1u << c.channels) - 1u);
        RULE(r != 0 && r != 0x12 && r != 0x13 && r < 0x18, "write to a read-only register");
        RULE(r < 5 || r > 0xC || r - 5 < c.channels, "write to an absent channel");
        RULE(r < 0xD || r > 0x11 || !(in & ~have), "write to absent channel bits");
        if (r != c.stuck_reg) c.reg[r] = in;
      }
    }
  }
  c.pos++;
  return out;
}

HAL_StatusTypeDef HAL_SPI_TransmitReceive(SPI_HandleTypeDef *h, uint8_t *tx, uint8_t *rx, uint16_t n, uint32_t timeout)
{
  (void)timeout; CHECK(h == &spi); CHECK(c.dma_rx == NULL);
  for (uint16_t i = 0; i < n; i++) { uint8_t in = tx[i]; rx[i] = chip_byte(in); c.now += NS_BYTE; c.last_sclk = c.now; }
  return HAL_OK;
}

HAL_StatusTypeDef HAL_SPI_TransmitReceive_DMA(SPI_HandleTypeDef *h, uint8_t *tx, uint8_t *rx, uint16_t n)
{
  CHECK(h == &spi);
  RULE(!c.pin[ADS_CS_Pin] && c.rdatac, "frame read without CS or RDATAC");
  RULE(c.dma_rx == NULL, "frame read started while one is running");
  CHECK(n == 3 + 3 * c.channels);
  for (uint16_t i = 0; i < n; i++) CHECK(tx[i] == 0);
  c.dma_rx = rx; c.dma_len = n; c.dma_end = c.now + (uint64_t)n * NS_BYTE;
  return HAL_OK;
}
HAL_StatusTypeDef HAL_SPI_Abort(SPI_HandleTypeDef *h) { (void)h; c.dma_rx = NULL; c.last_sclk = c.now; c.now += 5000; return HAL_OK; }
uint32_t HAL_GetTick(void) { return (uint32_t)(c.now / MS); }
int osDelay(uint32_t ticks) { run_until(c.now + (ticks - 1) * MS); return 0; }   /* worst case: a tick early */

