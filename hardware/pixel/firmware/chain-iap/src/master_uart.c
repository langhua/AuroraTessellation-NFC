/*
 * master_uart.c —— U1（CH32V003，主板上的链主控）**读数版**：`build/u1-master.hex`
 *
 * 和 `master.c`（IAP 刷机版，`chain-master.hex`）的区别：
 *   ① **不刷机了** —— 节点早就烧好了；这一版只做「位置枚举 ＋ 问读数」
 *   ② 多了 **USART1**（`PD5`=TX → U2.PA10、`PD6`=RX ← U2.PA9，115200 8N1）
 *      ⇒ 每扫完一轮就把 64 字节读数用 `AA 55 40 40 … CRC8` 帧推给 U2 ✓
 *   ③ **链 TX 只驱动 PD2**（`link_tx_mask(PIN_TX_SOLO)`）—— PD5/PD6 现在是 USART1 ✗ 不能再当链脚
 *
 * 每轮（≈0.8 s —— ★ 2026-12-25：每个格子之间要等过节点的 60 ms 反向窗口，见 `quiet_short`）：
 *   ① 对上电位置没定的情况：`ENUM(0)`（每 `ENUM_EVERY` 轮重来一次，节点跑飞了能自己回来）
 *   ② 对 `index = 0…SCAN_N-1` 各发一次 `READV(index)`，采样 8 个脉宽 ⇒ 一个字节
 *   ③ 拼 `0x40` 帧（64 B 读数）从 USART1 推给 U2
 *
 * ★ 采样口径（见 chain.h 的 RV_*）：脉冲**宽度**编码 —— 起始标记 3 ms ＞ 数据位（0.5 ms = 0、
 *   1.5 ms = 1）⇒ 只看单个脉冲多宽，不靠两块芯片的时钟对齐 ✓
 */
#include "regs.h"
#include "chain.h"

#define SCAN_N       8u          /* 问 0…7 这 8 个位置（台架 4 块；没人的位置超时拿 0 ✓）*/
#define SCAN_GAP_MS  100u        /* 一轮扫完再等这么久，凑 ≈0.5 s 一轮 */
#define ENUM_EVERY    4u         /* ★ 2026-12-25：20 → 4（≈3 s）—— 节点开机晚一点、或者轮到它时
                                  *   正好在自己的 60 ms 反向窗口里 ⇒ 那一次 ENUM 它就漏了
                                  *   ⇒ 原来要等 ~10 s 才再来一次（用户看到的就是「节点2 一直暗蓝、
                                  *   不答」）⇒ 现在 ~3 s 重来一次 ✓ */
#define ENUM_GAP_MS  600u        /* ★ ENUM 之后要等够：节点的 `blink_index()` 最坏 8 闪 × 50 ms = 400 ms
                                  *   （闪的期间它收不了后面的 READV 帧 ⇒ 等不够会白丢一轮）*/
#define FRAME_GAP_MS  20u
#define MISS_HOLD     8u         /* ★ 没等到应答时「保持上一次读数」最多几轮（× ~0.5 s ≈ 4 s），超过就清 0
                                  *   —— 节点每收一帧要占 60 ms 反向窗口，而 READV 间隔只有 ~42 ms
                                  *   ⇒ 它最多隔一帧收一帧，还会连着丢好几帧
                                  *   （抓包 11/12 实测：一次应答间隔能到 3 s 以上）*/

/* ── USART1（CH32V003：PD5 = TX、PD6 = RX，默认引脚不用重映射）──────────────── */
#define USART1_STATR    REG16(0x40013800u + 0x00)
#define USART1_DATAR    REG16(0x40013800u + 0x04)
#define USART1_BRR      REG16(0x40013800u + 0x08)
#define USART1_CTLR1    REG16(0x40013800u + 0x0C)
#define USART_STATR_TXE 0x0080u
#define USART_STATR_TC  0x0040u
#define USART_CTLR1_UE  0x2000u
#define USART_CTLR1_TE  0x0008u

static void uart_init(void)
{
    RCC_APB2PCENR |= RCC_APB2EN_IOPD | 0x00004000u;   /* 0x4000 = RCC_APB2Periph_USART1 */
    (void)RCC_APB2PCENR;

    GPIOD_CFGLR = (GPIOD_CFGLR & ~(0xFu << GPIO_CFG_SHIFT(5)))
                | ((uint32_t)GPIO_CFG_AF_PP_50M << GPIO_CFG_SHIFT(5));   /* PD5 = TX */
    GPIOD_CFGLR = (GPIOD_CFGLR & ~(0xFu << GPIO_CFG_SHIFT(6)))
                | ((uint32_t)GPIO_CFG_IN_PU << GPIO_CFG_SHIFT(6));       /* PD6 = RX（上拉）*/
    GPIOD_BSHR = (1u << 6);

    /* ★★ 2026-12-21 凌晨（抓包实测）：**CH32V003 复位后 HCLK = 8 MHz，不是 24 MHz** ——
     *   原来写 `24000000/115200 = 208` ⇒ 实际波特率 38 461（`_work/la/iap-master1node.sr` 量出来
     *   的位宽 = 25.96 µs ✓）⇒ U2 按 115200 收 = 全是垃圾 ✗
     *   旁证：SYSTICK ≈ 1 MHz（= HCLK/8）、`ws2812_gpio.c` 实测 1 nop ≈ 0.125 µs（= 8 MHz）✓
     *   8e6/115200 = 69.44 ⇒ **69** ⇒ 实际 115 942（+0.64%，UART 容差 ±3.5% ⇒ 够用 ✓）*/
    USART1_BRR   = 8000000u / 115200u;
    USART1_CTLR1 = USART_CTLR1_UE | USART_CTLR1_TE;
}

static void uart_tx(uint8_t b)
{
    while ((USART1_STATR & USART_STATR_TXE) == 0u) {
    }
    USART1_DATAR = b;
}

/* 和 U2 那边 `pixlink.c` 同一套帧：`AA 55 CMD LEN payload CRC8`（CRC8 poly 0x07、初值 0）*/
static void uart_frame(uint8_t cmd, const uint8_t *p, uint8_t n)
{
    uint8_t crc;
    uint32_t i;

    uart_tx(0xAAu);
    uart_tx(0x55u);
    uart_tx(cmd);
    uart_tx(n);
    crc = crc8(0u, cmd);
    crc = crc8(crc, n);
    for (i = 0u; i < n; i++) {
        uart_tx(p[i]);
        crc = crc8(crc, p[i]);
    }
    uart_tx(crc);
}

/* ── 反向时隙：量一个脉冲的宽度（TX 脚已经松手成输入上拉）──────────────────── */
static int get_pulse(uint32_t timeout_us, uint32_t *w)
{
    uint32_t t0 = SYSTICK_CNTL;
    uint32_t t1;

    while ((GPIOD_INDR & (1u << PIN_TX)) != 0u) {          /* 等低电平 */
        if ((uint32_t)(SYSTICK_CNTL - t0) > timeout_us) {
            return 0;
        }
    }
    t1 = SYSTICK_CNTL;
    while ((GPIOD_INDR & (1u << PIN_TX)) == 0u) {          /* 量这一段的宽度 */
        if ((uint32_t)(SYSTICK_CNTL - t1) > 8000u) {       /* 异常长（>8 ms）就当结束 */
            break;
        }
    }
    *w = (uint32_t)(SYSTICK_CNTL - t1);
    return 1;
}

/* 问第 `idx` 块要一个字节：`READV(idx)` → 起始标记 → 8 个脉宽（高位先出）
 * `*ok` = 1 表示真等到起始标记了（= 这块在线且在回答）✓
 * ★ 2026-12-20 晚：原来「没有回」和「读数是 0」分不开 ⇒ 主控没法知道节点在不在
 *   （节点上电晚一点就错过那次 ENUM，要等 20 轮 ≈15 s 才再枚举）⇒ 现在分开 ✓ */
static uint8_t read_value(uint8_t idx, int *ok)
{
    uint8_t payload[1];
    uint8_t v = 0u;
    uint32_t w, t_start;
    int i;

    *ok = 0;
    payload[0] = idx;
    frame_send(CH_CMD_READV, payload, 1u);
    link_tx_release();                                    /* 让出总线（TX 脚 → 输入上拉）*/
    t_start = SYSTICK_CNTL;
    delay_us(200u);                                       /* 换配置那一下的毛刺别当脉冲 ✓ */

    if (!get_pulse(35000u, &w) || w < RV_T_MARK_MIN) {    /* 没等到起始标记 ⇒ 这个位置没节点 */
        /* ★ 2026-12-21（提速）：等标记 50 → **35 ms**。实测标记在 READV 之后 ~12.4 ms 就到
         *   （抓包 15），8 节点链最坏 ~12.4 ＋ 1.7×(k−1) ≈ 24 ms ⇒ 35 ms 还留 ~11 ms ✓ */
        goto quiet_short;
    }
    *ok = 1;
    for (i = 7; i >= 0; i--) {                            /* 高位先出 */
        if (!get_pulse(8000u, &w)) {
            break;                                        /* 超时 ⇒ 剩下的位算 0 */
        }
        if (w > RV_T_ONE_MIN) {
            v |= (uint8_t)(1u << i);
        }
    }

    /* 有节点在答 ⇒ 必须等它把窗口走完（不然下一个 READV 落在它的反向窗口里，它听不见 ✗）*/
    while ((uint32_t)(SYSTICK_CNTL - t_start) < RV_QUIET_US) {
    }
    link_tx_init();                                       /* 收回总线（推挽、空闲高）*/
    return v;

quiet_short:
    /* ★★ 2026-12-25（3 节点实测 `_work/la/iap-master3node006.sr`）：**没人答也得等过节点的反向窗口**
     *   —— 节点每收到一帧就开 `RV_TOTAL_US`(60 ms) 的窗口（中继），原来这里只 `delay_ms(5)` ⇒
     *   READV 间隔 41.6 ms < 60 ms ⇒ 下一帧正好落进窗口被漏掉（实测节点1 只转发 0/1/3/5/7，
     *   2/4/6 全丢）⇒ 下游节点收不到自己的格子（节点3 = idx 2 永远读不到）、ENUM 也常被漏
     *   （节点2 一直 `my_index = 0xFF` = 暗蓝、不答）✗
     *   ⇒ 等到 `t_start + 70 ms`（窗口 60 ms ＋ 中继 1.5 ms ＋ 余量）✓ */
    while ((uint32_t)(SYSTICK_CNTL - t_start) < 70000u) {
    }
    link_tx_init();
    return v;
}

#define EMPTY_ENUM_AFTER 2u      /* ★ 连着这么多轮**一个节点都没回** ⇒ 立刻重发 ENUM（不等那 20 轮）✓ */

void main(void)
{
    uint8_t readings[64];
    uint8_t miss[64];
    uint8_t ever[64];                   /* ★ 2026-12-22：这块「开机以来答过没有」—— 给年龄帧用 */
    uint8_t ageb[32];                   /* 64 格 × 4 bit 的年龄（压进 32 B）*/
    uint8_t payload[1];
    uint32_t i, round = 0u, empty = 0u;

    chain_clock_init();
    link_tx_mask(PIN_TX_SOLO);          /* ★ 只驱动 PD2 —— PD5/PD6 是 USART1 ✓ */
    link_tx_init();
    uart_init();

    for (i = 0u; i < 64u; i++) {
        readings[i] = 0u;
        miss[i] = MISS_HOLD;
        ever[i] = 0u;
    }

    for (;;) {
        if ((round % ENUM_EVERY) == 0u || empty >= EMPTY_ENUM_AFTER) {
            payload[0] = 0u;
            frame_send(CH_CMD_ENUM, payload, 1u);
            delay_ms(ENUM_GAP_MS);
            empty = 0u;
        }
        round++;

        uint32_t got = 0u;
        for (i = 0u; i < SCAN_N; i++) {
            int ok;
            uint8_t v = read_value((uint8_t)i, &ok);

            if (ok != 0) {
                readings[i] = v;
                miss[i] = 0u;
                ever[i] = 1u;
            } else if (miss[i] < MISS_HOLD) {
                miss[i]++;                  /* ★ 没答 ≠ 读数 0：节点忙不过来会漏答 ⇒ 先保持上一次 ✓ */
            } else {
                readings[i] = 0u;           /* 连着 MISS_HOLD 轮没人答 ⇒ 这块不在了，清 0 */
                ever[i] = 0u;               /* ★ 2026-12-25 晚：**「曾经答过」也跟着清** ——
                                             *   否则「某次瞬态误判成有答」的格子会永远算一颗节点
                                             *   （8 小时那次：idx 3…6 被误判一次 ⇒ 屏上 3 格变 7 格）✗
                                             *   清掉 ⇒ age 回 15 ⇒ 屏/年龄帧都当它「不在了」✓ */
            }
            got += (uint32_t)(ok != 0);
        }
        if (got == 0u) {
            empty++;
        } else {
            empty = 0u;                 /* ★ 2026-12-21：原来**从不**清零（只算累计）⇒ 只要有 2 次
                                         *   落空的轮次（不连着）就发 ENUM ⇒ 抓包 15 里 10 s 发了
                                         *   4 次 ENUM（每次白等 600 ms ＋ 节点闪 50 ms）✗
                                         *   注释写的是「**连着**这么多轮」⇒ 成功就该清零 ✓ */
        }

        uart_frame(0x40u, readings, 64u);                /* 给 U2：CMD 0x40 = 64 字节读数 */

        /* ★ 2026-12-22：**读数年龄帧**（`0x41`，32 B = 64 格 × 4 bit，低 4 位 = 偶数格、高 4 位 = 奇数格）：
         *     0 = 本轮刚答 ｜ 1…8 = 没答、还在保持上一次（`miss[i]`）｜ 15 = 开机到现在一次都没答过
         *   U2 那边只拿它画屏（旧的画暗一半、没答过的画深灰）；**CDC 的 64 B 一个字都没动** ✓ */
        for (i = 0u; i < 32u; i++) {
            uint32_t a = 2u * i;
            uint8_t lo = (ever[a] != 0u) ? ((miss[a] > 9u) ? 9u : miss[a]) : 15u;
            uint8_t hi = (ever[a + 1u] != 0u) ? ((miss[a + 1u] > 9u) ? 9u : miss[a + 1u]) : 15u;
            /* ⚠ 2026-12-22 00:4x 踩过：原来把 15 也 clamp 成 9 了（`if (lo > 9) lo = 9`）
             *   ⇒ U2 永远看不到 15 ⇒ 该画灰的格子走成「压暗一半」⇒ 档位 0（黑）压暗还是黑
             *   ⇒ **屏上看不出任何变化** ✗  15 是「从来没答过」的专用值，别动它 ✓ */
            ageb[i] = (uint8_t)(lo | (uint8_t)(hi << 4));
        }
        uart_frame(0x41u, ageb, 32u);
        delay_ms(SCAN_GAP_MS);
    }
}
