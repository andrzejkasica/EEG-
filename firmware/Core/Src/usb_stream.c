/* usb_stream.c - see usb_stream.h */
#include "usb_stream.h"
#include "cmsis_os.h"
#include "FreeRTOS.h"
#include "task.h"
#include "eeg_frame.h"
#include "usbd_cdc_if.h"

#define BUFFER_SIZE 2048u   /* 8 channels: 220 ms at 250 SPS, 13 ms at 4 kSPS */

volatile uint32_t usb_stream_dropped;

static volatile bool port_open;
static uint8_t buffer[2][BUFFER_SIZE];   /* one is filled while USB sends the other */
static uint32_t filling;
static uint32_t used;

void usb_stream_set_open(bool open)
{
  port_open = open;
}

void usb_stream_put(const ads1299_t *dev, const ads1299_sample_t *s)
{
  if (!port_open)
  {
    used = 0u;                           /* a new program must not get old samples */
    return;
  }
  if (BUFFER_SIZE - used < EEG_FRAME_MAX)
  {
    usb_stream_dropped++;
    return;
  }
  used += eeg_frame_encode(&buffer[filling][used], s, dev->num_channels,
                           dev->config.rate, dev->config.gain);
}

void usb_stream_flush(void)
{
  uint8_t result;

  if (used == 0u)
  {
    return;
  }
  /* The USB interrupt may complete a transfer or close the interface at any time */
  taskENTER_CRITICAL();
  result = port_open ? CDC_Transmit_FS(buffer[filling], (uint16_t)used) : (uint8_t)USBD_FAIL;
  taskEXIT_CRITICAL();
  if (result == (uint8_t)USBD_OK)
  {
    filling ^= 1u;
    used = 0u;
  }
}
