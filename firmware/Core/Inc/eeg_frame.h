/*
 * eeg_frame.h - one sample packed for the PC. The PC side is software/acquisition/framing.py.
 *
 *  byte     content (big-endian)
 *  0-1      sync: A5 5A
 *  2        format version: 1
 *  3        number of channels n (4, 6 or 8)
 *  4        settings: bits 6-4 = CONFIG1 DR code, bits 2-0 = CHnSET gain code
 *  5-8      sample counter since start; a jump means samples were lost, a restart begins at 0
 *  9        lead-off P bits (bit 0 = channel 1)
 *  10       lead-off N bits
 *  11...    n x signed 24-bit codes
 *  last 2   CRC-16/CCITT-FALSE of all bytes before it
 *
 * Length 13 + 3n: 25 bytes for 4 channels, 37 for 8.
 */
#ifndef EEG_FRAME_H
#define EEG_FRAME_H

#include <stdint.h>
#include "ads1299.h"

#define EEG_FRAME_VERSION  1u
#define EEG_FRAME_MAX      (13u + 3u * ADS1299_MAX_CHANNELS)

/* Writes one frame to out (EEG_FRAME_MAX bytes of room) and returns its length */
uint32_t eeg_frame_encode(uint8_t *out, const ads1299_sample_t *s, uint8_t num_channels,
                          ads1299_rate_t rate, ads1299_gain_t gain);

#endif /* EEG_FRAME_H */
