/* Runs ads1299.c on a PC against the simulated chip in sim_ads1299.h. Run: make -C firmware/tests */
#include "ads1299.h"

static ads1299_t dev;
#define SIM_DRDY()      ads1299_drdy_isr(&dev)
#define SIM_SPI_DONE()  ads1299_spi_done_isr(&dev)
#define SIM_SPI_ERROR() ads1299_spi_error_isr(&dev)
#include "sim_ads1299.h"

void ads1299_delay_us(uint32_t us) { c.now += us * 1000u; }

/* ---------------- tests ---------------- */
static ads1299_config_t cfg = ADS1299_CONFIG_DEFAULT;
static ads1299_status_t up(int channels) { chip_new(channels); memset(&dev, 0, sizeof dev); return ads1299_init(&dev, &spi, &cfg); }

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
  chip_new(8); memset(&dev, 0, sizeof dev); c.absent = 1;
  CHECK(ads1299_init(&dev, &spi, &cfg) == ADS1299_ERR_ID);
  CHECK(ads1299_start(&dev) == ADS1299_ERR_STATE); CHECK(ads1299_read_reg(&dev, 1, &v) == ADS1299_ERR_STATE);
  chip_new(8); memset(&dev, 0, sizeof dev); c.stuck_reg = 0x15;
  CHECK(ads1299_init(&dev, &spi, &cfg) == ADS1299_ERR_VERIFY); CHECK(dev.bad_reg == 0x15);
  bad.rate = (ads1299_rate_t)0; chip_new(8); memset(&dev, 0, sizeof dev);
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
