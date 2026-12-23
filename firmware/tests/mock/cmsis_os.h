#ifndef MOCK_OS_H
#define MOCK_OS_H
#include <stdint.h>
typedef void *osThreadId_t;
typedef int osPriority_t;
typedef struct { const char *name; uint32_t stack_size; osPriority_t priority; } osThreadAttr_t;
#define osPriorityAboveNormal 32
#define osFlagsWaitAny 0u
#define osFlagsError 0x80000000u
int osDelay(uint32_t ticks);
osThreadId_t osThreadNew(void (*func)(void *), void *arg, const osThreadAttr_t *attr);
uint32_t osThreadFlagsSet(osThreadId_t id, uint32_t flags);
uint32_t osThreadFlagsWait(uint32_t flags, uint32_t options, uint32_t timeout);
#endif
