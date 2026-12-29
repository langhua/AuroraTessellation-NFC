/*
 * node_boot.c —— 节点 bootloader（台架 2 颗里的「被烧的那块」）
 *
 * 链接在 0x0000，占 **8 KB**（`ld/ch32v003_node.ld`）；应用区从 `APP_BASE` = 0x2000 起（`chain.h`）。
 *
 * 上电行为：
 *   ① 先听 2 s —— 期间收到**任何合法帧** ⇒ 留在 bootloader（= 「重烧」时刻 ✓）
 *   ② 2 s 没帧、且 `META`（0x3FC0 那一页）里的 magic/长度/CRC-16 与 app 区实际内容对得上
 *      ⇒ 跳 `APP_BASE` ✓（= 平时上电直接跑新固件）
 *   ③ 否则等帧（`IAP_BEGIN` → `IAP_DATA` × N → `IAP_END`）
 *
 * 每一帧都**原样转发**给下游（`PD2`）—— 接力链 ✓（下游那块收的是同一份镜像）
 *
 * LED（WS2812，PC6）：
 *   暗蓝 = 等帧 ｜ 蓝 = BEGIN 收到 ｜ 每写完一页闪一下绿 ｜ 橙 = IAP 成了、正要跳
 *   红 = 校验/写失败 ｜ 亮绿 = **app 自己在跑**（那一帧在 app.c 里）
 */
#include "regs.h"
#include "chain.h"
#include "ws2812.h"
#include "rc.h"                        /* ★ 2026-12-20：读数回传要量线圈（PD6=ADC_IN6、PD5 放电）*/

void flash_unlock(void);
void flash_lock(void);
void flash_page_erase_program(uint32_t addr, const uint32_t *words);

/* 元数据页（app 区最后那一页，避开 bootloader 与 app 本体）—— 地址按芯片分档，见 chain.h */
#define META_MAGIC  0x49415031u        /* "IAP1" */

static uint8_t pagebuf[CH_PAGE] __attribute__((aligned(4)));

static void led(uint8_t r, uint8_t g, uint8_t b)
{
    ws_rgb(r, g, b);
}

static int flash_equals(uint32_t addr, const uint8_t *want)
{
    /* 读回也走 0x0800_0000 基址（和 Flash 控制器同一个口径 ✓ 见 flashw.c 的 F_ADDR_OFF）*/
    const volatile uint8_t *p = (const volatile uint8_t *)(addr + 0x08000000u);
    uint32_t i;

    for (i = 0u; i < CH_PAGE; i++) {
        if (p[i] != want[i]) {
            return 0;
        }
    }
    return 1;
}

/* 把 `pagebuf`（已经攒满一页 = CH_PAGE 字节）写进 `addr` 并读回核对 */
static int flash_write_page(uint32_t addr)
{
    flash_unlock();
    flash_page_erase_program(addr, (const uint32_t *)pagebuf);
    flash_lock();
    return flash_equals(addr, pagebuf);
}

/* 元数据页：magic(4) ＋ len(2, 低 16 位) ＋ crc16(2, 高 16 位) ＋ 其余 0xFF */
static int write_meta(uint16_t len, uint16_t crc)
{
    uint32_t i;
    uint32_t w1 = (uint32_t)len | ((uint32_t)crc << 16);

    for (i = 0u; i < CH_PAGE; i++) {
        pagebuf[i] = 0xFFu;
    }
    pagebuf[0] = (uint8_t)(META_MAGIC & 0xFFu);
    pagebuf[1] = (uint8_t)((META_MAGIC >> 8) & 0xFFu);
    pagebuf[2] = (uint8_t)((META_MAGIC >> 16) & 0xFFu);
    pagebuf[3] = (uint8_t)((META_MAGIC >> 24) & 0xFFu);
    pagebuf[4] = (uint8_t)(w1 & 0xFFu);
    pagebuf[5] = (uint8_t)((w1 >> 8) & 0xFFu);
    pagebuf[6] = (uint8_t)((w1 >> 16) & 0xFFu);
    pagebuf[7] = (uint8_t)((w1 >> 24) & 0xFFu);

    flash_unlock();
    flash_page_erase_program(META_ADDR, (const uint32_t *)pagebuf);
    flash_lock();
    return flash_equals(META_ADDR, pagebuf);
}

static int app_valid(uint16_t *plen)
{
    const volatile uint8_t *m = (const volatile uint8_t *)META_ADDR;
    uint32_t magic, w1, i;
    uint16_t len, want, crc = 0xFFFFu;

    magic = (uint32_t)m[0] | ((uint32_t)m[1] << 8) | ((uint32_t)m[2] << 16)
          | ((uint32_t)m[3] << 24);
    if (magic != META_MAGIC) {
        return 0;
    }
    w1 = (uint32_t)m[4] | ((uint32_t)m[5] << 8) | ((uint32_t)m[6] << 16)
       | ((uint32_t)m[7] << 24);
    len = (uint16_t)(w1 & 0xFFFFu);
    want = (uint16_t)((w1 >> 16) & 0xFFFFu);

    if (len < CH_PAGE || (len % CH_PAGE) != 0u || len > (uint16_t)(META_ADDR - APP_BASE)) {
        return 0;
    }
    for (i = 0u; i < (uint32_t)len; i++) {
        crc = crc16(crc, *(const volatile uint8_t *)(APP_BASE + i));
    }
    if (crc != want) {
        return 0;
    }
    *plen = len;
    return 1;
}

static int systick_runs(void)
{
    uint32_t a, b, i;

    chain_clock_init();
    a = SYSTICK_CNTL;
    for (i = 0u; i < 400u; i++) {
        __asm__ volatile("nop");
    }
    b = SYSTICK_CNTL;
    return (a != b) ? 1 : 0;
}

/* ★★ 2026-12-17：**RX 引脚自动选**（用户：「虚焊我解决不了，从软件想办法」✓ 11:10 又赞成扩到 6 只脚）
 *   同时盯着 **PC0…PC5 六只候选脚**，**谁的下降沿多就用谁**当 RX。
 *   用途：某块转接板的 `PC1`（pin 8）针接触不上时，用户只要把 `DATA_B` 那根跳线**多并几根**
 *   到别的 PC 脚即可（孔位见 `chain.h` / README §2.2）—— ⚠ 不用动焊点 ✓
 *   报告：选中的脚不是 PC1 ⇒ 白闪后再闪黄，**闪黄次数 = 脚号 + 1**（PC0→1、PC2→3、PC3→4、PC4→5、PC5→6）*/
/*  PC1 排最前：并了线（几只脚读到一样的边沿数）时取前者 ⇒ 默认还是 PC1 ✓ */
static const uint8_t RX_CAND[PIN_RX_CANDS] = { PIN_RX, 0u, 2u, 3u, 4u, 5u };

/* ★★ 2026-12-17 20:2x（`-10.sr` 抓到的）：接力链上**上游转发开始得晚** —— 节点3 开机那 0.6 s
 *   扫描时段（3.755…4.355 s）总线上**一条边沿都没有**（节点1 还没开始转发；第一帧 4.468 s 才出现）
 *   ⇒ 那次扫描只能按默认选 PC1；等真信号来了，2 s 窗口已经钉在 PC1 上 ⇒ **备用脚并了也选不上** ✗
 *   ⇒ 扫描改成 **300 ms 一轮、最多 10 轮**：哪一轮某只脚量到足够的边沿就定它 ✓
 *   （`PICK_MIN_EDGES 8` = 至少 8 个下降沿 ⇒ 挡掉浮空脚偶发的噪声边沿）*/
#define PICK_ROUND_US  300000u
#define PICK_ROUNDS    10u
#define PICK_MIN_EDGES 8u

static uint32_t pick_rx_pin(void)
{
    uint32_t cnt[PIN_RX_CANDS], prev[PIN_RX_CANDS], i, t0, round;

    for (round = 0u; round < PICK_ROUNDS; round++) {
        for (i = 0u; i < PIN_RX_CANDS; i++) {
            link_rx_init(RX_CAND[i]);        /* 六只都先设成浮空输入（好一起盯）*/
            prev[i] = (GPIOC_INDR >> RX_CAND[i]) & 1u;
            cnt[i] = 0u;
        }
        t0 = SYSTICK_CNTL;
        while ((uint32_t)(SYSTICK_CNTL - t0) < PICK_ROUND_US) {
            for (i = 0u; i < PIN_RX_CANDS; i++) {
                uint32_t lv = (GPIOC_INDR >> RX_CAND[i]) & 1u;
                if (prev[i] != 0u && lv == 0u) {
                    cnt[i]++;
                }
                prev[i] = lv;
            }
        }
        /* ★★ 2026-12-25 晚（节点 1 又停在暗蓝、整条链不转）：**这里只认 PC1 有信号** ——
         *   连「PC1 没边沿就挑边沿最多的备用脚」也不行：浮空脚上的噪声（别的板/线圈开关）
         *   照样能凑够 8 个 ⇒ 选错脚 ⇒ 只靠串扰听到 ~30% 的帧、永远挨不到 ENUM
         *   ⇒ 灯停在暗蓝、屏退回 8×8 灰格 ✗（这个故障反复出现）
         *   PC1 真没信号（没焊/没接）⇒ 也回 PC1，换脚交给后面那段「听 2 s 没解出帧 →
         *   逐只试听」按 **解出过一帧** 来认（那条路绝不会被噪声骗）✓ */
        if (cnt[0] >= PICK_MIN_EDGES) {
            return RX_CAND[0];               /* PC1 有信号 ⇒ 就是它 ✓ */
        }
    }
    return PIN_RX;                           /* PC1 静音 ⇒ 仍回 PC1（备用脚交给解出帧扫描）*/
}

/* 用了备用脚 ⇒ 闪黄 = 脚号 + 1 下（PC0→1、PC2→3 …；PC1 = 0 下 ✓）*/
static void blink_alt(uint32_t pin)
{
    uint32_t n = pin + 1u;

    if (pin == PIN_RX) {
        return;
    }
    while (n-- != 0u) {
        led(255u, 255u, 0u);
        delay_ms(40u);
        led(0u, 0u, 0u);
        delay_ms(90u);
    }
}

/* 听 `usec` 微秒；收到一帧就置 `*have = 1` 并返回 ✓ */
static void listen_for(uint32_t usec, uint8_t *cmd, uint8_t *payload, uint8_t *plen,
                       uint8_t *have)
{
    uint32_t t0 = SYSTICK_CNTL;

    while ((uint32_t)(SYSTICK_CNTL - t0) < usec) {
        if (frame_recv(cmd, payload, plen, 50u)) {
            *have = 1u;
            return;
        }
    }
}

static void jump_to_app(void)
{
    void (*app)(void) = (void (*)(void))APP_BASE;
    app();
}

/* ★★ 2026-12-17 晚（bus-protocol.md §4.2）：**位置枚举**的可见反馈 —— 蓝闪 `n+1` 下 = 我第几块
 *   ⚠ 每下 50 ms（15 + 35）：链长了也要在 `GAP_ENUM_MS`(400 ms) 里闪完（k ≤ 8 ⇒ 450 ms 略超，
 *     第 1 轮可能错过 `BEGIN`，下一轮就对齐了 ✓）*/
static void blink_index(uint8_t n)
{
    uint32_t k = (uint32_t)n + 1u;

    while (k-- != 0u) {
        led(0u, 0u, 200u);
        delay_ms(15u);
        led(0u, 0u, 0u);
        delay_ms(35u);
    }
}

/* ★★ 2026-12-17 晚（bus-protocol.md §4.4 的台架简化版）：**反向时隙** —— 回读（ACK）
 *
 *   `QUERY(n)` 到了之后，**所有人都把 TX 脚松手**（→ 输入上拉，总线空闲高；4 块那版图没装
 *   10 kΩ ⇒ 这个内部上拉就是唯一的上拉 ✓）。然后在这 `REV_WINDOW_US` 里：
 *     · **被点名的**（`mine != 0`）在自己的 `REV_DELAY_US` 之后，把**自己的 RX 线开漏拉低**
 *       `REV_LOW_US` ⇒ 这个「低」往上游传
 *     · 谁**在下游那条线上看到低**（`GPIOD_INDR` 的 PD2 位）⇒ 立刻把自己上游的 RX 线也拉低
 *       —— **只传不造**（不注入新脉冲 ✓）⇒ 主控那条线上也看得到 ✓
 *   时间账（3 块，实测帧长 1.65 ms / 7 B；`QUERY` 之后还有一个 10 ms 白闪）：
 *     第 k 块窗口起点 t_k = T + (k+1)×1.65 + 10 ms ⇒ 节点1 = T+13.3 ｜节点3 = T+16.6
 *     被点名的节点3 在 t_3+2 = **T+18.6 ms** 拉低 0.5 ms；
 *     节点1 的窗口 = [T+13.3, T+25.3] ✓ 罩得住；主控采样 [T+1.85, T+23.85] ✓ 看得到
 *     （主控 `POLL_SAMPLE_US` = 22 ms、`POLL_QUIET_MS` = 8 ms ✓ 见 master.c —— 等节点的窗口走完再问下一个）*/
#define REV_DELAY_US   2000u       /* 被点名的：收到后等这么久再拉（让上游都进窗口）*/
#define REV_LOW_US      500u       /* 拉低多久（主控 2 MS/s 采样够看得见 ✓）*/
/* ★ 2026-12-17 晚：窗口按**链长**放大 —— node1 的窗口 [T+13.3, T+13.3+W] 要罩住最远那颗
 *   拉低的时刻 `(k+1)·1.65 + 12 ms` ⇒ `W ≥ 1.65(k+1) − 1.3` ⇒ W=24000 ⇒ **k ≤ 14 颗** ✓ */
#define REV_WINDOW_US 24000u
static void reverse_slot(uint8_t n, uint32_t rx_pin, uint8_t mine)
{
    uint32_t t0, dt;
    int driving = 0;

    (void)n;
    link_tx_release();             /* 让出下游线（输入上拉）*/
    link_rx_low(0);                /* 上游线也放开（输入上拉）*/

    t0 = SYSTICK_CNTL;
    while ((uint32_t)(SYSTICK_CNTL - t0) < REV_WINDOW_US) {
        int want = 0;
        dt = (uint32_t)(SYSTICK_CNTL - t0);

        if (mine != 0u && dt >= REV_DELAY_US && dt < (REV_DELAY_US + REV_LOW_US)) {
            want = 1;                             /* 我被点名 ⇒ 拉低 */
        }
        if ((GPIOD_INDR & (1u << PIN_TX)) == 0u) {
            want = 1;                             /* 下游被拉低 ⇒ 接力 */
        }
        if (want != driving) {
            driving = want;
            link_rx_low(driving);
        }
    }
    link_rx_low(0);
    link_rx_init(rx_pin);          /* RX 回到浮空输入（平时那样）*/
    link_tx_init();                /* 收回总线（推挽、空闲高）*/
}

/* ★★ 2026-12-20：`READV(index)` 的反向应答 —— **一个起始标记 ＋ 8 个数据脉冲**（宽度编码）
 *
 *   剧本（相对进入反向窗口的时刻 t0）：先等 `RV_DELAY_US`，然后
 *      标记：低 `RV_MARK_US`(3 ms) → 高 `RV_GAP_US`(2 ms) →
 *      数据：从 bit7 到 bit0，每位「低 0.5 ms（0）/ 1.5 ms（1）→ 高 2 ms」
 *   只有**被点名的**那块（`named != 0`）照剧本驱动；别的块（以及被点名块在"不驱动"的空档）
 *   照旧做「下游低 ⇒ 我把上游也拉低」的接力 ✓（只传不造）
 *   ⇒ 主控那边只看**单个脉冲多宽**就能解码 —— 两块芯片的 SYSTICK 有误差也不怕 ✓（见 chain.h RV_*）
 * ★★ 2026-12-21 晚（抓包 13 抓到）：**标记后面原来没插空档** ⇒ 标记(3 ms) 和 bit7 的低电平
 *   **粘成一个脉冲**（3.5 / 4.5 ms）⇒ 主控把它当「标记」吃掉，后面 7 位全往前错一格、
 *   最低位超时算 0（节点报 173 → 主控只解出 90 ✗）。读数一直是 0 时看不出来 ✓
 *   ⇒ 段号改成「奇数 = 空档（seg=1 就是标记后那 2 ms）、偶数 2…16 = bit7…bit0」
 */
static int bg_sample(void);              /* 定义在下面（反向窗口尾巴里也要用）*/

/* ★★ 2026-12-22（用户实测：手机不动、屏上 0 格「将近 20 s 才红一次」）：
 *   **反向窗口的尾巴里就地采一次线圈**。
 *   账：节点听 30 ms → 采 7.4 ms，可一轮里 8 个 `READV` 它 ~59% 听得到，**每听到一个就要占
 *   60 ms 反向窗口**（`RV_TOTAL_US`）⇒ 抓包 21 里 191 帧 × 60 ms ≈ 12 s / 13.5 s ⇒ **90% 的时间
 *   耗在窗口里**，采样占空只剩 ~1.3%（≈2.6 Hz）⇒ 手机那种 **20 ms 一串**（`bench-instruments.md`
 *   §C2）的脉冲场 **3% 的机会撞上** ⇒ 17 s 见一次红 ✗
 *   而窗口里：**没被点名的整段 60 ms 都空转**（只做接力）、被点名的做完自己 8 位（≈33 ms）也空转
 *   ⇒ 这些空转时间全拿采一点（7.4 ms 一次）⇒ 采样占空 ~1.3% → **~50%** ✓
 *   安全条件：**这个窗口里没见过下游拉低**（`saw_low == 0`）⇒ 没有要接力的事，盲 7.4 ms 也无害。
 *   排队（下游被点名的）节点从 ~2 ms 就开始拉低 ⇒ `saw_low=1` ⇒ 不采 ✓（还是纯接力）
 */
static void reverse_readv(uint8_t named, uint8_t value, uint32_t rx_pin)
{
    uint32_t t0, dt;
    uint32_t next = RV_DELAY_US;          /* 剧本里下一个跳变点（相对 t0）*/
    int seg = 0;                          /* 0 = 还没发 ｜ 1 = 标记后空档 ｜ 2,4…16 = bit7…bit0 ｜ 奇数 = 空档 */
    int sched = 0;                        /* 剧本要求现在是不是低 */
    int applied = 0;                      /* 引脚现在实际是不是低 */
    int saw_low = 0;                      /* ★ 这个窗口里见过下游拉低没有（= 下游在发）*/
    int want;

    link_tx_release();
    link_rx_low(0);
    t0 = SYSTICK_CNTL;

    while ((uint32_t)(SYSTICK_CNTL - t0) < RV_TOTAL_US) {
        dt = (uint32_t)(SYSTICK_CNTL - t0);

        if (named != 0u && dt >= next) {
            if (seg == 0) {                              /* 起始标记 */
                sched = 1;
                next = dt + RV_MARK_US;
                seg = 1;
            } else if (seg <= 17) {
                if ((seg & 1) != 0) {                    /* 奇数 = 空档（★ 含标记后那 2 ms）*/
                    sched = 0;
                    next = dt + RV_GAP_US;
                } else {                                 /* 偶数 2…16 = bit7 … bit0 */
                    uint32_t bitsh = (uint32_t)(8 - seg / 2);

                    sched = 1;
                    next = dt + (((value >> bitsh) & 1u) ? RV_LOW1_US : RV_LOW0_US);
                }
                seg++;
            } else {
                sched = 0;
            }
        }

        want = sched;
        if ((GPIOD_INDR & (1u << PIN_TX)) == 0u) {       /* 下游被拉低 ⇒ 接力 */
            want = 1;
            saw_low = 1;
        }
        if (want != applied) {
            applied = want;
            link_rx_low(want);
        }

        /* ★ 空转时间用来采线圈（见函数头注释）：自己的排程完了 ＋ 没有下游要接力
         * ★★ 2026-12-25（3 节点实测）：**纯接力窗口（named==0）里不采** —— `bg_sample()` 要盲
         *   7.4 ms，而下游最早在窗口 `dt≈22 ms` 说话（节点3：收帧 1.5 ＋ 中继 1.5 ＋ 量 7 ＋
         *   RV_DELAY 2 ＋ …）⇒ 原来 `dt>=20 ms` 就采，会把下游的标记/数据位整个吞掉 ✗
         *   只有「自己答」的窗口尾巴里才采（自己那 8 位 `dt>=36 ms` 就发完了，后面没人说话）✓ */
        if (named != 0u && sched == 0 && saw_low == 0 && dt >= 36000u) {
            (void)bg_sample();                           /* ≈7.4 ms，不可打断 */
            continue;
        }
    }
    link_rx_low(0);
    link_rx_init(rx_pin);
    link_tx_init();
}

/* ★ 2026-12-20 晚：**节点灯显示读数**（链上模式）—— 和单板模式同一套灯语
 *   `v` = `(峰值 − 零点) >> 4`（1 单位 ≈ 19.5 mV）；门限照 `min-bringup/main.c`：
 *   500 / 800 / 1500 / 2500 / 3500 mV ⇒ v = 26 / 41 / 77 / 128 / 179 ✓
 *   ★ 2026-12-20 二改（用户）：灯色**留着**（不再 15 ms 就撤）—— 「节点时灯色也要随场强变」✓
 * ★★ 2026-12-22 用户判了一遍色：**「蓝 / 暗蓝 / 深蓝 / 青 在 LED 上分不出来」**
 *   ⇒ ① 没场**回到暖白 (52,40,24)**（屏上也改暖白，两边同一套语义）；
 *     ② **青 → 换成 绿/黄**：整条梯度改成 **暖白 → 蓝 → 绿 → 黄 → 橙 → 红**（冷→热，每档都分得开）✓
 *   屏 `main-mcu/main.c` 的 `BAND[]` 就是照这 6 个颜色写的（同一套门限）✓ */
#define BAND0_R   52u                    /* 暖白 = 没场（★ 2026-12-22 回到暖白）*/
#define BAND0_G   40u
#define BAND0_B   24u

static void led_band_show(uint8_t v)
{
    if (v < 26u) {                           /* < 500 mV：没场 ⇒ 暖白 */
        led(BAND0_R, BAND0_G, BAND0_B);
        return;
    }
    if (v < 41u) {
        led(0u, 0u, 255u);                   /* 蓝：很弱（500–800 mV）*/
    } else if (v < 77u) {
        led(0u, 255u, 0u);                   /* 绿（800–1500 mV）★ 原来是青 */
    } else if (v < 128u) {
        led(255u, 255u, 0u);                 /* 黄（1500–2500 mV）★ 原来是绿 */
    } else if (v < 179u) {
        led(255u, 120u, 0u);                 /* 橙（2500–3500 mV）*/
    } else {
        led(255u, 0u, 0u);                   /* 红：很强（≥ 3500 mV）*/
    }
}

/* ── 链上模式的「量一次」：**后台一直采**（`bg_sample()`）＋ 2 s 峰值保持 ──
 * ★ 为什么不能只在 `READV` 时采：**手机 NFC 是脉冲场**（每 ~1.15 s 打一包、占空 ≈4%、一包 ≈45 ms，
 *   见 `bench-instruments.md` §E3-实测2）⇒ 只采 3 点（22.5 ms）的话命中率才 ~5%（抓包 12 实测 ✗）
 *   ⇒ 帧间隙里也采（`bg_sample()`）⇒ 占空 ~65% ⇒ 这种脉冲场也跑不掉 ✓
 * ★ 时间账：`cm_read()` 1 点 7.5 ms ＋ 反向窗口 `RV_TOTAL_US` 60 ms ＋ 灯 1 ms = **68.5 ms < `RV_QUIET_US` 100 ms** ✓
 *   （主控等标记最多 35 ms：标记在 7.5 + `RV_DELAY_US` 2 = ~10 ms（实测 ~12.4）就发 ⇒ 余量 ~22 ms ✓）
 *   ★ 2026-12-21 提速：`RV_TOTAL_US` 80→60、等标记 50→35 ⇒ READV 间隔 56.6→~41.6 ms（没人答）／
 *     121→~101 ms（答了）；单节点一轮 ≈623 → **~500 ms** ✓*/
#define CM_PEAK_HOLD_US  2000000u
/* ★★ 2026-12-25 晚（用户：**RC522 连续发 13.56 MHz** 时节点只亮一下、2 s 后变暖白）：
 *   脉冲场（手机 NFC）下「2 s 没新峰值 ⇒ 当没场」是对的；但**连续场**里 s 一直很高、
 *   只是不再刷新峰值 ⇒ 那条 release 会把零点拉到场里 ⇒ v→0 ⇒ 暖白 ✗
 *   ⇒ 2 s 到了再看一眼：`s − cm_base` 还大于这个门（≈244 mV，v≈12）＝场还在 ⇒ 只续计时；
 *     已经回到零点附近 ＝ 真没场 ⇒ 才 `cm_base = cm_peak = s` 归零 ✓
 * ★★ 2026-12-25 晚 二改（用户：**连续场里信号源远离时，峰值保持不下来 ⇒ 读数不随场强变**）：
 *   光「续峰值保持」不够 —— 连续场强度下降时 `cm_peak` 还钉在旧的最大值 ✗
 *   ⇒ 加「连续场」判定：`s − cm_base > CM_CONT_CODE` **连续**超过 `CM_CONT_ON_US`(1 s)
 *     ⇒ **跟随模式**：`cm_peak` 跟着现在的 s 走（升：立刻；降：每次拉 1/4，防抖）
 *     否则（脉冲场，如手机 NFC —— 两包之间 s 会回零点）⇒ 还是「峰值保持 2 s」✓ */
#define CM_CONT_CODE     200u
#define CM_CONT_ON_US    1000000u

static uint16_t cm_base, cm_peak;
static uint32_t cm_peak_at;
static uint32_t cm_low_at;              /* 最后一次见到「没场」样本的时刻（判连续场）*/
static uint8_t  cm_inited, cm_last_v;
static uint8_t  cm_named;               /* ★ 2026-12-22：被点过名没有（第一次被点名后灯不再用暗蓝诊断色）*/

/* ★★ 2026-12-21（抓包 12）：把「采一点」拆出来单独用 —— **链上模式也要一直在量**。
 *   原来只在被点名（`READV` 命中自己）时采 3 点（22.5 ms），而节点一轮只能收 1 帧
 *   ⇒ 采样占空 ~3%；手机 NFC 是**脉冲场**（一包 ≈45 ms、每 ~1.15 s 一包、占空 ≈4%）
 *   ⇒ 抓到那包的概率才 ~5% —— 抓包 12 里手机 NFC 开着，唯一那次 `cm_read()` 采到的还是 0 ✗
 *   ⇒ 帧间隙里也采（见 `bg_sample()`）⇒ 采样占空 ~65%，检出率和单板模式一样 ✓ */
static void cm_update(uint16_t s)
{
    uint32_t now = SYSTICK_CNTL;
    uint16_t d;

    if (cm_inited == 0u) {
        cm_inited = 1u;
        cm_base = s;
        cm_peak = s;
        cm_peak_at = now;
        cm_low_at = now;
    }
    if (s < cm_base) {                       /* 零点：往下跟得快（同 min-bringup）*/
        cm_base = (uint16_t)(cm_base - (uint16_t)(((cm_base - s) + 3u) >> 2));
    }
    d = (s > cm_base) ? (uint16_t)(s - cm_base) : 0u;
    if (d <= CM_CONT_CODE) {
        cm_low_at = now;                     /* 这个样本是「没场」⇒ 不算连续场 */
    }

    if ((uint32_t)(now - cm_low_at) > CM_CONT_ON_US) {
        /* ── 连续场（RC522 常发）：跟着现在的电平走（升：立刻；降：每次拉 1/4）── */
        if (s >= cm_peak) {
            cm_peak = s;
        } else {
            cm_peak = (uint16_t)(cm_peak - (uint16_t)(((cm_peak - s) + 3u) >> 2));
        }
        cm_peak_at = now;
        return;
    }

    if (s >= cm_peak) {
        cm_peak = s;
        cm_peak_at = now;
    } else if ((uint32_t)(now - cm_peak_at) > CM_PEAK_HOLD_US) {
        /* ★★ 2026-12-24（`-11.sr` 遥测实测）：**2 s 没再见到新峰值 ⇒ 当没场，零点跟峰值一起归到现在这一档**。
         *   原来只把 peak 拉下来 ⇒ 场里那些低采样（静止 1300、场里低到 240）把 `cm_base` 一路拖走，
         *   手机一走 v = (1331−240)>>4 = 68 = **绿档**就停在那儿 ✗（`-10.sr` 也量到同样的事）。
         *   现在 release 时 `cm_base = cm_peak = s` ⇒ v 立刻回 0 ⇒ 灯回暖白；下一场再来照样量得到 ✓ */
        cm_base = s;
        cm_peak = s;
        cm_peak_at = now;
    }
}

/* 被点名的这块才量：再补一点（后台本来就在采 ✓）⇒ 返回「峰值 − 零点」（12-bit 码）
 * ★ 2026-12-21：从 3 点（22.5 ms）减到 1 点 —— 后台采得够密了，这里只要「临门再确认一下」✓ */
static uint16_t cm_read(void)
{
    cm_update(rc_read12());
    return (cm_peak > cm_base) ? (uint16_t)(cm_peak - cm_base) : 0u;
}

/* 等 `us` 微秒（纯等待）
 * ★★ 2026-12-22（抓包 19 / 20 实测）：**「采样被 RX 边沿打断」这条路在 chain 模式下一帧都收不到**
 *   —— 打断之后相位归零 ＋ 首字节解错（连着两版修：门限地板、打断点就地量完，都没用 ✗）
 *   而**单板模式那套「听 3 ms → 采一次（不可打断）」反而收得到**（抓包 19/20 那 14 帧全是它抓的）
 *   ⇒ chain 模式改成**同一个思路**，只是把「听」放长到 **30 ms**（见 main 里的 `frame_recv`）
 *   ⇒ 听 30 ms / 采 7.4 ms ＝ 能听到 ~80% 的帧、采样占空 ~20%（≈24 Hz，对 2 s 峰值保持够用 ✓）*/
static void wait_us(uint32_t us)
{
    uint32_t t0 = SYSTICK_CNTL;

    while ((uint32_t)(SYSTICK_CNTL - t0) < us) {
    }
}

/* 采一点（chain 模式帧间隙里用）—— 和 `rc.c` 的 `rc_read12()` 同一个套路
 * （放电 2 ms → 释放 → 等 3 ms → 16 次过采样），**不可打断**（见上面 `wait_us` 的说明）
 * 耗时 ≈ 7.4 ms */
static int bg_sample(void)
{
    uint32_t i, sum = 0u;

    rc_low();
    wait_us(2000u);
    rc_release();
    wait_us(3000u);
    for (i = 0u; i < 16u; i++) {
        ADC1_CTLR2 |= ADC_CTLR2_SWSTART;
        wait_us(120u);                       /* ≈0.12 ms ≈ `rc.c` 那个 EOC 等待窗（转换只要 ~21 µs ✓）*/
        sum += (uint32_t)(ADC1_RDATAR & 0x03FFu);
    }
    cm_update((uint16_t)(sum >> 2));
    return 1;
}

/* ══════════════ 单板模式（没有主控点名）：照 `min-bringup/main.c` 自己量 ＋ 灯按档变色 ══════════════
 * ★★ 2026-12-20 晚（用户要）：**一份固件两种身份**
 *   ① 链上（1 s 内收到过帧）—— 只听帧；每次 `READV` 量一次 → 反向回传 ＋ 灯亮档位色（`led_band`）
 *   ② 单板（> 1 s 没帧）    —— 自己循环量（零点跟踪 ＋ `SA_WIN_N` 点峰值窗口 ＋ 进出档确认 ＋ 滞回）
 *      → 灯按档变色（无场 = 暖白 `(52,40,24)`，正是 `min-bringup` 那套灯语）
 *   单板模式下每轮只留 3 ms 听帧（`frame_recv(…,3)`）⇒ 主控一出现（ENUM 每 ~1.2 s 重发）就能切回 ① ✓
 *   判据/门限**照抄** `min-bringup/main.c`（500/400 mV、ENTER 8 / EXIT 24、滞回 100 mV、
 *   窗口 192 点 ≈ 2.2 s —— 这里采样 ≈86 Hz，比那份慢一点点，所以 `WIN_N` 256→192 保持同样时长）*/
#define SA_NOISE_MV    500u
#define SA_RELEASE_MV  400u
#define SA_ENTER_N       8u
#define SA_EXIT_N       24u
#define SA_HYST_MV     100u
#define SA_WIN_N       192u          /* ⚠ 192 不是 2 的幂 ⇒ 别用 &(N-1) 绕圈，见 `sa_step()` 里的 if ✓ */
#define SA_DISPLAY      10u          /* 每 10 次采样刷一次灯（≈115 ms）*/

static const uint16_t SA_BAND_MV[4] = { 800u, 1500u, 2500u, 3500u };

static uint16_t sa_win[SA_WIN_N];
static uint16_t sa_base, sa_widx;
static uint16_t sa_base_tick;
static uint8_t  sa_hot, sa_band, sa_n_hi, sa_n_lo, sa_tick, sa_inited;

static void sa_reset(void)
{
    sa_inited = 0u;
    sa_hot = 0u;
    sa_band = 0u;
    sa_n_hi = 0u;
    sa_n_lo = 0u;
    sa_tick = 0u;
    sa_base_tick = 0u;
    sa_widx = 0u;
}

static uint8_t sa_band_of(uint32_t mv)
{
    uint8_t b = 0u;

    while (b < 4u && mv >= SA_BAND_MV[b]) {
        b++;
    }
    return b;
}

static uint8_t sa_band_hyst(uint8_t b, uint32_t mv)
{
    uint32_t lo = (b == 0u) ? 0u : SA_BAND_MV[b - 1u];
    uint32_t hi = (b >= 4u) ? 0xFFFFFFFFu : SA_BAND_MV[b];

    if (b < 4u && mv >= hi + SA_HYST_MV) {
        return (uint8_t)(b + 1u);
    }
    if (b > 0u && mv + SA_HYST_MV < lo) {
        return (uint8_t)(b - 1u);
    }
    return b;
}

static uint8_t sa_level(uint32_t mv)
{
    uint32_t lv = 40u + (mv * 215u) / 2500u;

    return (uint8_t)((lv > 255u) ? 255u : lv);
}

static uint8_t sa_scale(uint8_t c, uint8_t lv)
{
    return (uint8_t)(((uint16_t)c * lv) >> 8);
}

static void sa_step(void)
{
    uint16_t s = rc_read12();
    uint16_t i, peak = 0u, exc;
    uint32_t mv;

    if (sa_inited == 0u) {
        sa_inited = 1u;
        sa_base = s;
        for (i = 0u; i < SA_WIN_N; i++) {
            sa_win[i] = s;
        }
    }

    /* 零点：只在没进档时跟（往下快 / 往上很慢，进档期间冻结）—— 同 `min-bringup` ✓ */
    if (sa_hot == 0u) {
        if (s < sa_base) {
            uint16_t d = (uint16_t)(sa_base - s);
            sa_base = (uint16_t)(sa_base - (uint16_t)((d + 3u) >> 2));
        } else if (++sa_base_tick >= 256u) {
            uint16_t d;

            sa_base_tick = 0u;
            d = (uint16_t)(s - sa_base);
            sa_base = (uint16_t)(sa_base + (uint16_t)((d + 8u) >> 4));
        }
    }

    sa_win[sa_widx] = s;
    if (++sa_widx >= SA_WIN_N) {
        sa_widx = 0u;
    }

    for (i = 0u; i < SA_WIN_N; i++) {          /* 窗口峰值（脉冲场被连成稳定读数）*/
        if (sa_win[i] > peak) {
            peak = sa_win[i];
        }
    }
    exc = (peak > sa_base) ? (uint16_t)(peak - sa_base) : 0u;
    mv = rc_code_to_mv(exc);

    if (sa_hot == 0u) {
        if (mv >= SA_NOISE_MV) {
            if (++sa_n_hi >= SA_ENTER_N) {
                sa_hot = 1u;
                sa_n_lo = 0u;
                sa_band = sa_band_of(mv);
            }
        } else {
            sa_n_hi = 0u;
        }
    } else {
        if (mv < SA_RELEASE_MV) {
            if (++sa_n_lo >= SA_EXIT_N) {
                sa_hot = 0u;
                sa_n_hi = 0u;
                sa_band = 0u;
            }
        } else {
            sa_n_lo = 0u;
        }
    }
    if (sa_hot != 0u) {
        sa_band = sa_band_hyst(sa_band, mv);
    }

    if (++sa_tick >= SA_DISPLAY) {
        sa_tick = 0u;
        if (sa_hot == 0u) {
            led(BAND0_R, BAND0_G, BAND0_B);   /* 深蓝 = 没场（★ 2026-12-22：和屏上同色，原来暖白 ✗）*/
        } else {
            uint8_t r, g, b, lv = sa_level(mv);

            switch (sa_band) {
            case 0u:  r = 0u;   g = 0u;   b = 255u; break;   /* 蓝：很弱（500–800 mV）*/
            case 1u:  r = 0u;   g = 255u; b = 0u;   break;   /* 绿（800–1500）★ 原青 */
            case 2u:  r = 255u; g = 255u; b = 0u;   break;   /* 黄（1500–2500）★ 原绿 */
            case 3u:  r = 255u; g = 120u; b = 0u;   break;   /* 橙（2500–3500）*/
            default:  r = 255u; g = 0u;   b = 0u;   break;   /* 红：很强 */
            }
            led(sa_scale(r, lv), sa_scale(g, lv), sa_scale(b, lv));
        }
    }
}

void main(void)
{
    uint8_t payload[CH_MAX_PAYLOAD];
    uint16_t img_len = 0u, got = 0u, crc = 0xFFFFu;
    uint16_t expect_chunk = 0u;        /* 链上 64 B 一块（`CH_CHUNK`）；V006 四块一页 */
    uint8_t iap_err = 0u;              /* 有哪一页写失败过（⇒ END 时不许写 META）*/
    uint8_t cmd, plen, have = 0u;
    uint8_t my_index = 0xFFu;          /* 位置枚举给的位置（§4.2；0xFF = 还没枚举过）*/
    uint8_t iap_ok = 0u;               /* 这一次 IAP 成没成（回读时要不要应答 ✓）*/
    uint32_t ok_at = 0u;               /* END 成功的时刻（老主控不来回读 ⇒ 3 s 后自己跳）*/
    uint32_t rx_pin;
    uint32_t last_frame = 0u;          /* 最后一次收到帧的时刻（判「链上 / 单板」✓）*/
    int chain = 0;                     /* 0 = 单板（自己量＋按档变色）｜1 = 链上（只听主控）*/
    uint32_t rstf;
#ifdef CHIP_V006
    uint32_t exten;
#endif

    /* ★★ 2026-12-22（抓包 18 ＋ 用户看灯）：**节点每 ~1.5 s 复位一次**（白闪 0.6 s 在重复）
     *   ⇒ 开机把这回的**复位原因**读出来（`RCC_RSTSCKR`，读完写 `RMVF` 清掉），
     *     白闪之后用「**闪红灯 N 下**」报给用户（一眼看出是谁干的）：
     *       1 = NRST 脚 ▏2 = 上电/掉电（POR/PDR）▏3 = 软件 ▏**4 = 看门狗 IWDG** ▏5 = 窗口看门狗
     *       6 = LOCKUP 复位（CH32V006 `EXTEN_CTR.LKUPRST`，RSTSCKR 不会置位）
     *       7 = ADC 复位（`RCC_ADCRSTF`）▏8 = OPA/CMP 复位（`RCC_OPCMRSTF`）
     *       ▏9 = 一个标志都没置（看不懂）*/
    rstf = RCC_RSTSCKR;
#ifdef CHIP_V006
    exten = EXTEN_CTR;
#endif
    RCC_RSTSCKR |= RCC_RSTSCKR_RMVF;

    ws_init();
    /* 先把上一次可能留下的「刚被刷过」标记清掉（复位不丢 RAM ⇒ 不清会误报 ✓）*/
    *(volatile uint32_t *)CH_FRESH_ADDR = 0u;
    /* ★ 开机白闪 0.6 s = **这份固件真的在跑**（2026-12-17 加：先分清"没跑起来"和"收不到帧" ✓）
     *   用户：0.2 s 太短 ⇒ 放长到 0.6 s（还看得清，也不会吃掉后面的 2 s 听帧窗口 ✓）*/
    led(255u, 255u, 255u);
    delay_ms(600u);
    {
        uint32_t n = 9u, k;

        if ((rstf & RCC_RSTSCKR_IWDGRSTF) != 0u) {
            n = 4u;
        } else if ((rstf & RCC_RSTSCKR_WWDGRSTF) != 0u) {
            n = 5u;
        } else if ((rstf & RCC_RSTSCKR_SFTRSTF) != 0u) {
            n = 3u;
        } else if ((rstf & RCC_RSTSCKR_PORRSTF) != 0u) {
            n = 2u;
        } else if ((rstf & RCC_RSTSCKR_PINRSTF) != 0u) {
            n = 1u;
#ifdef CHIP_V006
        } else if ((exten & EXTEN_LOCKUP_RSTF) != 0u) {
            n = 6u;
        } else if ((rstf & RCC_RSTSCKR_ADCRSTF) != 0u) {
            n = 7u;
        } else if ((rstf & RCC_RSTSCKR_OPCMRSTF) != 0u) {
            n = 8u;
#endif
        }
        for (k = 0u; k < n; k++) {          /* 闪红灯 N 下 = 复位原因（见上面那张表）*/
            led(255u, 0u, 0u);
            delay_ms(60u);
            led(0u, 0u, 0u);
            delay_ms(60u);
        }
    }
    /* ★ 2026-12-17：**先把"时间基准死没死"问清楚** —— SYSTICK 不走的话收/发都不会工作，
     *   而且我会在下面的 2 s 窗口里死等（看着就像"卡暗蓝"）⇒ 直接**常亮黄 (255,255,0)** 停机 ✓ */
    if (!systick_runs()) {
        led(255u, 255u, 0u);
        for (;;) {
        }
    }
    link_tx_mask(PIN_TX_SOLO);         /* ★ 只驱动 PD2 —— PD5/PD6 是线圈采样脚（rc.c）✓ */
    link_tx_init();
    rc_init();                         /* ★ 线圈采样（PD5 开漏放电 / PD6 = A6）—— READV 时用 */
    rx_pin = pick_rx_pin();            /* PC0…PC5 谁有活动用谁 ✓（默认 PC1）*/
    link_rx_init(rx_pin);
    blink_alt(rx_pin);                 /* 用了备用脚 ⇒ 闪黄（次数 = 脚号 + 1）*/

    led(0u, 0u, 32u);                  /* 暗蓝 = bootloader 在等 */

    /* 先听 2 s —— ★ 2026-12-17 修：原来是 `for (t = 0; t < 2000; t += 100)`，但 `frame_recv()`
     * 在"这一字节不是 0xAA"时会**立刻**返回 ⇒ 那 20 圈其实只有几毫秒 ✗（现在按 SYSTICK 计时，
     * 1 tick ≈ 1 µs ⇒ 2 s = 2 000 000 tick ✓）*/
    listen_for(2000000u, &cmd, payload, &plen, &have);

    /* ★★ 2026-12-17 晚：**2 s 里一个脉冲都没量到 ⇒ 把其余候选脚各听 400 ms，挑"边沿最多"的那只**
     *   为什么：接力链上**下游节点上电时上游还没开始转发**（它也在白闪/扫描）⇒ 开机那 0.6 s
     *   的扫描看不到流量、只能默认 PC1；若这颗 PC1 不通就白等 ✗
     *   ★ 判据用"谁边沿多"而不是"谁有边沿"：没接线的脚是浮空，可能偶发噪声边沿 ✗ */
    if (have == 0u) {
        uint32_t k, best_pin = rx_pin;

        for (k = 0u; k < PIN_RX_CANDS && have == 0u; k++) {
            if (RX_CAND[k] == rx_pin) {
                continue;                       /* 刚才听过的跳过 */
            }
            link_rx_init(RX_CAND[k]);
            rx_pulse_count = 0u;
            listen_for(400000u, &cmd, payload, &plen, &have);
            if (have != 0u) {
                best_pin = RX_CAND[k];          /* 直接收到帧 ⇒ 就是它 ✓ */
                break;
            }
        }
        /* ★ 2026-12-25：**只认「解出过一帧」的脚** —— 原来还按「谁的脉冲多」挑，
         *   浮空脚上的噪声也算 ⇒ 选错脚（见 `pick_rx_pin` 的注释）✗ */
        if (have != 0u) {
            rx_pin = best_pin;
            link_rx_init(rx_pin);
            blink_alt(rx_pin);
        } else {
            link_rx_init(rx_pin);               /* 六只都没听到帧 ⇒ 回到原来那只（暗蓝）*/
        }
    }
    if (have == 0u) {
        uint16_t vlen;
        if (app_valid(&vlen)) {
            led(0u, 255u, 0u);         /* 绿：app 有效 ⇒ 跳（上电直接跑新固件）*/
            delay_ms(100u);
            jump_to_app();
        }
        /* ★ 2026-12-17：2 s 听完了还没解出任何帧 ⇒ 用颜色说清"线上有没有信号"：
         *   青 (0,120,120) = **量到过低脉冲**（线通了、但解码没过 ⇒ 我的问题）
         *   仍暗蓝         = **一个脉冲都没量到**（没接线 / 主控没发 / 引脚不对）*/
        if (rx_pulse_count != 0u) {
            led(0u, 120u, 120u);
        }
    }

    /* ★★ 2026-12-21：开机这 2 s 里听到的帧也**算数**（把身份钉在「链上」）——
     *   原来 `chain = 1` 只在主循环那支 `frame_recv()` 成功时才设 ⇒ 开机抓到的那一帧
     *   白抓（`have = 1` 时主循环跳过 frame_recv）⇒ 随即退回**单板模式**（每轮只留 3 ms 听帧）
     *   ⇒ 之后全靠碰运气再抓一帧才回链上 ✗（主控每 57 ms 一帧，3 ms 窗口 ⇒ 只 ~25% 机会）
     *   ⇒ 现在：开机听到帧就直接 `chain = 1`，主循环后面就按 100 ms 连续听 ✓ */
    if (have != 0u) {
        chain = 1;
        last_frame = SYSTICK_CNTL;
    }

    for (;;) {
        if (have == 0u) {
            /* ★ 2026-12-20 晚：**两种身份** ——
             *   链上（1 s 内收到过帧）⇒ 只听帧
             *   单板（> 1 s 没帧）    ⇒ 自己量一次 ＋ 刷灯，再留 3 ms 听帧（主控一出现就切回链上 ✓）
             * ★★ 2026-12-22（抓包 19/20）：链上模式**改成「听 30 ms → 采一次 7.4 ms」**
             *   （原来那套「听 4 ms ＋ 可被打断的 7 ms 采样」实测**一帧都收不到** ⇒ 见 `wait_us` 注释）
             *   ⇒ 听得到的帧 ~80%、采样占空 ~20%（≈24 Hz）✓ */
            if (!frame_recv(&cmd, payload, &plen, (chain != 0) ? 30u : 3u)) {
                /* ★ 2026-12-17 晚：IAP 成功之后**先等主控回读**（QUERY → 应答 → REPORT）；
                 *   老主控/没回读 ⇒ 3 s 超时自己跳 app（退回以前的行为 ✓）*/
                if (iap_ok != 0u && (uint32_t)(SYSTICK_CNTL - ok_at) > 3000000u) {
                    *(volatile uint32_t *)CH_FRESH_ADDR = CH_FRESH_MAGIC;
                    jump_to_app();
                }
                if (chain != 0) {
                    (void)bg_sample();              /* 帧间隙里采一点线圈（被 RX 边沿打断 ✓）*/
                    if ((uint32_t)(SYSTICK_CNTL - last_frame) > 1000000u) {
                        chain = 0;              /* 主控没了 ⇒ 回单板模式 ✓ */
                        sa_reset();
                    }
                } else {
                    sa_step();                  /* 自己量一次 ＋ 按档刷灯 ✓ */
                }
                continue;
            }
            last_frame = SYSTICK_CNTL;
            chain = 1;
        }
        have = 0u;

        if (cmd == CH_CMD_ENUM && plen >= 1u) {
            /* 位置枚举：我认领 N，**下游发 N+1**（§4.2）*/
            uint8_t n = payload[0];
            payload[0] = (uint8_t)(n + 1u);
            frame_send(cmd, payload, plen);
            payload[0] = n;
        } else {
            frame_send(cmd, payload, plen);      /* 原样转发给下游（接力）*/
        }

        /* ★★ 2026-12-20 晚：`READV` 是**周期轮询**（一轮 ~0.6 s 就来一次）——
         *   ✗ 不能走下面那句「收到任一帧就白闪」：灯会一直白（老版本的 `led(255,255,255)` 之后
         *      READV/QUERY 分支都不再把灯改回来 ⇒ 用户看到"先蓝一会儿，然后一直白" ✓ 就是这个）
         *   ⇒ 单独处理：量（★ 2026-12-21：后台 `bg_sample()` 一直在采 ＋ 2 s 峰值保持）→
         *      反向回传 → 灯是档位色（无场=暖白）✓ */
        if (cmd == CH_CMD_READV || cmd == CH_CMD_ENUM) {
            if (cmd == CH_CMD_READV) {
                if (plen >= 1u) {
                    uint8_t mine = (payload[0] == my_index) ? 1u : 0u;
                    uint8_t v = 0u;

                    if (mine != 0u) {                /* 被点名的那块才量线圈 ✓ */
                        v = (uint8_t)(cm_read() >> 4);
                        cm_last_v = v;
                        cm_named = 1u;
                    } else if (cm_named == 0u) {
                        /* ★ 2026-12-21 诊断色（`_work/la/iap-master1node-10.sr`：主控 47 帧全对、
                         *   但 `PD2` 上一个转发帧都没有 ⇒ 节点到底听没听见？）：
                         *   听到 READV 但 `payload[0] != my_index` ⇒ **暗蓝** (0,0,120) 留着；
                         *   一直暖白 = 一个帧都没听到（⇒ 查开机黄闪/RX 脚/接线）✓
                         * ★★ 2026-12-22（用户：**「节点的灯语和热力图不一致」**）：
                         *   这句**只在还没被点过名时**用（开机到第一次被点名，诊断用）。
                         *   原来每听到一个「不是我的」READV 就把灯刷成暗蓝 —— 一轮 8 个 READV 里
                         *   7 个不是我的（节点 ~59% 听到）⇒ 灯**绝大部分时间是暗蓝**，档位色只在
                         *   被点名后闪一下 ⇒ 看着和热力图对不上 ✗ ⇒ 现在灯稳定停在档位色 ✓ */
                        led(0u, 0u, 120u);
                    }
                    /* ★★ 2026-12-25：**只给「自己 / 下游」的格子开窗口** —— 序号比我小的
                     *   （idx < my_index）是上游的事，轮不到我接力 ⇒ 直接跳过 60 ms 窗口、接着听
                     *   下一帧 ✓（`iap-master3node006.sr`：节点1 每帧都开窗口 ⇒ 只听到 0/1/3/5/7）*/
                    if (mine != 0u || my_index == 0xFFu || payload[0] > my_index) {
                        reverse_readv(mine, v, rx_pin);
                    }
                    if (mine != 0u) {
                        led_band_show(cm_last_v);    /* 档位色（后台采到的峰值，见 bg_sample）*/
                    }
                }
            } else if (plen >= 1u && payload[0] != my_index) {
                my_index = payload[0];               /* 位置枚举：记下位置，蓝闪 n+1 下 ✓ */
                blink_index(my_index);
                led_band_show(cm_last_v);
            }
            continue;
        }

        /* ★ 2026-12-17：**阶段色**（用户：别再纠结蓝的深浅，用别的颜色说事 ✓）
         *   白闪 = 收到**任一合法帧**（CRC8 过了 ⇒ 解码确实通了）
         *   紫（120,0,120）= 正要写这一页 Flash（**卡在这儿就是 hang 在擦/写**）
         *   绿 = 这一页写成功 → 再回蓝
         * ★★ 2026-12-17 20:5x（`-11.sr`）：**这两个 delay 必须短** —— 接力链上**每多一跳，
         *   整个处理就晚 ~17 ms**（帧本身要 17 ms 才发完）。最后一颗节点收完 `DATA page 10`
         *   之后只有 **51.9 ms** 就要接 `END`（上游那条线上 `DATA10→END` 的间隔 = 86.1 ms），
         *   原来的 白闪 15 + 写页 8 + 绿 30 = 53 ms ⇒ **差 1.8 ms 把 END 错过**（停在亮蓝 ✗）
         *   ⇒ 白闪 15→**10**、绿 30→**12** ⇒ 收完帧到能再听只花 ~30 ms ⇒ 余量 ~22 ms ✓ */
        led(255u, 255u, 255u);
        delay_ms(10u);

        if (cmd == CH_CMD_BEGIN) {
            if (plen >= 2u) {
                img_len = (uint16_t)(payload[0] | ((uint16_t)payload[1] << 8));
                got = 0u;
                crc = 0xFFFFu;
                expect_chunk = 0u;
                iap_err = 0u;
                led(0u, 0u, 200u);               /* 蓝 = BEGIN 收到 */
            } else {
                led(200u, 0u, 0u);
            }
        } else if (cmd == CH_CMD_DATA) {
            /* ★ 2026-12-29：**链上按 `CH_CHUNK`(64 B) 分块、节点攒满一页（`CH_PAGE`）才写**
             *   V003：1 块 = 1 页（和以前完全一样 ✓）｜V006：4 块 = 256 B 一页 ✓
             *   （帧的 LEN 是 1 字节 ⇒ 一帧装不下 256 B，所以分块这一层必须有）*/
            if (plen == CH_MAX_PAYLOAD && payload[0] == (uint8_t)expect_chunk) {
                uint32_t slot = (uint32_t)expect_chunk % CH_CHUNKS_PER_PAGE;
                uint32_t i;

                for (i = 0u; i < CH_CHUNK; i++) {
                    pagebuf[slot * CH_CHUNK + i] = payload[1u + i];
                }
                crc = crc16_bytes(crc, &payload[1], CH_CHUNK);
                got = (uint16_t)(got + CH_CHUNK);
                expect_chunk++;
                if (slot + 1u == CH_CHUNKS_PER_PAGE) {     /* 这一页攒满了 ⇒ 擦写 */
                    uint32_t addr = APP_BASE
                                  + (uint32_t)(expect_chunk / CH_CHUNKS_PER_PAGE - 1u) * CH_PAGE;
                    led(120u, 0u, 120u);         /* 紫 = 开始写这一页 */
                    if (flash_write_page(addr)) {
                        led(0u, 200u, 0u);       /* 绿闪 = 这一页写完（留 12 ms 看得见）*/
                        delay_ms(12u);
                        led(0u, 0u, 200u);
                    } else {
                        iap_err = 1u;            /* 这一页读回不过 ⇒ END 时不许写 META */
                        led(200u, 0u, 0u);       /* 红 = 读回校验不过 */
                    }
                }
            }
        } else if (cmd == CH_CMD_END) {
            if (plen >= 2u) {
                uint16_t want = (uint16_t)(payload[0] | ((uint16_t)payload[1] << 8));
                if (want == crc && got == img_len && got != 0u && iap_err == 0u) {
                    if (write_meta(got, crc)) {
                        /* ★ 2026-12-17 晚：不再立刻跳 —— 先等主控**回读**（QUERY/REPORT）
                         *   确认；确认到 ⇒ 跳 app（洋红）；没人确认 ⇒ 红、停住 ✓ */
                        led(255u, 120u, 0u);     /* 橙 = IAP 成了（等主控来问）*/
                        iap_ok = 1u;
                        ok_at = SYSTICK_CNTL;
                    } else {
                        led(200u, 0u, 0u);
                    }
                } else {
                    led(200u, 0u, 0u);           /* 红 = CRC/长度不对 */
                }
            }
        } else if (cmd == CH_CMD_QUERY) {
            /* 回读：被点名的（且这次成功）在反向时隙应答；其余人只做「低脉冲接力」✓ */
            if (plen >= 1u) {
                uint8_t mine = (iap_ok != 0u && payload[0] == my_index) ? 1u : 0u;
                reverse_slot(payload[0], rx_pin, mine);
            }
            led_band_show(cm_last_v);        /* 别停在白（IAP 阶段色用完回读数色 ✓）*/
        } else if (cmd == CH_CMD_REPORT) {
            /* 主控汇总的应答位图：我的位是 1 ⇒ 它确实收到我的应答 ⇒ 跳 app（洋红）*/
            if (plen >= 1u && iap_ok != 0u) {
                if (my_index < 8u && ((payload[0] >> my_index) & 1u) != 0u) {
                    *(volatile uint32_t *)CH_FRESH_ADDR = CH_FRESH_MAGIC;
                    jump_to_app();
                } else {
                    iap_ok = 0u;
                    led(200u, 0u, 0u);       /* 红 = 主控**没**收到我的应答（停住）*/
                }
            } else {
                led_band_show(cm_last_v);
            }
        } else {
            led_band_show(cm_last_v);        /* 不认识的 cmd：别把灯留在「收到帧」的白 ✓ */
        }
    }
}
