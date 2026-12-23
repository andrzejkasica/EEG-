/*
 * Runs usb_stream.c and eeg_frame.c against a fake USB port and writes every byte the PC
 * would receive to the file given as argument. check_frames.py decodes it with the PC code.
 */
#include <stdio.h>
#include <string.h>
#include "usb_stream.h"
#include "usbd_cdc_if.h"

int critical;
static FILE *out;
static uint8_t *pending; static uint16_t pending_len; static uint8_t copy[4096];
static int failures, transfers;
#define CHECK(c) do { if (!(c)) { fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #c); failures++; } } while (0)

uint8_t CDC_Transmit_FS(uint8_t *buf, uint16_t len)
{
  CHECK(critical == 1); CHECK(len > 0);
  if (pending) return USBD_BUSY;
  pending = buf; pending_len = len; memcpy(copy, buf, len); transfers++;
  return USBD_OK;
}
static void usb_done(void)
{
  if (!pending) return;
  CHECK(!memcmp(copy, pending, pending_len));       /* not touched while USB was sending it */
  fwrite(pending, 1, pending_len, out); pending = NULL;
}

static ads1299_t dev;
static uint32_t base = 0x01FEFF00u;                 /* exercises every byte of the counter */
static void sample(uint32_t i)
{
  ads1299_sample_t s = { .index = base + i, .lead_off_p = (uint8_t)i, .lead_off_n = (uint8_t)(i >> 8) };
  for (int n = 0; n < dev.num_channels; n++) s.ch[n] = (n & 1) ? -0x800000 + (int32_t)i : 0x7FFFFF - (int32_t)i * (n + 1);
  usb_stream_put(&dev, &s); usb_stream_flush(); CHECK(critical == 0);
}

int main(int argc, char **argv)
{
  (void)argc; out = fopen(argv[1], "wb");
  uint32_t i = 0;
  dev.num_channels = 4; dev.config.rate = ADS1299_250SPS; dev.config.gain = ADS1299_GAIN_24;
  for (; i < 5; i++) sample(i);                     /* port closed: nothing is sent */
  CHECK(transfers == 0);
  usb_stream_set_open(true);
  for (; i < 100; i++) { sample(i); usb_done(); }   /* PC keeps up: one transfer per sample */
  CHECK(transfers == 95);
  for (; i < 200; i++) { sample(i); if (i % 7 == 0) usb_done(); }   /* slower: frames are grouped */
  CHECK(usb_stream_dropped == 0);
  for (; i < 400; i++) sample(i);                   /* PC stops reading: drop, do not block */
  CHECK(usb_stream_dropped > 0);
  usb_done(); sample(i++); usb_done(); usb_done();
  for (; i < 420; i++) { sample(i); usb_done(); }
  sample(i++); sample(i++);                         /* one in flight, one waiting */
  usb_stream_set_open(false); usb_done(); sample(i++);
  CHECK(!pending);
  dev.num_channels = 8; dev.config.rate = ADS1299_1000SPS; dev.config.gain = ADS1299_GAIN_12; dev.config.input = ADS1299_INPUT_TEST;
  usb_stream_set_open(true);                        /* new program: starts with a fresh sample */
  base = 0u;
  for (i = 0; i < 50; i++) { sample(i); usb_done(); }
  printf("%u\n", (unsigned)usb_stream_dropped);
  fclose(out);
  return failures != 0;
}
