/*
 * ads_task.c - see ads_task.h. Kept outside the CubeMX files so a regeneration does not touch it.
 */
#include "ads_task.h"
#include "main.h"
#include "cmsis_os.h"
#include "usb_stream.h"

#define FLAG_SAMPLE        0x01u
#define SAMPLE_TIMEOUT_MS  200u    /* no sample for this long: power-cycle the chip */
#define RETRY_MS           1000u

ads1299_t ads_dev;
ads1299_sample_t ads_last_sample;
volatile ads1299_status_t ads_last_status;

static SPI_HandleTypeDef *ads_hspi;
static osThreadId_t ads_thread;
static const osThreadAttr_t ads_thread_attr =
{
  .name = "adsTask",
  .stack_size = 256u * 4u,
  .priority = (osPriority_t)osPriorityAboveNormal,
};

void ads1299_delay_us(uint32_t us)
{
  const uint32_t start = DWT->CYCCNT;
  const uint32_t cycles = us * (SystemCoreClock / 1000000u);

  while (DWT->CYCCNT - start < cycles) { }
}

void HAL_GPIO_EXTI_Callback(uint16_t pin)
{
  if (pin == ADS_DRDY_Pin)
  {
    ads1299_drdy_isr(&ads_dev);
  }
}

void HAL_SPI_TxRxCpltCallback(SPI_HandleTypeDef *hspi)
{
  if (hspi == ads_dev.hspi && ads1299_spi_done_isr(&ads_dev))
  {
    (void)osThreadFlagsSet(ads_thread, FLAG_SAMPLE);
  }
}

void HAL_SPI_ErrorCallback(SPI_HandleTypeDef *hspi)
{
  if (hspi == ads_dev.hspi)
  {
    ads1299_spi_error_isr(&ads_dev);
  }
}

static void sample_loop(void)
{
  uint32_t led_tick = HAL_GetTick();

  for (;;)
  {
    const uint32_t flags = osThreadFlagsWait(FLAG_SAMPLE, osFlagsWaitAny, SAMPLE_TIMEOUT_MS);
    if ((flags & osFlagsError) != 0u)
    {
      return;
    }
    while (ads1299_get_sample(&ads_dev, &ads_last_sample))
    {
      usb_stream_put(&ads_dev, &ads_last_sample);
    }
    usb_stream_flush();
    if (HAL_GetTick() - led_tick >= 1000u)
    {
      led_tick += 1000u;
      HAL_GPIO_TogglePin(LED_1_GPIO_Port, LED_1_Pin);
    }
  }
}

static void ads_task(void *argument)
{
  const ads1299_config_t config = ADS1299_CONFIG_DEFAULT;
  (void)argument;

  for (;;)
  {
    ads_last_status = ads1299_init(&ads_dev, ads_hspi, &config);
    if (ads_last_status == ADS1299_OK)
    {
      ads_last_status = ads1299_start(&ads_dev);
    }
    if (ads_last_status == ADS1299_OK)
    {
      HAL_GPIO_WritePin(LED_2_GPIO_Port, LED_2_Pin, GPIO_PIN_RESET);
      sample_loop();                   /* returns only when samples stop */
    }
    HAL_GPIO_WritePin(LED_1_GPIO_Port, LED_1_Pin, GPIO_PIN_RESET);
    HAL_GPIO_WritePin(LED_2_GPIO_Port, LED_2_Pin, GPIO_PIN_SET);
    osDelay(RETRY_MS);
  }
}

void ads_task_start(SPI_HandleTypeDef *hspi)
{
  /* Cycle counter for ads1299_delay_us() */
  CoreDebug->DEMCR |= CoreDebug_DEMCR_TRCENA_Msk;
  DWT->CTRL |= DWT_CTRL_CYCCNTENA_Msk;

  ads_hspi = hspi;
  ads_thread = osThreadNew(ads_task, NULL, &ads_thread_attr);
  if (ads_thread == NULL)
  {
    Error_Handler();
  }
}
