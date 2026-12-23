/* eeg_frame.c - see eeg_frame.h */
#include "eeg_frame.h"

static uint16_t crc16(const uint8_t *p, uint32_t len)
{
  uint16_t crc = 0xFFFFu;

  while (len-- > 0u)
  {
    crc ^= (uint16_t)((uint16_t)*p++ << 8);
    for (int i = 0; i < 8; i++)
    {
      crc = (uint16_t)((crc & 0x8000u) ? ((uint32_t)crc << 1) ^ 0x1021u : (uint32_t)crc << 1);
    }
  }
  return crc;
}

uint32_t eeg_frame_encode(uint8_t *out, const ads1299_sample_t *s, uint8_t num_channels,
                          const ads1299_config_t *cfg)
{
  const uint8_t input = (cfg->input == ADS1299_INPUT_TEST) ? 2u : (uint8_t)cfg->input;
  uint8_t *p = out;

  *p++ = 0xA5u;
  *p++ = 0x5Au;
  *p++ = EEG_FRAME_VERSION;
  *p++ = num_channels;
  *p++ = (uint8_t)((input << 6) | ((uint8_t)cfg->rate << 3) | (uint8_t)cfg->gain);
  *p++ = (uint8_t)(s->index >> 24);
  *p++ = (uint8_t)(s->index >> 16);
  *p++ = (uint8_t)(s->index >> 8);
  *p++ = (uint8_t)s->index;
  *p++ = s->lead_off_p;
  *p++ = s->lead_off_n;
  for (uint32_t n = 0u; n < num_channels; n++)
  {
    const uint32_t code = (uint32_t)s->ch[n];
    *p++ = (uint8_t)(code >> 16);
    *p++ = (uint8_t)(code >> 8);
    *p++ = (uint8_t)code;
  }
  const uint16_t crc = crc16(out, (uint32_t)(p - out));
  *p++ = (uint8_t)(crc >> 8);
  *p++ = (uint8_t)crc;
  return (uint32_t)(p - out);
}
