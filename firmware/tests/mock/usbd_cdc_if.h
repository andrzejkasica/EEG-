#include <stdint.h>
enum { USBD_OK, USBD_BUSY, USBD_FAIL };
uint8_t CDC_Transmit_FS(uint8_t *buf, uint16_t len);
