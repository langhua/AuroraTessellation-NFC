/*
 * pixel-min-bringup —— 像素板「台架第 ③ 步」最小固件（仪器版 v2，2026-11-26）
 *
 * 做什么（三件，不多做）：
 *   ① 上电自检：板载 WS2812B（`LED2`，数据在 `PC6`）**红 → 绿 → 蓝** 各 150 ms，
 *      然后灭 150 ms；ADC 初始化完再**紫闪一次**
 *      ⇒ 证明「MCU 活着 + 位时序对 + 这颗灯能点亮 + ADC 配置跑完」✓
 *      ★ 停在哪个颜色，就说明卡在它之后那一段 ⇒ 一眼定位 ✓
 *      ★ 第一帧**不用白**：白与「卡住残留的白」肉眼分不开 ✗
 *   ② 采 `PD6`（= A6 = ADC_IN6）上的**包络**：`PD5` 开漏放电 → 释放 → 等 3τ → 16 次过采样
 *      ⇒ 得到 12-bit（0…4092）原始码（`rc_read12()`，见 `rc.c`）
 *   ③ 把「**高出零点**的包络」显示在灯上：颜色 = 档位、亮度 = 档内大小
 *      ⇒ 不接任何仪器就能看出「有没有 13.56 MHz 场 / 随距离怎么变」✓
 *
 * ★★ 2026-11-26 为什么重写采样与判据（用五台仪器把台架做稳）
 *   ① **手机 NFC 是脉冲场**（找卡时约每 0.3–1 s 打一串，每串几十 ms）✗
 *      旧固件 0.5 s 才采一次 3 ms ⇒ 采到的相位是随机的 ⇒ 灯忽有忽无 ✗
 *      ⇒ 现在**连续采 ≈122 Hz**（实测 8.23 ms/次），再用**滑动窗口最大值**（256 点 ≈ **2.11 s**）把一串串脉冲连成稳定读数 ✓
 *   ② 旧固件的零点用「上电 16 次平均」⇒ 节点慢漂（分钟级）之后零点就成了历史值 ✗
 *      ⇒ 现在零点用**最小值跟踪**：往下**快**（每采样靠 1/4，τ ≈ 22 ms）、
 *        往上**慢**（每 256 次靠 1/16，τ ≈ 22 s；进档期间冻结 ✓）
 *   ③ 旧固件要接 UART 才能看数字，但本板 UART 没引到可探的地方 ✗
 *      ⇒ 现在用**已有的 LED 数据线**做数字遥测：每次刷新先发 3 帧遥测、最后发显示帧，
 *        再锁存 ⇒ **灯只显示最后一帧**（遥测一帧 24 位 ≈ 40 µs，人眼看不见 ✓），
 *        逻辑分析仪把整串帧解出来就是**精确的 12-bit 读数** ✓（协议见 README §2f）
 *
 * 档位（按「高出零点」的电压，Vref = VDD = 5.00 V）：
 *   < 500 mV          暖白（无信号）  ← 进档门限 500，退回门限 400（滞回 100）
 *   500 – 800   mV    蓝
 *   800 – 1500  mV    青
 *   1500 – 2500 mV    绿
 *   2500 – 3500 mV    橙
 *   ≥ 3500      mV    红（**可能过压**，见 `data-acquisition.md` §6 的钳位缺口）
 * 亮度 = 40 + 215×(mv/2500) ⇒ 最暗也有 16%（看得见），2500 mV 以上满亮度。
 *
 * 不做（故意留到下一步）：链上收发（`bus-protocol.md`）、IAP、PCB 量产标定。
 *
 * 时钟：**不配 PLL**，就用复位默认（HSI 24 MHz） ⇒ ADC 时钟 = PCLK2/2 = 12 MHz ✓
 */
#include "regs.h"
#include "ws2812.h"
#include "rc.h"

/* ───────────────────────── 判据（仪器版） ─────────────────────────
 * ★ 门限按「**滑动窗口峰值**高出零点的 mV」算，不是单次采样值 ✓
 *   窗口峰值会把噪声的**峰**也举起来 ⇒ 进档门限留足（500 mV），不然安静时也会闪蓝 ✗
 *   `RELEASE_MV` = 400：滞回 100 mV ⇒ 读数在门限附近抖不会来回翻色 ✓
 *   （★ 不用 200 mV 滞回：那样"从 520 掉到 350 并稳定住"会一直显示档位 ✗）
 */
#define NOISE_MV       500u     /* 进档门限 */
#define RELEASE_MV     400u     /* 退回暖白门限 */
#define ENTER_N          8u     /* 连续 8 次 ≈ 66 ms ⇒ 进档 */
#define EXIT_N          24u     /* 连续 24 次 ≈ 0.20 s ⇒ 退档
                                 * ★ 2026-12-14：原来是 80（≈0.66 s @121.5 Hz），但实测采样是
                                 *   8.23 ms/次（不是设计时按 180 Hz 算的 5.5 ms）⇒ 窗口 256 点 = 2.11 s，
                                 *   拿走→暖白 = 2.11 + 0.66 = 2.77 s > G5 的 ≤2.5 s ✗
                                 *   ⇒ 改 24 次（0.20 s）⇒ 总 2.31 s ✓（窗口峰值已把噪声抹平，0.2 s 去抖足够）*/

#define BAND_HYST_MV   100u     /* 档位滞回：跨过边界再多 100 mV 才换色 ✓ */

/* ★★ 2026-11-26 第二次改：峰值保持改成**滑动窗口最大值**（不是漏电保持 ✗）
 *   理由（模拟过 ✓）：手机 NFC 的轮询周期可到 1 s（1 Hz）⇒ 漏电保持要 τ≈5 s 才能把
 *   「一串一串」抹平，而 τ=5 s 又会让「拿走手机」后读数挂住 10 s ✗。
 *   滑动窗口 `WIN_N = 256`（≈2.11 s @122 Hz，实测）正好覆盖 1 Hz 轮询：
 *     · 场在：窗口里**总有**一串完整的峰值 ⇒ 读数稳定（模拟 0.5/1.0 Hz 均为 0 次换档 ✓）
 *     · 场走：窗口滚过去以后**整窗都低于门限** ⇒ `EXIT_N` 再确认 0.44 s ⇒ 约 1.8 s 回暖白 ✓
 *   ★ 代价：RAM 512 B（CH32V003 有 2 KB ✓）；CPU 每采样多做 256 次比较（≈0.6% ✓）。
 */
#define WIN_N          256u     /* 必须 2 的幂（用 & 取模）✓ */
#define WIN_MASK      (WIN_N - 1u)

#define BASE_DN_SHIFT    2u     /* 零点往下跟：τ ≈ 4 次 ≈ 22 ms ✓ */
#define BASE_UP_EVERY  256u     /* 往上跟：每 256 次（≈2.11 s）走一步 ✓ */
#define BASE_UP_SHIFT    4u     /* 每步靠 1/16 ⇒ τ ≈ 256×16 次 ≈ 22 s ✓ */

#define DISPLAY_EVERY   10u     /* 每 10 次采样刷一次灯 ⇒ ≈12.2 Hz（实测） ✓ */
#define CAL_N          180u     /* 零点标定 ≈ 1 s（同时做紫色呼吸）✓ */
#define SAT_CODE      4090u     /* 12-bit 满量程 ⇒ 视为饱和/过压 ✓ */

/* 档位边界（mV）：0=<800 蓝｜1=800–1500 青｜2=1500–2500 绿｜3=2500–3500 橙｜4=≥3500 红 */
static const uint16_t BAND_MV[4] = { 800u, 1500u, 2500u, 3500u };

/* 滑动窗口：最近 256 个 12-bit 原始码（≈2.11 s @122 Hz，实测）⇒ 取最大值
 * ★ 放文件作用域（不是栈上）：512 B 放 `.bss`，栈只留给调用链 ✓ */
static uint16_t win[WIN_N];

typedef struct {
    uint8_t r, g, b;
} rgb_t;

/* 「活着但没信号」的**暖白**：R>G>B ⇒ 一看就是暖白，不会和「蓝档」混 ✓ */
#define ALIVE_R 52u
#define ALIVE_G 40u
#define ALIVE_B 24u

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

/* 档位滞回：跨上界 +100 mV 才升档，跌破下界 −100 mV 才降档 ✓ */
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

/* ───────────── 遥测 ＋ 显示（**遥测帧在前、显示帧最后**）─────────────
 * WS2812 的移位寄存器只有 24 位 => 连送 N 帧再锁存，灯显示**最后一帧** ✓
 * 协议（逻辑分析仪按 G->R->B 解出来就是这三个字节）：
 *   T0: R=0xA5  G=exc>>4    B=((exc&0xF)<<4) | (band<<1) | hot
 *   T1: R=0xA6  G=base>>4   B=((base&0xF)<<4)
 *   T2: R=0xA7  G=raw>>4    B=((raw&0xF)<<4)
 *   DISP: 实际颜色（人眼看到的）
 * ★ 三帧合起来是**精确的 12-bit 码**（不是 16 mV 量化值）✓
 * ★ 标记用 **0xA5 -> 0xA6 -> 0xA7** 这一串，避免与普通显示帧的 R 偶然相同 ✗
 * ★★★ 2026-12-14 实测修正：**"连送 N 帧只锁存一次"这个假设不成立** ✗
 *   逻辑分析仪实测帧间隔只有 53–56 µs，而这颗 WS2812B 的复位门限 **> 280 µs**
 *   ⇒ 4 帧被当成一串连续数据，唯一的像素只吃下**第一帧**（`R=0xA5`）⇒
 *   灯上显示的颜色一直是**遥测标记色**（无场 = 刺眼纯红 (165,0,0)；
 *   2 cm = 带紫的白 (165,56,179)），真正的 DISP 帧**一次也没上过灯** ✗
 *   ⇒ 修法：**每帧之间插 350 µs 低电平**，让每帧独立锁存 ⇒ 最后锁存的是 DISP ✓
 *   代价：4 × 0.35 ms ≈ 1.4 ms / 82 ms ≈ **1.7%**（其中"闪一下标记色"的占空仅 ≈1.3%，
 *        人眼看不出来 ✓，而且逻辑分析仪照样能解四帧——它的分组靠位宽、不靠帧间隔 ✓）
 */
#define FRAME_GAP_US 350u   /* > WS2812B 的 280 µs 复位门限，留 25% 余量 ✓ */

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

/* 安静时的显示：暖白常亮（不闪、不灭 ⇒ 不会看漏 ✓）*/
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

    /* ① 上电自检：**红 → 绿 → 蓝**，各 150 ms（顺带验 GRB 色序）
     * ★ 第一帧**故意不用白**（2026-11-07 ✓）：白自检帧与「程序卡住时残留在灯上的白」
     *   在肉眼上分不开 ✗ ⇒ 会被误判成「没在跑」。用红/绿/蓝分段，停在哪一段一目了然 ✓
     *   而且每次上电都从红开始 ⇒ 若看到「红→绿→蓝 又回到红」= 芯片在**反复复位** ✓ */
    ws_rgb(160, 0, 0);
    delay_ms(150);
    ws_rgb(0, 160, 0);
    delay_ms(150);
    ws_rgb(0, 0, 160);
    delay_ms(150);
    ws_rgb(0, 0, 0);
    delay_ms(150);

    /* ② RC 节点 ＋ ADC 初始化（内部等待都已带上限，见 rc.c） */
    rc_init();

    /* ③ **紫闪一次 = ADC 也初始化完了**（没看到这一闪 ⇒ 卡在 ADC 那一段）*/
    ws_rgb(120, 0, 120);
    delay_ms(120);

    /* ④ **零点标定 ≈1 s**（此刻应无场 ✓）：
     *   用**最小值跟踪**而不是平均 ⇒ 标定期间即使有脉冲场，峰值也不会被当成零点 ✓
     *   灯做一次紫色呼吸（暗 → 亮 → 暗）⇒ 一眼看出"正在标定"，不是"卡住了" ✓
     */
    uint16_t base = rc_read12();
    for (uint16_t i = 0; i < CAL_N; i++) {
        uint16_t s = rc_read12();

        /* 标定只有 ~1 s：只需要**往下快跟**（上漂 3 mV/s 在这一秒里只有 3 mV ✓）。
         * ★ 不要在这里写「每采样 +1 码」那种向上跟 —— 那是 222 mV/s，会把弱场吃掉 ✗ */
        if (s < base) {
            uint16_t diff = (uint16_t)(base - s);
            base = (uint16_t)(base - (uint16_t)((diff + 3u) >> BASE_DN_SHIFT));
        }

        if ((i % 9u) == 0u) {
            uint16_t half = CAL_N / 2u;                       /* 90 */
            uint16_t k    = (i <= half) ? i : (uint16_t)(CAL_N - i);
            uint8_t  c    = (uint8_t)((120u * k) / half);     /* 0 → 120 → 0 */
            ws_rgb(c, 0, c);
        }
    }

    /* 标定完把窗口填满零点 ⇒ 上电后第一秒不会把窗口里的 0 当成"峰值"✓ */
    for (uint16_t i = 0; i < WIN_N; i++) {
        win[i] = base;
    }
    uint8_t widx = 0u;

    /* ⑤ 常亮暖白 = 活着、在循环里等读数 */
    {
        rgb_t d = alive_disp();
        ws_rgb(d.r, d.g, d.b);
    }

    uint8_t  hot    = 0u;   /* 0 = 暖白（无信号）／1 = 信号档 */
    uint8_t  band   = 0u;
    uint8_t  n_hi   = 0u;
    uint8_t  n_lo   = 0u;
    uint8_t  tick   = 0u;
    uint16_t base_tick = 0u;   /* 零点向上跟踪的慢计数（每 256 次 ≈2.11 s 一步）✓ */

    for (;;) {
        uint16_t s = rc_read12();

        /* ── 零点：只在**没进档**时跟（往下快 / 往上慢），进档期间冻结 ✓ ── */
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

        /* ── 滑动窗口最大值（≈2.11 s）：脉冲场被连成稳定读数 ✓
         *   窗口里只要还有**一串**完整的场，读数就不掉；
         *   场走以后窗口滚干净，`EXIT_N` 再确认 0.44 s ⇒ 约 1.8 s 回暖白 ✓ */
        win[widx] = s;
        widx = (uint8_t)((widx + 1u) & WIN_MASK);

        uint16_t peak = 0u;
        for (uint16_t i = 0; i < WIN_N; i++) {
            if (win[i] > peak) {
                peak = win[i];
            }
        }

        uint16_t exc     = (peak > base) ? (uint16_t)(peak - base) : 0u;
        uint32_t mv      = rc_code_to_mv(exc);

        /* ── 进档 / 退档（连续确认 ＋ 滞回）── */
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

        /* ── 显示（≈12.2 Hz，实测）＋ 数字遥测 ── */
        if (++tick >= DISPLAY_EVERY) {
            tick = 0u;

            rgb_t d;
            if (!hot) {
                d = alive_disp();
            } else {
                rgb_t c  = band_color(band);
                uint8_t lv = level_of(mv);
                d.r = scale8(c.r, lv);
                d.g = scale8(c.g, lv);
                d.b = scale8(c.b, lv);
            }
            /* ★ 窗口峰值饱和（≥4090 码 ≈ 4.99 V）时强制按红档显示；
             *   遥测 T0 的 `exc` 也会接近满量程（4092）✓ */
            if (peak >= SAT_CODE && hot) {
                d.r = 255u;
                d.g = 0u;
                d.b = 0u;
            }
            emit(hot, band, exc, base, s, d);
        }
    }
}