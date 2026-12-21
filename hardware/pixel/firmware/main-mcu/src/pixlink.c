/*
 * pixlink.c —— 串口帧解析（`AA 55 CMD LEN payload CRC8`，与 chain-iap 同一套）
 *
 * 状态机，一个字节一个字节喂（`px_feed()`）：
 *   0 等 AA ｜ 1 等 55 ｜ 2 CMD ｜ 3 LEN ｜ 4 收 payload ｜ 5 收 CRC8 并派发
 * 帧坏（CRC 错、LEN 太深）⇒ 回状态 0 重新等 AA（**能自动重新同步** ✓）
 */
#include "pixlink.h"

volatile uint8_t  px_readings[PX_CELLS];
volatile uint8_t  px_age[PX_CELLS];
volatile uint32_t px_age_ok;
volatile uint32_t px_rd_ok;
volatile uint32_t px_rx_bad;
volatile uint8_t  px_last_cmd;
volatile uint32_t px_bytes;

static uint8_t st;                     /* 状态 */
static uint8_t cmd;
static uint8_t len;
static uint8_t idx;
static uint8_t crc;
static uint8_t buf[PX_MAX_PAYLOAD];

uint8_t px_crc8(uint8_t c, uint8_t d)
{
    uint32_t i;

    c = (uint8_t)(c ^ d);
    for (i = 0u; i < 8u; i++) {
        c = (c & 0x80u) ? (uint8_t)((uint8_t)(c << 1) ^ 0x07u) : (uint8_t)(c << 1);
    }
    return c;
}

static void dispatch(void)
{
    unsigned i;

    px_last_cmd = cmd;
    if (cmd == PX_CMD_READINGS && len == PX_CELLS) {
        for (i = 0u; i < PX_CELLS; i++) {
            px_readings[i] = buf[i];
        }
        px_rd_ok++;
    } else if (cmd == PX_CMD_AGE && len == PX_AGE_BYTES) {
        for (i = 0u; i < PX_CELLS; i++) {
            uint8_t v = buf[i >> 1];

            px_age[i] = (uint8_t)(((i & 1u) != 0u) ? (v >> 4) : (v & 0x0Fu));
        }
        px_age_ok++;
    } else {
        px_rx_bad++;
    }
}

void px_feed(uint8_t b)
{
    px_bytes++;

    switch (st) {
    case 0:
        if (b == PX_SYNC0) {
            st = 1u;
        }
        break;

    case 1:
        if (b == PX_SYNC1) {
            st = 2u;
        } else if (b == PX_SYNC0) {
            st = 1u;                     /* AA AA 55 … ⇒ 别把第二个 AA 丢了 */
        } else {
            st = 0u;
        }
        break;

    case 2:
        cmd = b;
        st = 3u;
        break;

    case 3:
        len = b;
        if (len > (uint8_t)PX_MAX_PAYLOAD) {
            px_rx_bad++;
            st = 0u;
            break;
        }
        crc = px_crc8(0u, cmd);
        crc = px_crc8(crc, len);
        idx = 0u;
        st = (len == 0u) ? 5u : 4u;
        break;

    case 4:
        buf[idx] = b;
        crc = px_crc8(crc, b);
        idx++;
        if (idx >= len) {
            st = 5u;
        }
        break;

    case 5:
        st = 0u;
        if (b == crc) {
            dispatch();
        } else {
            px_rx_bad++;
        }
        break;

    default:
        st = 0u;
        break;
    }
}
