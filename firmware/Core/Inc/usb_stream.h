/*
 * usb_stream.h - sends samples to the PC over the USB serial port.
 *
 * Sends only while a program has the port open (DTR set). Frames that arrive while USB is
 * still busy are collected and sent together. If the PC stops reading, frames are dropped
 * and the frame's sample counter shows the gap; sampling itself never waits for USB.
 */
#ifndef USB_STREAM_H
#define USB_STREAM_H

#include <stdbool.h>
#include "ads1299.h"

/* Called from the USB interrupt when the PC opens or closes the port */
void usb_stream_set_open(bool open);

/* Both from the ADS task only */
void usb_stream_put(const ads1299_t *dev, const ads1299_sample_t *s);
void usb_stream_flush(void);

extern volatile uint32_t usb_stream_dropped;   /* frames lost because the PC did not read */

#endif /* USB_STREAM_H */
