/*
 * chain.h —— 链上 IAP 台架最小验证（2 颗 CH32V003）的共用定义
 *
 * 设计口径（细节与依据见 ../README.md）：
 *   物理层：一根 DATA 线，空闲高（外部 10 kΩ 上拉），说话的一方推挽驱动、另一方高阻输入
 *   符号  ：一个**低脉冲**，宽度编码（单位 µs，时间基准 = SYSTICK，实测 ≈1 MHz）
 *             起始位 24 ｜ '0' 2 ｜ '1' 14 ｜ 位周期 18（⇒ ≈45 kbit/s；2026-12-17 拉宽）
 *   字节  ：起始位 + 8 位（MSB 先出）；每个字节都自带起始位 ⇒ 收端不用恢复时钟
 *   帧    ：[0xAA][0x55][CMD][LEN][LEN 字节载荷][CRC8]
 *
 * 引脚（与最终像素板一致）：PC1 = 上游（收）｜ PD2 = 下游（发）｜ PC6 = LED（WS2812）
 * ★ PD1（SWIO）一个字不碰。
 */
#ifndef CHAIN_H
#define CHAIN_H

#include <stdint.h>

/* ── 帧 ── */
#define CH_SYNC0      0xAAu
#define CH_SYNC1      0x55u
#define CH_CMD_BEGIN  0x10u        /* 载荷 2 B：镜像长度（小端）*/
#define CH_CMD_DATA   0x11u        /* 载荷 65 B：页号 ＋ 64 B 数据 */
#define CH_CMD_END    0x12u        /* 载荷 2 B：整幅 CRC-16（CCITT-FALSE）*/

#define CH_PAGE       64u          /* fast 编程的页大小 = 64 B */
#define CH_MAX_PAYLOAD (1u + CH_PAGE)

/* ── 引脚 ── */
#define PIN_RX        1u           /* PC1（默认 RX）*/
#define PIN_TX        2u           /* PD2 */
#define PIN_LED       6u           /* PC6（ws2812_gpio.c 里写死同一个数）*/
/* ★ 2026-12-17 加：**备用 RX 脚** —— 某块转接板的 PC1 针虚焊/没接上时，程序自己换脚收
 *   （开机 0.4 s 同时盯这三只脚，谁有活动用谁 ✓ 用户只需多并一根跳线，不用动焊点）：
 *     PC2 = pin 9 → 节点 U1 的 `(18,J)`／PC4 = pin 11 → `(17,J)`（与 `DATA_B` 并一起）*/
#define PIN_RX_ALT1   2u           /* PC2 */
#define PIN_RX_ALT2   4u           /* PC4 */

/* ── 应用区 ── */
/* bootloader 占 0x0000..0x0FFF（4 KB；先按 2 KB 划、实测链接溢出 356 B ⇒ 放到 4 KB）
 * ★ APP_BASE 必须 **1 KB 对齐**（`mtvec` 的要求）✓ —— 与 ld/ch32v003_app.ld 的 ORIGIN 一致
 * ★ 最末一页 0x3FC0 留给 bootloader 的元数据页（META_ADDR，见 node_boot.c）*/
#define APP_BASE      0x00001000u

/* ── 时间基准（SYSTICK_CNTL 实测 ≈1 MHz ⇒ 1 tick ≈ 1 µs）── */
void chain_clock_init(void);

/* ── 物理层 ＋ 帧层 ── */
void link_tx_init(void);
void link_rx_init(uint32_t pin);   /* 把 `pin`（0…7 = PC0…PC7）设成 RX 脚 ✓ */
void tx_byte(uint8_t b);
int  rx_byte(uint8_t *out, uint32_t timeout_us);
uint8_t  crc8(uint8_t crc, uint8_t d);
uint16_t crc16(uint16_t crc, uint8_t d);
uint16_t crc16_bytes(uint16_t crc, const uint8_t *p, uint32_t n);
void frame_send(uint8_t cmd, const uint8_t *payload, uint8_t len);
extern uint32_t rx_pulse_count;      /* 量到过的低脉冲个数（诊断用 ✓ 见 node_boot.c）*/
/* 收到一整帧（CRC 过）⇒ 1；超时/帧坏 ⇒ 0 */
int  frame_recv(uint8_t *cmd, uint8_t *payload, uint8_t *len, uint32_t idle_ms);

#endif /* CHAIN_H */
