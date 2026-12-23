/*
 * ads_command.h - text commands from the PC, one per line:
 *
 *   SET input=electrode|short|test gain=1|2|4|6|8|12|24 rate=250|500|1000|2000|4000
 *
 * Any subset, in any order. A line with a mistake is ignored completely. There is no reply:
 * every frame carries the active settings (eeg_frame.h).
 */
#ifndef ADS_COMMAND_H
#define ADS_COMMAND_H

#include <stdbool.h>
#include "ads1299.h"

/* From the USB interrupt, with bytes in any chunks. Returns true when a SET line is waiting. */
bool ads_command_receive(const uint8_t *buf, uint32_t len);

/* From the ADS task: applies the waiting line to cfg. Returns false, cfg unchanged, if there
   is none, it is not valid, or it changes nothing. */
bool ads_command_take(ads1299_config_t *cfg);

#endif /* ADS_COMMAND_H */
