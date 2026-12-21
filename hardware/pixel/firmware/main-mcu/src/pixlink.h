/*
 * pixlink.h —— U1 ↔ U2 的串口帧（**和链上那套完全一样**，省得两边不一致）
 *
 *     [0xAA][0x55][CMD][LEN][payload × LEN][CRC8]
 *     CRC8 = poly 0x07、初值 0，覆盖 CMD、LEN、payload（= chain-iap 的 `crc8()` ✓）
 *
 * 两个来源喂**同一个**解析器（`px_feed()` 逐字节）：
 *     ① USART1 RX  ← U1（链主控）
 *     ② USB-CDC EP2 OUT ← 电脑（**当「假 U1」灌数据**，U1 还没换新固件时用它验屏 ✓）
 *
 * 命令：
 *     0x40 `PX_CMD_READINGS`  载荷 64 B = 8×8 读数（行优先，0…255，一字节一格）
 *     0x41 `PX_CMD_AGE`       ★ 2026-12-22：载荷 32 B = 64 格 × 4 bit 的**读数年龄**
 *                             （低 4 位 = 偶数格、高 4 位 = 奇数格）
 *                             0 = 本轮刚答｜1…8 = 没答、还在保持上一次｜15 = 开机到现在一次都没答过
 *                             ⇒ 屏上：新鲜的按档位色｜旧的压暗一半｜没答过的画深灰（CDC 不动 ✓）
 */
#ifndef PIXLINK_H
#define PIXLINK_H

#include <stdint.h>

#define PX_SYNC0          0xAAu
#define PX_SYNC1          0x55u
#define PX_CMD_READINGS   0x40u
#define PX_CMD_AGE        0x41u

#define PX_CELLS          64u          /* 8×8 */
#define PX_AGE_BYTES      32u          /* 64 格 × 4 bit */
#define PX_MAX_PAYLOAD    64u

void px_feed(uint8_t b);               /* 喂 1 个字节 */

extern volatile uint8_t  px_readings[PX_CELLS];   /* 最近一帧读数 */
extern volatile uint8_t  px_age[PX_CELLS];        /* ★ 2026-12-22：每格的读数年龄（0/1…8/15）*/
extern volatile uint32_t px_age_ok;               /* 收下几帧合法的 0x41（变化 = 年龄更新了）*/
extern volatile uint32_t px_rd_ok;                /* 收下几帧合法读数（变化 = 有新数据）*/
extern volatile uint32_t px_rx_bad;               /* CRC 错 / 长度不对 */
extern volatile uint8_t  px_last_cmd;             /* 最后一条成功收到的 CMD（诊断）*/
extern volatile uint32_t px_bytes;                /* 一共喂进来多少字节（诊断）*/

uint8_t px_crc8(uint8_t crc, uint8_t d);

#endif /* PIXLINK_H */
