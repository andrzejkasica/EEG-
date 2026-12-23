/* Just enough HAL for ads1299.c to compile on a PC. Behaviour is in ../test_ads1299.c */
#ifndef MOCK_HAL_H
#define MOCK_HAL_H
#include <stddef.h>
#include <stdint.h>
typedef struct { int unused; } SPI_HandleTypeDef;
typedef enum { HAL_OK, HAL_ERROR, HAL_BUSY, HAL_TIMEOUT } HAL_StatusTypeDef;
typedef enum { GPIO_PIN_RESET, GPIO_PIN_SET } GPIO_PinState;
#define __DMB() __asm__ volatile("" ::: "memory")
void HAL_GPIO_WritePin(int port, uint16_t pin, GPIO_PinState s);
uint32_t HAL_GetTick(void);
HAL_StatusTypeDef HAL_SPI_TransmitReceive(SPI_HandleTypeDef *h, uint8_t *tx, uint8_t *rx, uint16_t n, uint32_t timeout);
HAL_StatusTypeDef HAL_SPI_TransmitReceive_DMA(SPI_HandleTypeDef *h, uint8_t *tx, uint8_t *rx, uint16_t n);
HAL_StatusTypeDef HAL_SPI_Abort(SPI_HandleTypeDef *h);
/* used by ads_task.c */
void HAL_GPIO_TogglePin(int port, uint16_t pin);
void Error_Handler(void);
typedef struct { uint32_t CTRL, CYCCNT; } mock_dwt_t;
typedef struct { uint32_t DEMCR; } mock_coredebug_t;
extern mock_coredebug_t mock_coredebug;
extern uint32_t SystemCoreClock;
mock_dwt_t *mock_dwt(void);              /* every access moves the simulated time on */
#define DWT mock_dwt()
#define CoreDebug (&mock_coredebug)
#define CoreDebug_DEMCR_TRCENA_Msk 1u
#define DWT_CTRL_CYCCNTENA_Msk 1u
#endif
