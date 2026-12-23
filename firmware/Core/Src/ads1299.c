/*
 * ads1299.c - see ads1299.h. Section and figure numbers refer to SBAS499C.
 */
#include "ads1299.h"
#include <string.h>
#include "main.h"
#include "cmsis_os.h"

/* Commands (Table 10) */
#define CMD_RDATAC   0x10u
#define CMD_SDATAC   0x11u
#define CMD_RREG     0x20u
#define CMD_WREG     0x40u

/* Registers (Table 11) */
#define REG_ID          0x00u
#define REG_CONFIG1     0x01u
#define REG_CONFIG2     0x02u
#define REG_CONFIG3     0x03u
#define REG_LOFF        0x04u
#define REG_CH1SET      0x05u
#define REG_BIAS_SENSP  0x0Du
#define REG_BIAS_SENSN  0x0Eu
#define REG_LOFF_SENSP  0x0Fu
#define REG_LOFF_SENSN  0x10u
#define REG_LOFF_FLIP   0x11u
#define REG_MISC1       0x15u
#define REG_CONFIG4     0x17u

#define CONFIG1_BASE       0x90u   /* reserved bits, clock output off */
#define CONFIG2_BASE       0xC0u
#define CONFIG2_INT_CAL    0x10u
#define CONFIG3_VALUE      0xECu   /* reference buffer, internal BIASREF and bias amplifier on */
#define CONFIG3_BIAS_STAT  0x01u   /* read-only bit */
#define CHSET_POWERED_DOWN 0x81u   /* channel off, input shorted (recommended when off) */
#define MISC1_SRB1         0x20u   /* SRB1 to all negative inputs */
#define CONFIG4_LOFF_COMP  0x02u   /* lead-off comparators on */

/* Delays. tCLK is 0.5 us with the internal 2.048 MHz oscillator. */
#define T_RAILS_MS     250u    /* +/-2.5 V settle, estimated 184 ms */
#define T_VCAP1_MS     3000u   /* VCAP1 (100 uF) to 1.1 V, estimated 1.5-2.4 s. Measure at bring-up:
                                  use 2x the measured time, never below 150 ms (tPOR) */
#define T_REF_MS       150u    /* internal reference start-up */
#define T_RESET_US     10u     /* >= 2 tCLK */
#define T_RESET_WAIT_US 20u    /* >= 18 tCLK */
#define T_4TCLK_US     3u      /* tSDECODE and tSCCS */
#define T_CSH_US       2u      /* CS high pulse, >= 2 tCLK */
#define SPI_TIMEOUT_MS 10u

static void cs_low(void)  { HAL_GPIO_WritePin(ADS_CS_GPIO_Port, ADS_CS_Pin, GPIO_PIN_RESET); }
static void cs_high(void) { HAL_GPIO_WritePin(ADS_CS_GPIO_Port, ADS_CS_Pin, GPIO_PIN_SET); }

/* osDelay(n) can return up to one tick early */
static void delay_ms(uint32_t ms) { osDelay(ms + 1u); }

/* One command with its own CS window. rx may be NULL. */
static ads1299_status_t transfer(ads1299_t *dev, uint8_t *tx, uint8_t *rx, uint16_t len)
{
  uint8_t dummy[3];
  HAL_StatusTypeDef st;

  cs_low();
  st = HAL_SPI_TransmitReceive(dev->hspi, tx, (rx != NULL) ? rx : dummy, len, SPI_TIMEOUT_MS);
  ads1299_delay_us(T_4TCLK_US);
  cs_high();
  ads1299_delay_us(T_CSH_US);
  return (st == HAL_OK) ? ADS1299_OK : ADS1299_ERR_SPI;
}

static ads1299_status_t command(ads1299_t *dev, uint8_t cmd)
{
  return transfer(dev, &cmd, NULL, 1u);
}

static ads1299_status_t rreg(ads1299_t *dev, uint8_t reg, uint8_t *value)
{
  uint8_t tx[3] = { (uint8_t)(CMD_RREG | reg), 0u, 0u };
  uint8_t rx[3] = { 0u, 0u, 0u };
  ads1299_status_t st = transfer(dev, tx, rx, 3u);

  *value = rx[2];
  return st;
}

static ads1299_status_t wreg(ads1299_t *dev, uint8_t reg, uint8_t value)
{
  uint8_t tx[3] = { (uint8_t)(CMD_WREG | reg), 0u, value };

  return transfer(dev, tx, NULL, 3u);
}

static ads1299_status_t wreg_verified(ads1299_t *dev, uint8_t reg, uint8_t value)
{
  uint8_t readback;
  ads1299_status_t st = wreg(dev, reg, value);

  if (st == ADS1299_OK)
  {
    st = rreg(dev, reg, &readback);
  }
  if (st != ADS1299_OK)
  {
    return st;
  }
  if (reg == REG_CONFIG3)
  {
    readback &= (uint8_t)~CONFIG3_BIAS_STAT;
  }
  if (readback != value)
  {
    dev->bad_reg = reg;
    return ADS1299_ERR_VERIFY;
  }
  return ADS1299_OK;
}

static bool config_valid(const ads1299_config_t *cfg)
{
  return cfg->rate >= ADS1299_4000SPS && cfg->rate <= ADS1299_250SPS &&
         cfg->gain <= ADS1299_GAIN_24 &&
         (cfg->input == ADS1299_INPUT_ELECTRODE || cfg->input == ADS1299_INPUT_SHORTED ||
          cfg->input == ADS1299_INPUT_TEST);
}

static ads1299_status_t write_config(ads1299_t *dev, const ads1299_config_t *cfg)
{
  const uint8_t present = (uint8_t)((1u << dev->num_channels) - 1u);
  const uint8_t active = cfg->channels & present;
  const uint8_t sense = cfg->lead_off ? active : 0u;
  const uint8_t test = (cfg->input == ADS1299_INPUT_TEST) ? CONFIG2_INT_CAL : 0u;
  /* All negative inputs share the REF electrode, so one bit is enough: the lowest active channel */
  const uint8_t sense_ref = (uint8_t)(sense & (0u - sense));
  const uint8_t regs[][2] =
  {
    { REG_CONFIG1,    (uint8_t)(CONFIG1_BASE | (uint8_t)cfg->rate) },
    { REG_CONFIG2,    (uint8_t)(CONFIG2_BASE | test) },
    { REG_CONFIG3,    CONFIG3_VALUE },
    { REG_LOFF,       0x00u },                       /* DC, 6 nA, 95 % / 5 % threshold */
    { REG_BIAS_SENSP, (uint8_t)(cfg->bias_channels & active) },
    { REG_BIAS_SENSN, 0x00u },
    { REG_LOFF_SENSP, sense },
    { REG_LOFF_SENSN, sense_ref },
    { REG_LOFF_FLIP,  0x00u },
    { REG_MISC1,      MISC1_SRB1 },
    { REG_CONFIG4,    cfg->lead_off ? CONFIG4_LOFF_COMP : 0x00u },
  };
  ads1299_status_t st = ADS1299_OK;

  for (uint32_t i = 0u; i < sizeof(regs) / sizeof(regs[0]) && st == ADS1299_OK; i++)
  {
    st = wreg_verified(dev, regs[i][0], regs[i][1]);
  }
  /* CHnSET of channels the chip does not have must not be written */
  for (uint8_t n = 0u; n < dev->num_channels && st == ADS1299_OK; n++)
  {
    uint8_t value = CHSET_POWERED_DOWN;
    if ((active & (1u << n)) != 0u)
    {
      value = (uint8_t)(((uint8_t)cfg->gain << 4) | (uint8_t)cfg->input);
    }
    st = wreg_verified(dev, (uint8_t)(REG_CH1SET + n), value);
  }
  if (st == ADS1299_OK)
  {
    dev->config = *cfg;
  }
  return st;
}

ads1299_status_t ads1299_init(ads1299_t *dev, SPI_HandleTypeDef *hspi, const ads1299_config_t *cfg)
{
  ads1299_status_t st;

  dev->running = false;                /* the interrupts ignore the chip from here on */
  if (!config_valid(cfg))
  {
    return ADS1299_ERR_PARAM;
  }
  if (dev->hspi != NULL)
  {
    (void)HAL_SPI_Abort(dev->hspi);    /* re-init: a frame may still be in progress */
  }
  memset(dev, 0, sizeof(*dev));
  dev->hspi = hspi;

  /* Hold the chip in power-down until the analog rails are up (section 11.1) */
  cs_high();
  HAL_GPIO_WritePin(ADS_START_GPIO_Port, ADS_START_Pin, GPIO_PIN_RESET);
  HAL_GPIO_WritePin(ADS_RESET_GPIO_Port, ADS_RESET_Pin, GPIO_PIN_RESET);
  HAL_GPIO_WritePin(ADS_PWDN_GPIO_Port, ADS_PWDN_Pin, GPIO_PIN_RESET);
  delay_ms(T_RAILS_MS);

  HAL_GPIO_WritePin(ADS_PWDN_GPIO_Port, ADS_PWDN_Pin, GPIO_PIN_SET);
  HAL_GPIO_WritePin(ADS_RESET_GPIO_Port, ADS_RESET_Pin, GPIO_PIN_SET);
  delay_ms(T_VCAP1_MS);

  HAL_GPIO_WritePin(ADS_RESET_GPIO_Port, ADS_RESET_Pin, GPIO_PIN_RESET);
  ads1299_delay_us(T_RESET_US);
  HAL_GPIO_WritePin(ADS_RESET_GPIO_Port, ADS_RESET_Pin, GPIO_PIN_SET);
  ads1299_delay_us(T_RESET_WAIT_US);

  /* The chip wakes up in RDATAC mode, where it ignores register commands */
  st = command(dev, CMD_SDATAC);
  if (st == ADS1299_OK)
  {
    st = rreg(dev, REG_ID, &dev->id);
  }
  if (st != ADS1299_OK)
  {
    return st;
  }
  if ((dev->id & 0x1Cu) != 0x1Cu || (dev->id & 0x03u) == 0x03u)
  {
    return ADS1299_ERR_ID;
  }
  dev->num_channels = (uint8_t)(4u + 2u * (dev->id & 0x03u));

  st = wreg(dev, REG_CONFIG3, CONFIG3_VALUE);
  if (st != ADS1299_OK)
  {
    return st;
  }
  delay_ms(T_REF_MS);

  st = write_config(dev, cfg);
  dev->ready = (st == ADS1299_OK);
  return st;
}

ads1299_status_t ads1299_configure(ads1299_t *dev, const ads1299_config_t *cfg)
{
  if (!config_valid(cfg))
  {
    return ADS1299_ERR_PARAM;
  }
  if (!dev->ready || dev->running)
  {
    return ADS1299_ERR_STATE;
  }
  return write_config(dev, cfg);
}

ads1299_status_t ads1299_start(ads1299_t *dev)
{
  ads1299_status_t st;

  if (!dev->ready || dev->running)
  {
    return ADS1299_ERR_STATE;
  }
  dev->ring_head = 0u;
  dev->ring_tail = 0u;
  dev->drdy_count = 0u;
  dev->overruns = 0u;
  dev->frame_errors = 0u;
  dev->spi_errors = 0u;
  dev->ring_drops = 0u;
  dev->busy = false;

  /* RDATAC before START: there is no DRDY yet, so the command cannot fall into the
     keep-out window around DRDY (Figure 46), and the first sample is not lost. */
  st = command(dev, CMD_RDATAC);
  if (st != ADS1299_OK)
  {
    return st;
  }
  dev->running = true;
  HAL_GPIO_WritePin(ADS_START_GPIO_Port, ADS_START_Pin, GPIO_PIN_SET);
  return ADS1299_OK;
}

ads1299_status_t ads1299_stop(ads1299_t *dev)
{
  /* 4, 2, 1 ms at 250, 500, 1000 SPS; 1 ms above */
  const uint32_t period_ms = (dev->config.rate >= ADS1299_1000SPS)
                           ? (1u << ((uint32_t)dev->config.rate - (uint32_t)ADS1299_1000SPS)) : 1u;

  if (!dev->running)
  {
    return ADS1299_ERR_STATE;
  }
  /* The conversion in progress still completes; let it be read so SDATAC meets no DRDY */
  HAL_GPIO_WritePin(ADS_START_GPIO_Port, ADS_START_Pin, GPIO_PIN_RESET);
  delay_ms(period_ms + 1u);
  dev->running = false;
  if (dev->busy)
  {
    (void)HAL_SPI_Abort(dev->hspi);
    cs_high();
    ads1299_delay_us(T_CSH_US);
    dev->busy = false;
    dev->spi_errors++;
  }
  return command(dev, CMD_SDATAC);
}

bool ads1299_get_sample(ads1299_t *dev, ads1299_sample_t *out)
{
  const uint32_t tail = dev->ring_tail;

  if (tail == dev->ring_head)
  {
    return false;
  }
  __DMB();
  *out = dev->ring[tail % ADS1299_RING_SIZE];
  __DMB();
  dev->ring_tail = tail + 1u;
  return true;
}

ads1299_status_t ads1299_read_reg(ads1299_t *dev, uint8_t reg, uint8_t *value)
{
  if (reg > REG_CONFIG4)
  {
    return ADS1299_ERR_PARAM;
  }
  return (dev->ready && !dev->running) ? rreg(dev, reg, value) : ADS1299_ERR_STATE;
}

ads1299_status_t ads1299_write_reg(ads1299_t *dev, uint8_t reg, uint8_t value)
{
  if (reg == REG_ID || reg > REG_CONFIG4)
  {
    return ADS1299_ERR_PARAM;
  }
  return (dev->ready && !dev->running) ? wreg(dev, reg, value) : ADS1299_ERR_STATE;
}

void ads1299_drdy_isr(ads1299_t *dev)
{
  if (!dev->running)
  {
    return;
  }
  const uint32_t index = dev->drdy_count;
  dev->drdy_count = index + 1u;
  if (dev->busy)
  {
    dev->overruns++;
    return;
  }
  dev->frame_index = index;
  dev->frame_tick = HAL_GetTick();
  dev->busy = true;
  cs_low();
  if (HAL_SPI_TransmitReceive_DMA(dev->hspi, dev->tx, dev->rx,
                                  (uint16_t)(3u + 3u * dev->num_channels)) != HAL_OK)
  {
    ads1299_spi_error_isr(dev);
  }
}

bool ads1299_spi_done_isr(ads1299_t *dev)
{
  const uint8_t *p = dev->rx;
  const uint32_t head = dev->ring_head;

  if (!dev->busy)
  {
    return false;
  }
  ads1299_delay_us(T_4TCLK_US);
  cs_high();
  dev->busy = false;

  /* Status word: 1100, LOFF_STATP[8], LOFF_STATN[8], GPIO[4] */
  if ((p[0] & 0xF0u) != 0xC0u)
  {
    dev->frame_errors++;
    return false;
  }
  if (head - dev->ring_tail >= ADS1299_RING_SIZE)
  {
    dev->ring_drops++;
    return false;
  }
  ads1299_sample_t *s = &dev->ring[head % ADS1299_RING_SIZE];
  s->index = dev->frame_index;
  s->tick_ms = dev->frame_tick;
  s->lead_off_p = (uint8_t)((p[0] << 4) | (p[1] >> 4));
  s->lead_off_n = (uint8_t)((p[1] << 4) | (p[2] >> 4));
  for (uint32_t n = 0u; n < ADS1299_MAX_CHANNELS; n++)
  {
    s->ch[n] = 0;
    if (n < dev->num_channels)
    {
      p += 3;
      const uint32_t code = ((uint32_t)p[0] << 16) | ((uint32_t)p[1] << 8) | p[2];
      s->ch[n] = (int32_t)(code ^ 0x800000u) - 0x800000;   /* sign-extend 24 bits */
    }
  }
  __DMB();
  dev->ring_head = head + 1u;
  return true;
}

void ads1299_spi_error_isr(ads1299_t *dev)
{
  if (!dev->busy)
  {
    return;
  }
  ads1299_delay_us(T_4TCLK_US);
  cs_high();                           /* also resets the chip's serial interface */
  dev->busy = false;
  dev->spi_errors++;
}
