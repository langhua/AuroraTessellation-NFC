/*
 * pixel-min-bringup —— 「两段式」启动（2026-12-18 用户定 ✓）
 *
 * 为什么：无源（能量采集）与有源（5 V 供电）要的行为正好相反 ——
 *   · 无源：只有 ~10 mW（手机 1.5 cm 峰值 3.3 V ／ RC522 常载波 2.7 V），
 *           `C3 = 10 µF` 在 2.7 V 只存 36 µJ ⇒ **只能闪一下**（跑不了 ADC 循环）
 *   · 有源：5 V ⇒ 照旧跑「自检 → 零点标定 → 123 Hz ADC 循环」（= `main.c` 那版）
 * 一版固件伺候两边 ⇒ 开机先量 VDD，再分岔：
 *
 *   段 1（无源，VDD < ~4 V）：采一次 RC → 按档闪一下（5 ms）→ 关灯 → 等 200 ms；
 *                             期间一读到 VDD ≥ ~4 V（插上 5 V 了）⇒ 立刻转段 2
 *   段 2（有源，VDD ≥ ~4 V）：= `main.c` 全流程
 *
 * ★ 分段判据 = **VDD**（不是"延时能不能撑住"—— RC522 常载波下 MCU 能一直在 2.76 V 上跑 ✗）
 *   读 ADC **ch8 = Vrefint**（内部 ≈1.2 V）：码 ∝ 1.2 / VDD
 *     VDD 5.0 V ⇒ ≈246 ｜ 4.5 V ⇒ ≈273 ｜ 3.3 V ⇒ ≈372 ｜ 2.7 V ⇒ ≈455
 *   ⇒ **码 < 300 ⇒ VDD ≳ 4 V ⇒ 有源**；否则 ⇒ 无源
 *     （Vrefint 实际值 ±20% 也不影响：两个区间的码不重叠 ✓ 见 §注释）
 *   ⚠ ch8 的采样时间在 `SAMPTR2` 的 bits 24..26（`SAMPTR2` 管 ch0..9；ch6 在 bits 18..20）
 *
 * ★ 段 1 用的还是 `main.c` 那张档位表（`rc_code_to_mv` 按 Vref = 5 V 算），可无源时
 *   VDD 只有 2.7–3.3 V ⇒ **显示偏低 ≈1 档**（只是个"有场/多强"的指示，别当数值读 ✓）
 * ★ 段 1 不做零点 / 滑动窗口 / 迟滞：就一次采样 + 亮 5 ms（省电是本段唯一目的 ✓）
 * ★ 段 1 平均负载 ≈ 1.5 mA（MCU）+ 9 mA×5 ms/200 ms ≈ 0.23 mA（灯）
 *   ⇒ 让 `C3` 有机会比"打嗝态"的 2.76 V 充得更高 —— 能不能到 3.3 V（WS2812B 门限）只能实测。
 *
 * 时钟：同 `main.c` —— 不配 PLL（HSI 24 MHz ⇒ ADC 时钟 12 MHz）。
 */
#include "regs.h"
#include "ws2812.h"
#include "rc.h"

/* ───────────── 分段判据（VDD，通过 ADC ch8 = Vrefint）───────────── */
#define VDD_ACTIVE_CODE   300u   /* ch8 的 10-bit 码 < 它 ⇒ VDD ≳ 4 V ⇒ 有源 */
#define VREF_CH            8u   /* ch8 = Vrefint（≈1.2 V，SDK: ADC_Channel_Vrefint）*/
#define RC_CH              6u   /* ch6 = PD6 = A6（`rc.c` 用的那个）*/

/* ───────────── 判据（与 main.c 同一套）───────────── */
#define NOISE_MV       500u
#define RELEASE_MV     400u
#define ENTER_N          8u
#define EXIT_N          24u
#define BAND_HYST_MV   100u

#define WIN_N          256u
#define WIN_MASK      (WIN_N - 1u)

#define BASE_DN_SHIFT    2u
#define BASE_UP_EVERY  256u
#define BASE_UP_SHIFT    4u

#define DISPLAY_EVERY   10u
#define CAL_N          180u
#define SAT_CODE      4090u

static const uint16_t BAND_MV[4] = { 800u, 1500u, 2500u, 3500u };
static uint16_t win[WIN_N];

typedef struct {
    uint8_t r, g, b;
} rgb_t;

#define ALIVE_R 52u
#define ALIVE_G 40u
#define ALIVE_B 24u

/* 段 1 的两个时间（唯一目的：省电）*/
#define PASSIVE_LED_MS     5u    /* 闪 5 ms（看得见）*/
#define PASSIVE_WAIT_MS  200u    /* 之后关灯等 200 ms（每 10 ms 查一次 VDD）*/

/* ───────────────────────── 读数 → 灯 ───────────────────────── */
static rgb_t band_color(uint8_t band)
{
    rgb_t c;
    switch (band) {
    case 0u:  c.r =   0; c.g =   0; c.b = 255; break;   /* 蓝：弱 */
    case 1u:  c.r =   0; c.g = 200; c.b = 255; break;   /* 青：中弱 */
    case 2u:  c.r =   0; c.g = 255; c.b =   0; break;   /* 绿：中 */
    case 3u:  c.r = 255; c.g = 120; c.b =   0; break;   /* 橙：强 */
    default:  c.r = 255; c.g =   0; c.b =   0; break;   /* 红：很强 */
    }
    return c;
}

static uint8_t level_of(uint32_t mv)
{
    uint32_t lv = 40u + (mv * 215u) / 2500u;
    if (lv > 255u) {
        lv = 255u;
    }
    return (uint8_t)lv;
}

static uint8_t scale8(uint8_t c, uint8_t lv)
{
    return (uint8_t)(((uint16_t)c * lv) >> 8);
}

static uint8_t band_of(uint32_t mv)
{
    uint8_t b = 0u;
    while (b < 4u && mv >= BAND_MV[b]) {
        b++;
    }
    return b;
}

static uint8_t band_hyst(uint8_t b, uint32_t mv)
{
    for (;;) {
        uint32_t lo = (b == 0u) ? 0u : BAND_MV[b - 1u];
        uint32_t hi = (b >= 4u) ? 0xFFFFFFFFu : BAND_MV[b];

        if (b < 4u && mv >= hi + BAND_HYST_MV) {
            b++;
            continue;
        }
        if (b > 0u && mv + BAND_HYST_MV < lo) {
            b--;
            continue;
        }
        break;
    }
    return b;
}

/* ───────────── 读 VDD（ADC ch8 = Vrefint）─────────────
 * `rc_init()` 已经把 ADC 使能 + 校准好了（那时通道是 ch6）⇒ 这里只换通道。
 * ★ 换算（10-bit，Vref = VDD）：码 = 1.2 V / VDD × 1024
 *     VDD 5.0 V ⇒ 246 ｜ 4.5 V ⇒ 273 ｜ 4.0 V ⇒ 307 ｜ 3.3 V ⇒ 372 ｜ 2.7 V ⇒ 455
 *   ⇒ 阈值 300 落在 4.5 V 与 3.3 V 之间，两边各有 ≥ 20% 余量 ✓
 */
static uint16_t adc_code10(void)
{
    ADC1_CTLR2 |= ADC_CTLR2_SWSTART;
    for (uint32_t t = 0; t < 200u; t++) {
        if (ADC1_STATR & ADC_STATR_EOC) {
            break;
        }
    }
    return (uint16_t)(ADC1_RDATAR & 0x03FFu);
}

static uint16_t vref_code(void)
{
    /* ch8 的采样时间在 SAMPTR2 的 bits 24..26（ch6 在 18..20）⇒ 也给最长 241 周期 */
    ADC1_SAMPTR2 = (ADC1_SAMPTR2 & ~(7u << 24)) | (ADC_SMPT_241CYCLES << 24);
    ADC1_RSQR3   = VREF_CH;
    (void)adc_code10();                 /* 换通道后的第一读丢掉 */
    uint16_t c = adc_code10();
    ADC1_RSQR3   = RC_CH;               /* 换回 PD6 (A6)，别把 `rc_read12()` 弄错 */
    return c;
}

static int vdd_active(void)
{
    return vref_code() < VDD_ACTIVE_CODE;
}

/* ───────────────────── 段 1：无源（省电的闪）───────────────────── */
static void passive_loop(void)
{
    for (;;) {
        uint16_t s  = rc_read12();
        uint32_t mv = rc_code_to_mv(s);

        if (mv < NOISE_MV) {
            ws_rgb(ALIVE_R, ALIVE_G, ALIVE_B);      /* 暖白：场很弱 / 没有 */
        } else {
            rgb_t   c  = band_color(band_of(mv));
            uint8_t lv = level_of(mv);
            ws_rgb(scale8(c.r, lv), scale8(c.g, lv), scale8(c.b, lv));
        }
        delay_ms(PASSIVE_LED_MS);
        ws_rgb(0, 0, 0);                            /* 关灯：这一段最重要的事就是省电 */

        for (uint8_t i = 0; i < (uint8_t)(PASSIVE_WAIT_MS / 10u); i++) {
            delay_ms(10);
            if (vdd_active()) {
                return;                             /* 插上 5 V ⇒ 交给段 2 */
            }
        }
    }
}

/* ───────────── 遥测 ＋ 显示（与 main.c 完全相同）───────────── */
#define FRAME_GAP_US 350u

static void emit(uint8_t hot, uint8_t band, uint16_t exc,
                 uint16_t base, uint16_t raw, rgb_t disp)
{
    uint8_t flags = (uint8_t)((hot ? 1u : 0u) | (band << 1));

    ws_rgb_raw(0xA5u, (uint8_t)(exc >> 4), (uint8_t)(((exc & 0x0Fu) << 4) | flags));
    delay_us(FRAME_GAP_US);
    ws_rgb_raw(0xA6u, (uint8_t)(base >> 4), (uint8_t)((base & 0x0Fu) << 4));
    delay_us(FRAME_GAP_US);
    ws_rgb_raw(0xA7u, (uint8_t)(raw >> 4), (uint8_t)((raw & 0x0Fu) << 4));
    delay_us(FRAME_GAP_US);
    ws_rgb_raw(disp.r, disp.g, disp.b);
    ws_latch();
}

static rgb_t alive_disp(void)
{
    rgb_t c;
    c.r = ALIVE_R;
    c.g = ALIVE_G;
    c.b = ALIVE_B;
    return c;
}

/* ───────────────────────── main ───────────────────────── */
int main(void)
{
    ws_init();
    rc_init();                          /* ADC 就绪（通道 6）⇒ 下面才能读 ch8 判 VDD */

    /* ── 段 0：分岔（VDD）── */
    if (!vdd_active()) {
        passive_loop();                 /* 回来 = 读到了 VDD ≥ ~4 V（有源）*/
    }

    /* ── 段 2：有源 = `main.c` 那版（自检 → 标定 → 循环）── */
    ws_rgb(160, 0, 0);
    delay_ms(150);
    ws_rgb(0, 160, 0);
    delay_ms(150);
    ws_rgb(0, 0, 160);
    delay_ms(150);
    ws_rgb(0, 0, 0);
    delay_ms(150);

    /* ③ **紫闪一次 = ADC 也初始化完了** */
    ws_rgb(120, 0, 120);
    delay_ms(120);

    /* ④ 零点标定 ≈1 s（此刻应无场 ✓）*/
    uint16_t base = rc_read12();
    for (uint16_t i = 0; i < CAL_N; i++) {
        uint16_t s = rc_read12();

        if (s < base) {
            uint16_t diff = (uint16_t)(base - s);
            base = (uint16_t)(base - (uint16_t)((diff + 3u) >> BASE_DN_SHIFT));
        }

        if ((i % 9u) == 0u) {
            uint16_t half = CAL_N / 2u;
            uint16_t k    = (i <= half) ? i : (uint16_t)(CAL_N - i);
            uint8_t  c    = (uint8_t)((120u * k) / half);
            ws_rgb(c, 0, c);
        }
    }

    for (uint16_t i = 0; i < WIN_N; i++) {
        win[i] = base;
    }
    uint8_t widx = 0u;

    {
        rgb_t d = alive_disp();
        ws_rgb(d.r, d.g, d.b);
    }

    uint8_t  hot    = 0u;
    uint8_t  band   = 0u;
    uint8_t  n_hi   = 0u;
    uint8_t  n_lo   = 0u;
    uint8_t  tick   = 0u;
    uint16_t base_tick = 0u;

    for (;;) {
        uint16_t s = rc_read12();

        if (!hot) {
            if (s < base) {
                uint16_t diff = (uint16_t)(base - s);
                base = (uint16_t)(base - (uint16_t)((diff + 3u) >> BASE_DN_SHIFT));
            } else if (++base_tick >= BASE_UP_EVERY) {
                base_tick = 0u;
                uint16_t diff = (uint16_t)(s - base);
                base = (uint16_t)(base + (uint16_t)((diff + 8u) >> BASE_UP_SHIFT));
            }
        }

        win[widx] = s;
        widx = (uint8_t)((widx + 1u) & WIN_MASK);

        uint16_t peak = 0u;
        for (uint16_t i = 0; i < WIN_N; i++) {
            if (win[i] > peak) {
                peak = win[i];
            }
        }

        uint16_t exc = (peak > base) ? (uint16_t)(peak - base) : 0u;
        uint32_t mv  = rc_code_to_mv(exc);

        if (!hot) {
            if (mv >= NOISE_MV) {
                if (++n_hi >= ENTER_N) {
                    hot = 1u;
                    n_lo = 0u;
                    band = band_of(mv);
                }
            } else {
                n_hi = 0u;
            }
        } else {
            if (mv < RELEASE_MV) {
                if (++n_lo >= EXIT_N) {
                    hot = 0u;
                    n_hi = 0u;
                    band = 0u;
                }
            } else {
                n_lo = 0u;
            }
        }
        if (hot) {
            band = band_hyst(band, mv);
        }

        if (++tick >= DISPLAY_EVERY) {
            tick = 0u;

            rgb_t d;
            if (!hot) {
                d = alive_disp();
            } else {
                rgb_t   c  = band_color(band);
                uint8_t lv = level_of(mv);
                d.r = scale8(c.r, lv);
                d.g = scale8(c.g, lv);
                d.b = scale8(c.b, lv);
            }
            if (peak >= SAT_CODE && hot) {
                d.r = 255u;
                d.g = 0u;
                d.b = 0u;
            }
            emit(hot, band, exc, base, s, d);
        }
    }
}
