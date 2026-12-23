/*
 * ads_task.h - runs the ADS1299: power-up, sampling, recovery. Call ads_task_start()
 * from main() after osKernelInitialize(), with the SPI handle the ADS1299 is on.
 *
 * LED_1 toggles once per second while samples arrive. LED_2 is on after an error.
 */
#ifndef ADS_TASK_H
#define ADS_TASK_H

#include "ads1299.h"

/* For the debugger (SWD live watch) until the samples are streamed over USB */
extern ads1299_t ads_dev;
extern ads1299_sample_t ads_last_sample;
extern volatile ads1299_status_t ads_last_status;

void ads_task_start(SPI_HandleTypeDef *hspi);

#endif /* ADS_TASK_H */
