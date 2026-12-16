/*
 * link.c —— 链上单线物理层 ＋ 帧层（台架第一版：宽度编码，125 kbit/s）
 *
 * ★ 为什么不用 800 kbit/s（WS2812 那种）：
 *   24 MHz 的核，800 kbit/s = 30 周期/位；收端要靠纯轮询分出 0.375 µs / 0.75 µs 的脉冲
 *   ⇒ 只有 9 / 18 个周期，余量太薄（第一条链是先要把「能通」验出来 ✗ 不是先拼速度）。
 *   ⇒ 台架版把位周期放到 **8 µs**，且改用**宽度编码**（低脉冲宽度 = 值）：
 *       '0' = 低 2 µs ｜ '1' = 低 5 µs ｜ 起始位 = 低 12 µs（＋ 位周期 8 µs）
 *     判别门限取宽：< 4 µs = '0'，4…8.5 µs = '1'，≥ 9 µs = 起始位（容差 ±50% 以上 ✓）
 *   ⇒ 跑通之后再往 800 kbit/s 收（协议不变，只换常量；见 ../README.md §6）
 *
 * ★ 时间基准：`SYSTICK_CNTL`（1 tick ≈ 1 µs —— 实测值，见 min-bringup/src/regs.h 的长注释）
 *   收发**同一个**基准 ⇒ 常数误差互相抵消 ✓
 *
 * ★ 收端不靠时钟恢复：**每个字节前面都有一个起始位**（自定界 ✓）
 */
#include "regs.h"
#include "chain.h"

#define TX_MASK       (1u << PIN_TX)       /* PD2 */
#define RX_MASK       (1u << PIN_RX)       /* PC1 */

/* 符号宽度（µs = SYSTICK ticks） */
#define W_START       12u
#define W_ZERO         2u
#define W_ONE          5u
#define W_BIT          8u          /* 位周期（起始位之后留 4 µs 高电平）*/
#define W_START_GAP    4u

/* 判别门限（µs）—— 宽度编码的好处：只看单个脉冲、不用比相邻位
 *
 * ★★ 2026-12-17 实测改了这两个数（逻辑分析仪 `_work/la/iap-1master-1node.sr`，2 MS/s）：
 *    线上**实际**脉宽 = 名义值 + **~2 µs**（`wait_ticks()` 每次的固定开销：函数进出 ＋
 *    读 `SYSTICK_CNTL` ＋ 收尾，24 MHz 下 ~48 个周期）⇒ 实测三簇是
 *      '0'  **3.0…4.0 µs**（名义 2）   '1'  **6.0…8.0 µs**（名义 5）   起始位 **13.5…14.5 µs**（名义 12）
 *    ⇒ 原来 4 / 9 的门限把 **'0' 判成了 '1'**（4.0 ≥ 4）⇒ 一帧都收不下 ⇒ 节点一直停在暗蓝 ✗
 *    ⇒ 门限落在两簇正中间：**5 / 10 µs**（两边各留 ~1 µs / ~2.5 µs 余量 ✓）
 *    ⚠ 名义值那套（2/5/12）只是"设计值"，收端要按**线上量到的**来判 ✓；
 *      哪天把 `wait_ticks` 的开销补掉（让线上真的是 2/5/12），这两个门限要跟着回到 4 / 9 ✗
 */
#define T_ONE_MIN      5u          /* ≥ 5 µs ⇒ '1'（线上 '0' ≤ 4 µs、'1' ≥ 6 µs）*/
#define T_START_MIN    10u         /* ≥ 10 µs ⇒ 起始位（线上 '1' ≤ 8 µs、起始位 ≥ 13.5 µs）*/

/* 字节内两个脉冲之间最长的高电平（8 µs）＋ 余量 ⇒ 收一半超时就放弃这一帧 */
#define RX_INNER_US  200u
/* 低电平超过这么久 ⇒ 认为传输被掐断（防止死等）*/
#define RX_LOW_MAX_US 2000u

#define GPIO_CFG_IN_FLOAT 0x4u     /* MODE=00 CNF=01 ⇒ 浮空输入（外面有 10 kΩ 上拉）*/

void chain_clock_init(void)
{
    SYSTICK_CTLR = 1u;             /* STRE=1、STCLK=0 ⇒ 计数就跑起来（≈1 MHz，实测）*/
}

static inline void wait_ticks(uint32_t t)
{
    uint32_t t0 = SYSTICK_CNTL;
    while ((uint32_t)(SYSTICK_CNTL - t0) < t) {
    }
}

/* ───────────────────────────── TX ───────────────────────────── */
void link_tx_init(void)
{
    RCC_APB2PCENR |= RCC_APB2EN_IOPD;
    (void)RCC_APB2PCENR;

    GPIOD_CFGLR = (GPIOD_CFGLR & ~(0xFu << GPIO_CFG_SHIFT(PIN_TX)))
                | (GPIO_CFG_OUT_PP_50M << GPIO_CFG_SHIFT(PIN_TX));
    GPIOD_BSHR = TX_MASK;          /* 空闲 = 高 */
}

void tx_byte(uint8_t b)
{
    uint32_t i;

    GPIOD_BCR = TX_MASK;           /* 起始位：低 12 µs */
    wait_ticks(W_START);
    GPIOD_BSHR = TX_MASK;
    wait_ticks(W_START_GAP);

    for (i = 0u; i < 8u; i++) {
        uint32_t w = (b & 0x80u) ? W_ONE : W_ZERO;
        GPIOD_BCR = TX_MASK;
        wait_ticks(w);
        GPIOD_BSHR = TX_MASK;
        wait_ticks(W_BIT - w);
        b = (uint8_t)(b << 1);
    }
}

/* ───────────────────────────── RX ───────────────────────────── */
void link_rx_init(void)
{
    RCC_APB2PCENR |= RCC_APB2EN_IOPC;
    (void)RCC_APB2PCENR;

    GPIOC_CFGLR = (GPIOC_CFGLR & ~(0xFu << GPIO_CFG_SHIFT(PIN_RX)))
                | (GPIO_CFG_IN_FLOAT << GPIO_CFG_SHIFT(PIN_RX));
}

/* 等一个低脉冲、量它的宽度（µs）。超时 ⇒ 0 */
static int rx_pulse(uint32_t timeout_us, uint32_t *w)
{
    uint32_t t0 = SYSTICK_CNTL;
    uint32_t t1;

    while ((GPIOC_INDR & RX_MASK) != 0u) {                 /* 等下降沿 */
        if ((uint32_t)(SYSTICK_CNTL - t0) > timeout_us) {
            return 0;
        }
    }
    t1 = SYSTICK_CNTL;
    while ((GPIOC_INDR & RX_MASK) == 0u) {                 /* 等上升沿 */
        if ((uint32_t)(SYSTICK_CNTL - t1) > RX_LOW_MAX_US) {
            return 0;
        }
    }
    *w = (uint32_t)(SYSTICK_CNTL - t1);
    return 1;
}

int rx_byte(uint8_t *out, uint32_t timeout_us)
{
    uint32_t w, w_start, t_one, t_start;

    /* 找起始位（起始位之前若有杂散脉冲，丢掉继续找 ✓）*/
    for (;;) {
        if (!rx_pulse(timeout_us, &w)) {
            return 0;
        }
        if (w >= T_START_MIN) {
            break;
        }
    }

    /* ★★ 2026-12-17：数据位的门限**按这一个字节量到的起始位宽度按比例**算 ✓
     *   线上实测（逻辑分析仪）：起始位 ~14 µs、'0' 4 µs、'1' 7 µs ⇒ 0.29 / 0.5 倍
     *   ⇒ 0.40 倍当 '1' 的门限（13→5、14→5：'0'≤4 < 5 ≤ '1'≥6 ✓）、
     *     0.70 倍当"又见起始位"（13/14→9：'1'≤8 < 9 ✓）
     *   ⇒ tick 快慢、发送端 `wait_ticks()` 的固定开销都不用再去猜（写死的 5 / 10 是经验值 ✗）*/
    w_start = w;
    t_one = (w_start * 2u) / 5u;
    t_start = (w_start * 7u) / 10u;

    uint32_t v = 0u;
    uint32_t n = 8u;
    while (n != 0u) {
        if (!rx_pulse(RX_INNER_US, &w)) {
            return 0;                                       /* 半截帧 ⇒ 丢 */
        }
        if (w >= t_start) {
            n = 8u;                                         /* 又见起始位 ⇒ 从这一位重新收 */
            v = 0u;
            w_start = w;
            t_one = (w_start * 2u) / 5u;
            t_start = (w_start * 7u) / 10u;
            continue;
        }
        v = (v << 1) | ((w >= t_one) ? 1u : 0u);
        n--;
    }
    *out = (uint8_t)v;
    return 1;
}

/* ───────────────────────────── CRC ───────────────────────────── */
uint8_t crc8(uint8_t crc, uint8_t d)
{
    uint32_t i;

    crc = (uint8_t)(crc ^ d);
    for (i = 0u; i < 8u; i++) {
        crc = (crc & 0x80u) ? (uint8_t)((uint8_t)(crc << 1) ^ 0x07u) : (uint8_t)(crc << 1);
    }
    return crc;
}

/* CRC-16/CCITT-FALSE：poly 0x1021、初值 0xFFFF、不反射 */
uint16_t crc16(uint16_t crc, uint8_t d)
{
    uint32_t i;

    crc = (uint16_t)(crc ^ (uint16_t)((uint16_t)d << 8));
    for (i = 0u; i < 8u; i++) {
        crc = (crc & 0x8000u) ? (uint16_t)((uint16_t)(crc << 1) ^ 0x1021u)
                              : (uint16_t)(crc << 1);
    }
    return crc;
}

uint16_t crc16_bytes(uint16_t crc, const uint8_t *p, uint32_t n)
{
    while (n-- != 0u) {
        crc = crc16(crc, *p++);
    }
    return crc;
}

/* ───────────────────────────── 帧 ───────────────────────────── */
void frame_send(uint8_t cmd, const uint8_t *payload, uint8_t len)
{
    uint8_t crc;
    uint32_t i;

    tx_byte(CH_SYNC0);
    tx_byte(CH_SYNC1);
    tx_byte(cmd);
    tx_byte(len);
    crc = crc8(0u, cmd);
    crc = crc8(crc, len);
    for (i = 0u; i < len; i++) {
        tx_byte(payload[i]);
        crc = crc8(crc, payload[i]);
    }
    tx_byte(crc);
}

int frame_recv(uint8_t *cmd, uint8_t *payload, uint8_t *len, uint32_t idle_ms)
{
    uint8_t b, c, l, crc;
    uint32_t i;

    if (!rx_byte(&b, idle_ms * 1000u) || b != CH_SYNC0) {
        return 0;
    }
    if (!rx_byte(&b, RX_INNER_US) || b != CH_SYNC1) {
        return 0;
    }
    if (!rx_byte(&c, RX_INNER_US) || !rx_byte(&l, RX_INNER_US)) {
        return 0;
    }
    if (l > CH_MAX_PAYLOAD) {
        return 0;
    }
    crc = crc8(0u, c);
    crc = crc8(crc, l);
    for (i = 0u; i < (uint32_t)l; i++) {
        if (!rx_byte(&payload[i], RX_INNER_US)) {
            return 0;
        }
        crc = crc8(crc, payload[i]);
    }
    if (!rx_byte(&b, RX_INNER_US) || b != crc) {
        return 0;
    }
    *cmd = c;
    *len = l;
    return 1;
}
