/*
 * The whole firmware path on a PC: simulated chip -> driver -> ads_task -> usb_stream. Commands
 * go in as USB packets; the bytes the PC would receive go to the file given as argument and
 * check_task.py decodes them with the PC code.
 */
#include <setjmp.h>
#include <stdlib.h>
#include "ads_task.h"
#include "ads_command.h"
#include "usb_stream.h"
#include "usbd_cdc_if.h"

void HAL_GPIO_EXTI_Callback(uint16_t pin);
void HAL_SPI_TxRxCpltCallback(SPI_HandleTypeDef *hspi);
void HAL_SPI_ErrorCallback(SPI_HandleTypeDef *hspi);
#define SIM_DRDY()      HAL_GPIO_EXTI_Callback(ADS_DRDY_Pin)
#define SIM_SPI_DONE()  HAL_SPI_TxRxCpltCallback(&spi)
#define SIM_SPI_ERROR() HAL_SPI_ErrorCallback(&spi)
#include "sim_ads1299.h"

int critical;
uint32_t SystemCoreClock = 72000000u;
mock_coredebug_t mock_coredebug;
static mock_dwt_t dwt;
static uint32_t flags, toggles;
static void (*thread)(void *);
static FILE *out;
static jmp_buf done;

mock_dwt_t *mock_dwt(void) { c.now += 100; dwt.CYCCNT = (uint32_t)(c.now * 72u / 1000u); return &dwt; }
void HAL_GPIO_TogglePin(int port, uint16_t pin) { (void)port; CHECK(pin == LED_1_Pin); toggles++; }
void Error_Handler(void) { abort(); }
osThreadId_t osThreadNew(void (*f)(void *), void *a, const osThreadAttr_t *t) { (void)a; (void)t; thread = f; return &thread; }
uint32_t osThreadFlagsSet(osThreadId_t id, uint32_t f) { CHECK(id == &thread); return flags |= f; }
uint8_t CDC_Transmit_FS(uint8_t *buf, uint16_t len) { fwrite(buf, 1, len, out); return USBD_OK; }

static void pc_sends(const char *text) { ads_task_receive((const uint8_t *)text, (uint32_t)strlen(text)); }

/* What happens on the bench, by simulated time since the first sample */
static void bench(uint64_t ms)
{
  static int step;
  if (step == 0 && ms >= 1000) { step++; pc_sends("\nSET input=short ra"); }
  if (step == 1 && ms >= 1010) { step++; pc_sends("te=1000 gain=12\r\n"); }
  if (step == 2 && ms >= 1500) { step++; pc_sends("SET gain=5\n"); pc_sends("SET gain=24 bogus\n"); pc_sends("SET \n"); }
  if (step == 3 && ms >= 1700) { step++; pc_sends("SET rate=1000\n"); }      /* already active: no restart */
  /* between two samples, all handled: every conversion so far reached the PC, also the last
     ones before the settings changed */
  if (step == 4 && ms >= 1990 && !flags && !c.dma_rx && c.now - c.last_drdy > MS / 2)
  { step++; CHECK(ftell(out) == 25L * c.conversions); CHECK(c.conversions > 700); }
  if (step == 5 && ms >= 2000) { step++; c.converting = 0; }                    /* chip stops */
  if (step == 6 && ms >= 8000) { step++; pc_sends("SET input=test\n"); }
  if (step == 7 && ms >= 9000) { step++; longjmp(done, 1); }
}

uint32_t osThreadFlagsWait(uint32_t want, uint32_t options, uint32_t timeout)
{
  static uint64_t first;
  const uint64_t end = c.now + timeout * MS;
  (void)options;
  if (!first) first = c.now;
  while (!(flags & want))
  {
    if (c.now >= end) return osFlagsError;
    run_until(c.now + MS / 20);
    bench((c.now - first) / MS);
  }
  const uint32_t got = flags & want;
  flags &= ~want;
  return got;
}

static void test_commands(void)
{
  ads1299_config_t k = ADS1299_CONFIG_DEFAULT; const ads1299_config_t before = k;
  static const char *const bad[] = { "SET", "SET ", "SET gain=", "SET gain=3", "SET gain=240", "SET rate=8000", "SET input=x",
                                     "SET gain=1 rate=9", "set gain=1", "GAIN=1", "SET gain =1", "DFU" };
  char line[200];
  test_name = "commands";
  for (unsigned i = 0; i < sizeof bad / sizeof *bad; i++)
  {
    snprintf(line, sizeof line, "%s\n", bad[i]);
    ads_command_receive((uint8_t *)line, (uint32_t)strlen(line));
    CHECK(!ads_command_take(&k)); CHECK(!memcmp(&k, &before, sizeof k));
  }
  memset(line, 'A', sizeof line); memcpy(line, "SET gain=1 ", 11); line[199] = '\n';      /* too long */
  CHECK(!ads_command_receive((uint8_t *)line, 200)); CHECK(!ads_command_take(&k));
  const char *two = "SET gain=1\nSET rate=4000 gain=2 input=test\nnoise\n";                 /* last one counts */
  CHECK(ads_command_receive((const uint8_t *)two, (uint32_t)strlen(two)));
  CHECK(ads_command_take(&k)); CHECK(!ads_command_take(&k)); CHECK(critical == 0);
  CHECK(k.gain == ADS1299_GAIN_2 && k.rate == ADS1299_4000SPS && k.input == ADS1299_INPUT_TEST && k.channels == 0xFF);
}

int main(int argc, char **argv)
{
  (void)argc;
  test_commands();
  test_name = "task"; out = fopen(argv[1], "wb");
  chip_new(4);
  for (int i = 0; i < 4; i++) c.code[i] = 1000 * (i + 1);
  usb_stream_set_open(true);
  ads_task_start(&spi);
  if (!setjmp(done)) thread(NULL);
  CHECK(toggles >= 3 && !c.pin[LED_2_Pin] && ads_last_status == ADS1299_OK);
  CHECK(c.reg[1] == 0x94 && c.reg[2] == 0xD0 && c.reg[5] == 0x55);
  fclose(out);
  if (!failures) puts("firmware task test passed");
  return failures != 0;
}
