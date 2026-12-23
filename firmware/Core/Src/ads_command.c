/* ads_command.c - see ads_command.h */
#include "ads_command.h"
#include <string.h>
#include "FreeRTOS.h"
#include "task.h"

#define LINE_MAX_LEN 64u

typedef struct { const char *text; uint8_t code; } option_t;

static const option_t inputs[] = { { "electrode", ADS1299_INPUT_ELECTRODE }, { "short", ADS1299_INPUT_SHORTED },
                                   { "test", ADS1299_INPUT_TEST }, { NULL, 0u } };
static const option_t gains[]  = { { "1", ADS1299_GAIN_1 }, { "2", ADS1299_GAIN_2 }, { "4", ADS1299_GAIN_4 },
                                   { "6", ADS1299_GAIN_6 }, { "8", ADS1299_GAIN_8 }, { "12", ADS1299_GAIN_12 },
                                   { "24", ADS1299_GAIN_24 }, { NULL, 0u } };
static const option_t rates[]  = { { "250", ADS1299_250SPS }, { "500", ADS1299_500SPS }, { "1000", ADS1299_1000SPS },
                                   { "2000", ADS1299_2000SPS }, { "4000", ADS1299_4000SPS }, { NULL, 0u } };

static char line[LINE_MAX_LEN];          /* being received, interrupt only */
static uint32_t line_len;
static bool line_too_long;
static char waiting[LINE_MAX_LEN];       /* last complete SET line; a newer one replaces it */
static volatile bool is_waiting;

bool ads_command_receive(const uint8_t *buf, uint32_t len)
{
  for (uint32_t i = 0u; i < len; i++)
  {
    const char c = (char)buf[i];
    if (c == '\n' || c == '\r')
    {
      line[line_len] = '\0';
      if (!line_too_long && strncmp(line, "SET ", 4u) == 0)
      {
        memcpy(waiting, line, line_len + 1u);
        is_waiting = true;
      }
      line_len = 0u;
      line_too_long = false;
    }
    else if (line_len < LINE_MAX_LEN - 1u)
    {
      line[line_len++] = c;
    }
    else
    {
      line_too_long = true;
    }
  }
  return is_waiting;
}

static bool lookup(const option_t *options, const char *text, uint8_t *code)
{
  for (; options->text != NULL; options++)
  {
    if (strcmp(options->text, text) == 0)
    {
      *code = options->code;
      return true;
    }
  }
  return false;
}

bool ads_command_take(ads1299_config_t *cfg)
{
  ads1299_config_t next = *cfg;
  char text[LINE_MAX_LEN];
  char *save = NULL;
  uint8_t code;
  uint32_t count = 0u;

  taskENTER_CRITICAL();
  const bool found = is_waiting;
  is_waiting = false;
  memcpy(text, waiting, sizeof(text));
  taskEXIT_CRITICAL();
  if (!found)
  {
    return false;
  }
  for (char *word = strtok_r(&text[4], " ", &save); word != NULL; word = strtok_r(NULL, " ", &save))
  {
    if (strncmp(word, "input=", 6u) == 0 && lookup(inputs, word + 6, &code))
    {
      next.input = (ads1299_input_t)code;
    }
    else if (strncmp(word, "gain=", 5u) == 0 && lookup(gains, word + 5, &code))
    {
      next.gain = (ads1299_gain_t)code;
    }
    else if (strncmp(word, "rate=", 5u) == 0 && lookup(rates, word + 5, &code))
    {
      next.rate = (ads1299_rate_t)code;
    }
    else
    {
      return false;
    }
    count++;
  }
  if (count == 0u || (next.input == cfg->input && next.gain == cfg->gain && next.rate == cfg->rate))
  {
    return false;                        /* nothing to change: do not interrupt sampling */
  }
  *cfg = next;
  return true;
}
