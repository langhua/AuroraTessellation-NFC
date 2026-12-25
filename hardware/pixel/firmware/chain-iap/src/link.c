/*
 * link.c —— 链上单线物理层 ＋ 帧层（宽度编码；2026-12-26 提速一档 ⇒ 载荷 ≈44 kbit/s）
 *
 * ★ 为什么不用 800 kbit/s（WS2812 那种）：
 *   24 MHz 的核，800 kbit/s = 30 周期/位；收端要靠纯轮询分出 0.375 µs / 0.75 µs 的脉冲
 *   ⇒ 只有 9 / 18 个周期，余量太薄（第一条链是先要把「能通」验出来 ✗ 不是先拼速度）。
 *   ⇒ 台架版把位周期放到 **12 µs**（2026-12-26 提速一档；原先 18），且用**宽度编码**（低脉冲宽度 = 值）：
 *       '0' = 低 2 µs ｜ '1' = 低 8 µs ｜ 起始位 = 低 16 µs（＋ 位周期 12 µs）
 *     （三档先拉宽到 24/2/14/18 是 2026-12-17 实测改的：挨近了收端会偶尔判错一位 ⇒ 见下面的长注释 ✓
 *      2026-12-26 两端都换成 006（24 MHz、收端开销从 ~4 µs 降到 ~2 µs）后再压一档 ✓）
 *   ⇒ 跑通之后再往 800 kbit/s 收（协议不变，只换常量；见 ../README.md §6）
 *
 * ★ 时间基准：`SYSTICK_CNTL`（1 tick ≈ 1 µs —— 实测值，见 min-bringup/src/regs.h 的长注释）
 *   收发**同一个**基准 ⇒ 常数误差互相抵消 ✓
 *
 * ★ 收端不靠时钟恢复：**每个字节前面都有一个起始位**（自定界 ✓）
 */
#include "regs.h"
#include "chain.h"

/* ★ 2026-12-17 晚：TX 改成**多只 PD 脚一起驱动**（PD0 / PD2…PD7，PD1 = SWIO 不碰 ✓）
 *   掩码在 chain.h 的 `PIN_TX_MASK`（缘由见那里的长注释）
 * ★★ 2026-12-20：改成**变量** —— 主板（U1）和节点上 PD5/PD6 都另有用途（USART1 / ADC），
 *   要在 `link_tx_init()` 之前调 `link_tx_mask(PIN_TX_SOLO)` 只留 PD2 ✓ */
static uint32_t tx_mask = PIN_TX_MASK;

void link_tx_mask(uint32_t mask)
{
    tx_mask = mask;
}

/* ★ 2026-12-17：RX 脚不再写死 —— `link_rx_init(pin)` 设 `rx_mask`，节点开机时自己挑
 *   （PC1 / PC2 / PC4 三只里谁有信号用谁 ✓ 见 node_boot.c 的 `pick_rx_pin()`）*/
static uint32_t rx_mask = (1u << PIN_RX);

/* 符号宽度（µs = SYSTICK ticks）
 *
 * ★★ 2026-12-17 第二次改：**把三档拉开**（原来是 起始 12 / '0' 2 / '1' 5、位周期 8）
 *    线上实测（`-4.sr`）那套只有 '0' 3.0…4.0 ｜ '1' 6.0…8.0 —— 相邻两簇只差 **2 µs**，
 *    而收端 1 tick = 1 µs ⇒ 判一位的余量只剩"1 个 tick" ⇒ 偶尔判错 ⇒ 短帧（BEGIN 7 字节）
 *    还能侥幸过、长帧（DATA 70 字节 = 630 位）必挂 ⇒ 节点收不下一页（灯卡在蓝 ✗）。
 *    ⇒ 拉宽：'1' 5→**14**、起始位 12→**24**、位周期 8→**18** ⇒ 线上 ≈ **4 / 16 / 26 µs**
 *      （相邻相隔 12 / 10 µs ⇒ 就算每档各自抖 ±1 µs 也错不了 ✓）。
 *   代价：位周期 18 µs ⇒ ≈ **45 kbit/s**（台架够用；一帧 ~15 ms，主控那 100 ms 间隔照样够 ✓）
 *
 * ★★ 2026-12-26 **提速一档**（抓包 `iap-master3node006-9.sr` 实测旧档：线上 4.5 / 16.5 / 26.5 µs、
 *    位周期 25.5 µs ⇒ 载荷 **33 kbit/s**）：两端现在都是 006（24 MHz），`wait_ticks()` 的固定开销
 *    从 003 的 ~4 µs 降到 ~2.5 µs（低脉冲）／每符号 +7.5 µs ⇒ 三档可以整体压一档：
 *      `W_START 24→16`、`W_ONE 14→8`、`W_BIT 18→12`、`W_START_GAP 4→3`（`W_ZERO` 不动）
 *    ⇒ 线上预期 **4.5 / 10.5 / 18.5 µs**、位周期 ≈19.5 µs ⇒ 载荷 ≈ **44 kbit/s**（+33%）
 *   ⚠ 余量从 ±5 降到 ±3 µs ⇒ 收端三个门限（`T_START_MIN` / `RX_T_*_FLOOR` / `rx_byte` 的 `-11`、`-4`）
 *     **必须一起改**（见下面那两处注释的推导 ✓）
 *   ⚠ 新旧不兼容 ⇒ 主控和 3 颗节点要**一起重烧** ✓
 */
#define W_START       16u
#define W_ZERO         2u
#define W_ONE          8u
#define W_BIT         12u         /* 位周期 */
#define W_START_GAP    3u

/* 判别门限（µs）—— 宽度编码的好处：只看单个脉冲、不用比相邻位
 *
 * ★★ 2026-12-17 实测（逻辑分析仪 `_work/la/iap-1master-1node.sr`）：
 *    线上**实际**脉宽 = 名义值 + **~2 µs**（`wait_ticks()` 每次的固定开销：函数进出 ＋
 *    读 `SYSTICK_CNTL` ＋ 收尾，24 MHz 下 ~48 个周期）⇒ 当时（2 / 5 / 12、位周期 8）实测
 *      '0'  **3.0…4.0 µs**   '1'  **6.0…8.0 µs**   起始位 **13.5…14.5 µs**
 *    ⇒ 三档只差 2 µs ⇒ 收端 ±1 tick（1 µs）就能判错 ⇒ 现在已把三档拉宽（见上面 24/2/14/18）：
 *      线上 ≈ **4 / 16 / 26 µs** ⇒ 余量 5 µs 以上 ✓
 *    ⚠ 收端的数据位门限**不写死**：由**这一个字节量到的起始位宽度**反推（见 `rx_byte` ✓）
 *      ⇒ 线上是几 µs、tick 快慢、`wait_ticks` 的开销多少，都不用再去猜 ✓
 */
#define T_START_MIN    15u         /* 找起始位（绝对门限）：收端量到 '1' ≤ 13.5 µs、起始位 ≥ 19 µs ✓
                                    * （2026-12-26 提速一档：原来是 20，对应旧档 '1' ≤ 18 / 起始位 ≥ 24）*/

/* ★★ 2026-12-21（抓包 16 抓到）：`t_one` / `t_start` 的**下限**
 *   链上模式下节点在帧间隙里跑 `bg_sample()`，一看到 RX 变低就撒手去 `frame_recv()` —— 但
 *   「看到低 → 走到 `rx_pulse()`」要在 8 MHz 下花 **几 µs** ⇒ 起始位被**截短**（28 → 24 上下）
 *   ⇒ `t_one = w_start − 16` 跟着掉到 8 以下 ⇒ '0'（收端 ≈6 µs）被判成 1 ⇒ 第一个字节 ≠ 0xAA
 *   ⇒ **整帧丢** ✗
 *   后果（`iap-master1node-16.sr` 实测）：节点 275 帧里只「听到」22 帧（8%），而且只在
 *   `READV(0)` / `READV(3)` 两个位置轮流 ⇒ 回答率卡在 ~1/3，提速白做 ✗
 *   ⇒ 给两个门限加**地板**（= 正常起始位 28 µs 时算出来的那两个值，见 `rx_byte`）：
 *     收端量到的 '0' ≈ 6 ／ '1' ≈ 18 ／ 起始位 ≈ 28 µs（线上 4 / 16 / 26 ＋ 收端开销 ~2）
 *     ⇒ `t_one` 地板 **12**（(6+18)/2）、`t_start` 地板 **23**（(18+28)/2）✓
 *   ⚠⚠ 2026-12-21 23:48 踩过：地板一开始写成 **20 / 30**（错把收端宽度当成 16/28/38）⇒ '1'（≈18）
 *     `< 20` ⇒ 每个字节都解成 0x00 ⇒ 节点**一帧都不认**（抓包 17：240 个 READV 里 0 次应答）✗
 *     ⇒ 地板一定要用**收端实际量到的**那三档来定 ✓*/
#define RX_T_ONE_FLOOR   8u
#define RX_T_START_FLOOR 14u

/* ★★ 2026-12-26 提速一档后地板跟着降（上面那两段推导用的是旧档的 6 / 18 / 28 µs）：
 *   新档收端量到 '0' ≈ 6.5 ／ '1' ≈ 12.5 ／ 起始位 ≈ 20.5 µs
 *     ⇒ `t_one` 地板 **8**（(6.5+12.5)/2 = 9.5 往下留一点）、`t_start` 地板 **14**（16.5 往下留）
 *     ⚠ 旧地板 12 / 23 用在新档上：12 > '1'(12.5) 勉强、但 23 > 起始位(20.5) ⇒ `t_start` 永远
 *       到不了 ⇒ 每个字节都解成 0x00 ⇒ **一帧都不会被认**（正是 2026-12-21 那个坑）✗ */

/* 字节内两个脉冲之间最长的高电平（≤20 µs）＋ 大量余量 ⇒ 收一半超时就放弃这一帧 */
#define RX_INNER_US  200u
/* 低电平超过这么久 ⇒ 认为传输被掐断（防止死等）*/
#define RX_LOW_MAX_US 2000u

#define GPIO_CFG_IN_FLOAT 0x4u     /* MODE=00 CNF=01 ⇒ 浮空输入（外面有 10 kΩ 上拉）*/

/* 量到过的低脉冲个数（收到一帧 = 上百个）—— 只在"诊断 LED"里读 ✓ */
uint32_t rx_pulse_count = 0u;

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
    uint32_t i;

    RCC_APB2PCENR |= RCC_APB2EN_IOPD;
    (void)RCC_APB2PCENR;

    for (i = 0u; i < 8u; i++) {                 /* 掩码里每只脚都设成推挽输出 50 MHz */
        if ((tx_mask & (1u << i)) != 0u) {
            GPIOD_CFGLR = (GPIOD_CFGLR & ~(0xFu << GPIO_CFG_SHIFT(i)))
                        | (GPIO_CFG_OUT_PP_50M << GPIO_CFG_SHIFT(i));
        }
    }
    GPIOD_BSHR = tx_mask;          /* 空闲 = 高 */
}

void tx_byte(uint8_t b)
{
    uint32_t i;

    GPIOD_BCR = tx_mask;           /* 起始位：低 W_START */
    wait_ticks(W_START);
    GPIOD_BSHR = tx_mask;
    wait_ticks(W_START_GAP);

    for (i = 0u; i < 8u; i++) {
        uint32_t w = (b & 0x80u) ? W_ONE : W_ZERO;
        GPIOD_BCR = tx_mask;
        wait_ticks(w);
        GPIOD_BSHR = tx_mask;
        wait_ticks(W_BIT - w);
        b = (uint8_t)(b << 1);
    }
}

/* ───────────────────────────── RX ───────────────────────────── */
static uint32_t rx_pin_sel = PIN_RX;   /* 现在 RX 是哪只脚（反向时隙拉低要用 ✓）*/

void link_rx_init(uint32_t pin)
{
    RCC_APB2PCENR |= RCC_APB2EN_IOPC;
    (void)RCC_APB2PCENR;

    GPIOC_CFGLR = (GPIOC_CFGLR & ~(0xFu << GPIO_CFG_SHIFT(pin)))
                | (GPIO_CFG_IN_FLOAT << GPIO_CFG_SHIFT(pin));
    rx_mask = 1u << pin;
    rx_pin_sel = pin;
}

/* ───────── 反向时隙（§4.4 的台架简化版，2026-12-17 晚 加 ✓）─────────
 * 平时：TX（PD 脚）推挽驱动下游线、RX（PC 脚）浮空输入听上游线。
 * 回读窗口里**所有人都松手**：TX 脚 → **输入上拉**（把线拉到高，也是唯一的上拉 ——
 * 4 块那版图没装 10 kΩ），谁要「说话」就**开漏拉低**自己那条上游线（RX 脚）。
 * ⇒ 大家轮流/逐级把「低」往上游传（低脉冲接力），主控在自己那条线上读得到 ✓ */
void link_tx_release(void)
{
    uint32_t i;

    GPIOD_BSHR = tx_mask;          /* ★ 先把 ODR 置 1 —— `IN_PU` 要靠它才是**上拉**（见 `link_rx_low` 的注释）*/
    for (i = 0u; i < 8u; i++) {
        if ((tx_mask & (1u << i)) != 0u) {
            GPIOD_CFGLR = (GPIOD_CFGLR & ~(0xFu << GPIO_CFG_SHIFT(i)))
                        | (GPIO_CFG_IN_PU << GPIO_CFG_SHIFT(i));
        }
    }
}

void link_rx_low(int on)
{
    uint32_t sh = GPIO_CFG_SHIFT(rx_pin_sel);

    if (on != 0) {
        GPIOC_BCR = rx_mask;                    /* 先写 0 ⇒ 一开开漏就是低 */
        GPIOC_CFGLR = (GPIOC_CFGLR & ~(0xFu << sh)) | (GPIO_CFG_OUT_OD_2M << sh);
    } else {
        /* ★★ 2026-12-21 凌晨（抓包抓到的真凶）：**`IN_PU` 要 ODR=1 才是上拉**
         *   F1 那套 GPIO 里「输入上拉／下拉」是**同一个** `CNF=10`，靠 **ODR** 选：
         *     ODR=1 ⇒ 上拉 ｜ ODR=0 ⇒ **下拉**
         *   这里原来只改 `CFGLR`、不写 `BSHR` ⇒ ODR 还是 0（复位值／上次拉低留下的 0）
         *   ⇒ 所谓「放开总线」其实把**总线拉死成低** ✗
         *   后果（`_work/la/iap-master1node.sr` 实测）：主控 `get_pulse()` 看到「一直低」⇒
         *     量到的宽度全是上限 8 ms ⇒ 起始标记照样过（8000 > 2200）、8 位全判 1
         *     ⇒ `readings[0..7]` 全是 **0xFF**（帧里 `AA 55 40 40` 后头 8 个 FF ＋ 其余 00，CRC 还是对的 ✓）
         *   ⇒ 必须先把 ODR 置 1 再切到 `IN_PU` ✓ */
        GPIOC_BSHR = rx_mask;
        GPIOC_CFGLR = (GPIOC_CFGLR & ~(0xFu << sh)) | (GPIO_CFG_IN_PU << sh);
    }
}

/* ★ 2026-12-21：RX 线上现在是不是低 —— 「后台量线圈」（`rc_sample_bg()`）拿它当打断信号：
 *   一看到低就撒手去收帧，所以采样不会把帧吃掉 ✓ */
int link_rx_is_low(void)
{
    return ((GPIOC_INDR & rx_mask) == 0u) ? 1 : 0;
}

/* 等一个低脉冲、量它的宽度（µs）。超时 ⇒ 0 */
static int rx_pulse(uint32_t timeout_us, uint32_t *w)
{
    uint32_t t0 = SYSTICK_CNTL;
    uint32_t t1;

    while ((GPIOC_INDR & rx_mask) != 0u) {                 /* 等下降沿 */
        if ((uint32_t)(SYSTICK_CNTL - t0) > timeout_us) {
            return 0;
        }
    }
    t1 = SYSTICK_CNTL;
    while ((GPIOC_INDR & rx_mask) == 0u) {                 /* 等上升沿 */
        if ((uint32_t)(SYSTICK_CNTL - t1) > RX_LOW_MAX_US) {
            return 0;
        }
    }
    *w = (uint32_t)(SYSTICK_CNTL - t1);
    rx_pulse_count++;        /* ★ 2026-12-17：量到过多少个低脉冲（给 LED 的"看见信号了吗"用 ✓）*/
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

    /* ★★ 2026-12-17：数据位的门限**由这一个字节量到的起始位反推**（不用写死的 µs ✓）
     *
     *   线上的宽度 = 名义 + **固定开销 k**（`wait_ticks()` 进出）
     *     ⇒ '0' ≈ k+2 ｜ '1' ≈ k+8 ｜ 起始位 ≈ k+16，而 k = w_start - 16
     *   两个门限取**相邻两档的中点**（余量 ±3 µs，收端 ±1 tick 吃得下 ✓）：
     *     t_one   = ('0' + '1') / 2      = k + 5  = **w_start - 11**
     *     t_start = ('1' + 起始位) / 2    = k + 12 = **w_start - 4**
     *     （一般式：`w_start − W_START + (W_ZERO+W_ONE)/2` 与 `w_start − (W_START−W_ONE)/2`）
     *   ⚠ 别再写成"起始位的百分比"（0.40 / 0.70 ✗）—— 开销是**加**上去的，不是乘出来的
     *   ⚠ 2026-12-26 提速一档：这里从 `-16 / -5` 改成 `-11 / -4`（跟着 `W_START/W_ONE` 一起改）*/
    w_start = w;
    t_one = w_start - 11u;
    t_start = w_start - 4u;
    if (t_one < RX_T_ONE_FLOOR) {                        /* ★ 起始位被截短（bg_sample 打断）⇒ */
        t_one = RX_T_ONE_FLOOR;                          /*   门限别跟着掉下去（见上面的注释）*/
    }
    if (t_start < RX_T_START_FLOOR) {
        t_start = RX_T_START_FLOOR;
    }

    uint32_t v = 0u;
    uint32_t n = 8u;
    while (n != 0u) {
        if (!rx_pulse(RX_INNER_US, &w)) {
            return 0;                                       /* 半截帧 ⇒ 丢 */
        }
        if (w >= t_start && w >= T_START_MIN) {
            n = 8u;                                         /* 又见起始位 ⇒ 从这一位重新收 */
            v = 0u;
            w_start = w;
            t_one = (w_start > 11u) ? (w_start - 11u) : 0u;
            t_start = (w_start > 4u) ? (w_start - 4u) : 0u;
            if (t_one < RX_T_ONE_FLOOR) {
                t_one = RX_T_ONE_FLOOR;
            }
            if (t_start < RX_T_START_FLOOR) {
                t_start = RX_T_START_FLOOR;
            }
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
