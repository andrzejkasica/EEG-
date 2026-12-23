extern int critical;
#define taskENTER_CRITICAL() (critical++)
#define taskEXIT_CRITICAL()  (critical--)
