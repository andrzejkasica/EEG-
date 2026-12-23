/*
 * Runs ads1299.c on a PC against a simulated ADS1299. The simulator is written from the
 * datasheet (SBAS499C), not from the driver, and fails the test on any broken rule:
 * power-up order and waits, tCSH, tSCCS, register access in RDATAC, writes to read-only
 * or absent registers, commands close to DRDY. Run: make -C firmware/tests
 */
#include <stdio.h>
#include <stdlib.h>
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
  int converting, conv_left;
  uint8_t *dma_rx; uint16_t dma_len; uint64_t dma_end;
} c;
static ads1299_t dev;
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
  memset(&c, 0, sizeof c); memset(&dev, 0, sizeof dev);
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
      if (c.dma_fail) { c.dma_fail = 0; ads1299_spi_error_isr(&dev); } else ads1299_spi_done_isr(&dev);
    }
    else
    {
      c.last_drdy = c.now; c.next_drdy += period();
      if (!c.pin[ADS_START_Pin]) c.converting = 0;
      ads1299_drdy_isr(&dev);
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
void ads1299_delay_us(uint32_t us) { c.now += us * 1000u; }

/* ---------------- tests ---------------- */
static ads1299_config_t cfg = ADS1299_CONFIG_DEFAULT;
static ads1299_status_t up(int channels) { chip_new(channels); return ads1299_init(&dev, &spi, &cfg); }

static void test_init(void)
{
  test_name = "init, 8 channels";
  CHECK(up(8) == ADS1299_OK); CHECK(dev.num_channels == 8);
  static const uint8_t want[0x18] = { 0x3E, 0x96, 0xC0, 0xEC, 0, 0x60, 0x60, 0x60, 0x60, 0x60, 0x60, 0x60, 0x60,
                                      0xFF, 0, 0, 0, 0, 0, 0, 0x0F, 0x20, 0, 0 };
  CHECK(!memcmp(c.reg, want, sizeof want));
  test_name = "init, ADS1299-4";
  CHECK(up(4) == ADS1299_OK); CHECK(dev.num_channels == 4);
  CHECK(c.reg[8] == 0x60 && c.reg[9] == 0 && c.reg[0xD] == 0x0F);
  test_name = "init, ADS1299-6";
  CHECK(up(6) == ADS1299_OK); CHECK(dev.num_channels == 6);
}

static void test_init_errors(void)
{
  uint8_t v; ads1299_config_t bad = cfg;
  test_name = "init errors";
  chip_new(8); c.absent = 1;
  CHECK(ads1299_init(&dev, &spi, &cfg) == ADS1299_ERR_ID);
  CHECK(ads1299_start(&dev) == ADS1299_ERR_STATE); CHECK(ads1299_read_reg(&dev, 1, &v) == ADS1299_ERR_STATE);
  chip_new(8); c.stuck_reg = 0x15;
  CHECK(ads1299_init(&dev, &spi, &cfg) == ADS1299_ERR_VERIFY); CHECK(dev.bad_reg == 0x15);
  bad.rate = (ads1299_rate_t)0; chip_new(8);
  CHECK(ads1299_init(&dev, &spi, &bad) == ADS1299_ERR_PARAM);
}

static void test_config(void)
{
  ads1299_config_t k = cfg;
  test_name = "configure";
  up(4);
  k.rate = ADS1299_1000SPS; k.gain = ADS1299_GAIN_12; k.input = ADS1299_INPUT_TEST; k.channels = 0xF6; k.lead_off = true;
  CHECK(ads1299_configure(&dev, &k) == ADS1299_OK);
  CHECK(c.reg[1] == 0x94 && c.reg[2] == 0xD0);
  CHECK(c.reg[5] == 0x81 && c.reg[6] == 0x55 && c.reg[7] == 0x55 && c.reg[8] == 0x81);
  CHECK(c.reg[0xD] == 0x06 && c.reg[0xF] == 0x06 && c.reg[0x10] == 0x02 && c.reg[0x17] == 0x02);
}

static void test_stream(void)
{
  ads1299_sample_t s; uint32_t n = 0;
  test_name = "stream";
  for (int ch = 4; ch <= 8; ch += 2)
    for (int r = ADS1299_4000SPS; r <= ADS1299_250SPS; r++)
    {
      ads1299_config_t k = cfg; k.rate = (ads1299_rate_t)r;
      up(ch); CHECK(ads1299_configure(&dev, &k) == ADS1299_OK);
      static const int32_t codes[8] = { 0, 1, -1, 0x7FFFFF, -0x800000, 0x123456, -0x123456, 42 };
      memcpy(c.code, codes, sizeof codes); c.statp = 0xA5; c.statn = 0x3C;
      CHECK(ads1299_start(&dev) == ADS1299_OK);
      CHECK(ads1299_configure(&dev, &k) == ADS1299_ERR_STATE);
      for (n = 0; n < 100; n++)
      {
        run_until(c.now + period());
        CHECK(ads1299_get_sample(&dev, &s) || n == 0);
        while (ads1299_get_sample(&dev, &s)) { }
      }
      CHECK(s.lead_off_p == 0xA5 && s.lead_off_n == 0x3C);
      for (int i = 0; i < 8; i++) CHECK(s.ch[i] == (i < ch ? codes[i] : 0));
      CHECK(ads1299_stop(&dev) == ADS1299_OK);
      CHECK(!c.rdatac && c.pin[ADS_CS_Pin] && !c.converting);
      CHECK(!dev.overruns && !dev.frame_errors && !dev.spi_errors && !dev.ring_drops && dev.drdy_count >= 99);
      /* and it restarts */
      CHECK(ads1299_start(&dev) == ADS1299_OK); run_until(c.now + 2 * period());
      CHECK(ads1299_get_sample(&dev, &s) && s.index == 0);
    }
}

static void test_faults(void)
{
  ads1299_sample_t s; uint32_t n = 0;
  test_name = "slow consumer";
  up(8); ads1299_start(&dev); run_until(c.now + 100 * period() + MS);
  CHECK(dev.ring_drops == 100 - ADS1299_RING_SIZE);
  while (ads1299_get_sample(&dev, &s)) CHECK(s.index == n++);
  CHECK(n == ADS1299_RING_SIZE);
  run_until(c.now + period()); CHECK(ads1299_get_sample(&dev, &s) && s.index == 100);

  test_name = "bad status word";
  c.sync = 0x00; run_until(c.now + period()); c.sync = 0xC0;
  CHECK(dev.frame_errors == 1 && !ads1299_get_sample(&dev, &s));

  test_name = "DMA error";
  c.dma_fail = 1; run_until(c.now + period());
  CHECK(dev.spi_errors == 1 && c.pin[ADS_CS_Pin] && !ads1299_get_sample(&dev, &s));
  run_until(c.now + period()); CHECK(ads1299_get_sample(&dev, &s) && s.index == 103);

  test_name = "DMA hangs";
  c.dma_hang = 1; run_until(c.now + 3 * period());
  CHECK(dev.overruns == 2 && dev.busy);
  c.now += 10000; CHECK(ads1299_stop(&dev) == ADS1299_OK); CHECK(c.pin[ADS_CS_Pin]);
  c.dma_hang = 0; CHECK(ads1299_start(&dev) == ADS1299_OK); run_until(c.now + 2 * period());
  CHECK(ads1299_get_sample(&dev, &s));

  test_name = "re-init while a frame hangs";
  c.dma_hang = 1; run_until(c.now + 2 * period()); CHECK(dev.busy);
  c.now += 10000; CHECK(ads1299_init(&dev, &spi, &cfg) == ADS1299_OK);
  c.dma_hang = 0; CHECK(ads1299_start(&dev) == ADS1299_OK); run_until(c.now + 2 * period());
  CHECK(ads1299_get_sample(&dev, &s) && s.index == 0);
}

int main(void)
{
  test_init(); test_init_errors(); test_config(); test_stream(); test_faults();
  printf(failures ? "%d failures\n" : "all ADS1299 driver tests passed\n", failures);
  return failures != 0;
}
