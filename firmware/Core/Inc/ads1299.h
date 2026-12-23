/*
 * ads1299.h - driver for the ADS1299 / ADS1299-4 / ADS1299-6 EEG front end.
 *
 * Datasheet: SBAS499C. Board procedure: docs/firmware/ads1299-power-up.md.
 *
 * Board independent: uses the ADS_*_Pin names CubeMX writes to main.h and the SPI handle
 * passed to ads1299_init(), so the same file runs on board revisions A and B.
 *
 * Contexts:
 *  - ads1299_init/configure/start/stop/read_reg/write_reg: one task only (they call osDelay).
 *  - ads1299_drdy_isr / spi_done_isr / spi_error_isr: interrupts, all at the same priority.
 *  - ads1299_get_sample: one consumer task.
 *
 * SPI: mode 1, SCLK <= 4 MHz. Faster needs a gap between command bytes (tSDECODE).
 */
#ifndef ADS1299_H
#define ADS1299_H

#include <stdbool.h>
#include <stdint.h>
#include "stm32f4xx_hal.h"

#define ADS1299_MAX_CHANNELS  8u
#define ADS1299_FRAME_MAX     (3u + 3u * ADS1299_MAX_CHANNELS)
#define ADS1299_RING_SIZE     64u    /* samples, power of two: 256 ms at 250 SPS */

typedef enum
{
  ADS1299_OK = 0,
  ADS1299_ERR_PARAM,     /* setting not allowed */
  ADS1299_ERR_STATE,     /* not possible now, e.g. register access while sampling */
  ADS1299_ERR_SPI,       /* HAL SPI error or timeout */
  ADS1299_ERR_ID,        /* no ADS1299 answered; the byte read is in dev->id */
  ADS1299_ERR_VERIFY     /* a register read back wrong; its address is in dev->bad_reg */
} ads1299_status_t;

/* CONFIG1 DR bits. 16k and 8k SPS are left out: a 27-byte frame takes 96 us at 2.25 MHz. */
typedef enum
{
  ADS1299_4000SPS = 2,
  ADS1299_2000SPS = 3,
  ADS1299_1000SPS = 4,
  ADS1299_500SPS  = 5,
  ADS1299_250SPS  = 6
} ads1299_rate_t;

/* CHnSET GAIN bits */
typedef enum
{
  ADS1299_GAIN_1 = 0, ADS1299_GAIN_2, ADS1299_GAIN_4, ADS1299_GAIN_6,
  ADS1299_GAIN_8, ADS1299_GAIN_12, ADS1299_GAIN_24
} ads1299_gain_t;

/* CHnSET MUX bits */
typedef enum
{
  ADS1299_INPUT_ELECTRODE = 0,
  ADS1299_INPUT_SHORTED   = 1,   /* noise and offset check */
  ADS1299_INPUT_TEST      = 5    /* internal square wave, about 1 Hz, VREF/2400 = 1.875 mV */
} ads1299_input_t;

typedef struct
{
  ads1299_rate_t  rate;
  ads1299_gain_t  gain;
  ads1299_input_t input;
  uint8_t channels;      /* bit 0 = channel 1; the others are powered down */
  uint8_t bias_channels; /* channels averaged for the bias electrode; use only connected ones */
  bool    lead_off;      /* 6 nA DC lead-off detection on the active channels and REF */
} ads1299_config_t;

/* 250 SPS, gain 24, electrodes, every channel on and used for bias, lead-off detection off */
#define ADS1299_CONFIG_DEFAULT { ADS1299_250SPS, ADS1299_GAIN_24, ADS1299_INPUT_ELECTRODE, 0xFFu, 0xFFu, false }

typedef struct
{
  uint32_t index;        /* counts DRDY edges since start; a jump means samples were lost */
  uint32_t tick_ms;      /* HAL tick at DRDY */
  uint8_t  lead_off_p;   /* bit 0 = channel 1 electrode off; valid only with lead_off on */
  uint8_t  lead_off_n;   /* lowest active channel's bit = REF electrode off */
  int32_t  ch[ADS1299_MAX_CHANNELS];  /* signed 24-bit codes; absent channels are 0 */
} ads1299_sample_t;

typedef struct
{
  SPI_HandleTypeDef *hspi;
  ads1299_config_t   config;
  uint8_t            id;
  uint8_t            num_channels;     /* 4, 6 or 8, read from the chip */
  uint8_t            bad_reg;
  bool               ready;            /* init succeeded */

  volatile bool      running;
  volatile bool      busy;             /* a frame is being read by DMA */
  volatile uint32_t  drdy_count;
  volatile uint32_t  overruns;         /* DRDY came before the last frame was read */
  volatile uint32_t  frame_errors;     /* status word did not start with 1100 */
  volatile uint32_t  spi_errors;
  volatile uint32_t  ring_drops;       /* consumer too slow */

  uint32_t           frame_tick;
  uint32_t           frame_index;
  uint8_t            tx[ADS1299_FRAME_MAX];   /* stays zero; in RAM so any DMA can read it */
  uint8_t            rx[ADS1299_FRAME_MAX];
  ads1299_sample_t   ring[ADS1299_RING_SIZE];
  volatile uint32_t  ring_head;        /* written by the interrupt */
  volatile uint32_t  ring_tail;        /* written by the consumer */
} ads1299_t;

/* Full power-up: about 3.6 s, most of it waiting for VCAP1. Can be called again to recover. */
ads1299_status_t ads1299_init(ads1299_t *dev, SPI_HandleTypeDef *hspi, const ads1299_config_t *cfg);

/* Change the settings while stopped. Every register is read back and compared. */
ads1299_status_t ads1299_configure(ads1299_t *dev, const ads1299_config_t *cfg);

ads1299_status_t ads1299_start(ads1299_t *dev);
ads1299_status_t ads1299_stop(ads1299_t *dev);

/* Takes the oldest sample. Returns false if there is none. */
bool ads1299_get_sample(ads1299_t *dev, ads1299_sample_t *out);

/* Only while stopped */
ads1299_status_t ads1299_read_reg(ads1299_t *dev, uint8_t reg, uint8_t *value);
ads1299_status_t ads1299_write_reg(ads1299_t *dev, uint8_t reg, uint8_t value);

void ads1299_drdy_isr(ads1299_t *dev);
/* Returns true if a new sample was stored */
bool ads1299_spi_done_isr(ads1299_t *dev);
void ads1299_spi_error_isr(ads1299_t *dev);

/* Provided by the application: busy-wait of at least `us` microseconds, callable from interrupts */
void ads1299_delay_us(uint32_t us);

#endif /* ADS1299_H */
