/*
 * main.c —— 主板主控 U2（CH32V203C8T6）固件
 *
 * ① 点亮 1.9″ 屏（SPI1）＋ ② **USB-CDC 上报 64 个读数**（2026-12-20 加 ✓，用户选「先做 CDC」）。
 * 数据这一版还是**假的**（8×8 的热力图模板），真读数要等 `USART1 ↔ U1` 那一版（README §6）。
 *
 * 屏上判据：上电 ~0.5 s 后屏亮：黑底、中间 8×8 彩块 —— **中央 4×4 红 → 橙 → 绿 → 青 → 四角蓝**，
 * 标题带上一颗小白点 1 Hz 闪（竖屏坐标的左上 ⇒ 屏横着放时它在右上 ✓ 2026-12-20 用户实拍确认）。
 * ★ 这不是 6 档全用上：`band = 5 − d2/20`，d2 最大 98 ⇒ 5 − 4 = **1（蓝）**，**黑（档 0）画不出来**
 *   （实拍就是四角蓝 ✓，别再照文档写"四角黑" ✗）。
 *
 * USB 判据：电脑上多出一个 COM 口，每 0.5 s 来 **64 字节**（8×8，值 0…255，行优先）。
 */
#include "regs.h"
#include "st7789.h"
#include "usb_cdc.h"

#define BG          0x0000u          /* 黑 */
#define HDR_BG      0x18E3u          /* 深灰（170×320 上沿那条标题带）*/

uint32_t g_sysclk_hz = 8000000u;         /* 复位后 HSI 8 MHz；`clk_init_144()` 改成 144 MHz */

/* 5 档（照节点那颗 1010 灯的分档：没场 → 强）*/
static const uint16_t BAND[6] = {
    RGB565(0x00, 0x00, 0x00),        /* 0 黑：没场 */
    RGB565(0x00, 0x00, 0xFF),        /* 1 蓝 */
    RGB565(0x00, 0xFF, 0xFF),        /* 2 青 */
    RGB565(0x00, 0xFF, 0x00),        /* 3 绿 */
    RGB565(0xFF, 0x80, 0x00),        /* 4 橙 */
    RGB565(0xFF, 0x00, 0x00),        /* 5 红：最强 */
};

#define GRID_X      5
#define GRID_Y      34
#define CELL_W      20               /* 8 × 20 = 160，左右各留 5 */
#define CELL_H      34               /* 8 × 34 = 272，下面还剩 14 */
#define GAP         1                /* 格子之间留 1 px 黑缝 */

/* 8×8 里的某一格属于哪一档（0…5）—— 屏上的颜色和 USB 报出去的数是同一个值 ✓ */
static int band_of(int r, int c)
{
    int dr = 2 * r - 7;
    int dc = 2 * c - 7;
    int d2 = dr * dr + dc * dc;                          /* 2（中心）… 98（角）*/
    int band = 5 - d2 / 20;

    return (band < 0) ? 0 : band;
}

static void draw_frame(void)
{
    int r, c;

    lcd_fill(BG);
    lcd_fill_rect(0, 0, LCD_W, 24, HDR_BG);              /* 标题带（先不写字，见 README 下一步）*/

    for (r = 0; r < 8; r++) {
        for (c = 0; c < 8; c++) {
            lcd_fill_rect(GRID_X + c * CELL_W, GRID_Y + r * CELL_H,
                          CELL_W - GAP, CELL_H - GAP, BAND[band_of(r, c)]);
        }
    }
}

/* 64 字节上报帧：行优先，一字节一格；这一版 = 档位 × 51（0 / 51 / 102 / 153 / 204 / 255）*/
static void build_frame(uint8_t *out)
{
    int r, c;

    for (r = 0; r < 8; r++) {
        for (c = 0; c < 8; c++) {
            out[r * 8 + c] = (uint8_t)(band_of(r, c) * 51);
        }
    }
}

/* ★ USB 状态方块（标题带右边那一颗，颜色就看这一段）—— 屏是唯一"不用电脑也能看"的诊断口 ✓
 *   红 = HSE/PLL 没起来（USB 不可能工作）
 *   黄 = PLL 好了，但一次总线复位都没收到 ⇒ 主机根本没看见设备（上拉/USB 线/供电）
 *   青 = 收到总线复位了，但一直没 SET_CONFIGURATION ⇒ 枚举卡在 EP0
 *   绿 = 枚举成功 ⇒ 电脑上应当有 COM 口
 */
static uint16_t usb_state_color(int clk_ok)
{
    if (!clk_ok) {
        return RGB565(0xFF, 0x00, 0x00);
    }
    if (usb_reset_cnt == 0u) {
        return RGB565(0xFF, 0xFF, 0x00);
    }
    if (!usb_cdc_ready()) {
        return RGB565(0x00, 0xFF, 0xFF);
    }
    return RGB565(0x00, 0xFF, 0x00);
}

/* ★ 底部 8 颗诊断灯（亮 = 1 / 暗 = 0），从左到右：
 *   ① `UDEV_CTRL.DP_PIN`（D+ 电平） ② `UDEV_CTRL.DM_PIN`（D- 电平）
 *   3 `MIS_ST.UMS_DEV_ATTACH` 4 `MIS_ST.UMS_BUS_RESET`
 *   5 `EXTEN_CTR.EXTEN_USBD_PU_EN`（上拉那一位真的写进去了吗；**第 5 颗亮 = 这版有 EXTEN 修复**）
 *   ⑥⑦⑧ = **收到并处理过的 SETUP 包个数**（3 位，>7 记满 7）
 *          枚举一轮 Windows 会发十几个 ⇒ 停在 7 且一直不变 = 卡在某条请求上
 */
static void draw_lamps(void)
{
    uint8_t udev = USBFS->UDEV_CTRL;
    uint8_t mis  = USBFS->MIS_ST;
    uint32_t n;
    int bits[8];
    int i;

    bits[0] = (udev & 0x20u) ? 1 : 0;
    bits[1] = (udev & 0x10u) ? 1 : 0;
    bits[2] = (mis & 0x01u) ? 1 : 0;
    bits[3] = (mis & 0x08u) ? 1 : 0;
    bits[4] = (EXTEN_CTR & EXTEN_USBD_PU_EN) ? 1 : 0;
    n = usb_setup_cnt;
    if (n > 7u) {
        n = 7u;
    }
    bits[5] = (int)(n & 1u);
    bits[6] = (int)((n >> 1) & 1u);
    bits[7] = (int)((n >> 2) & 1u);

    for (i = 0; i < 8; i++) {
        lcd_fill_rect(5 + i * 20, 308, 12, 10,
                      bits[i] ? RGB565(0xFF, 0xFF, 0xFF) : RGB565(0x20, 0x20, 0x20));
    }
}

int main(void)
{
    uint8_t frame[64];
    int on = 0;
    int clk_ok;

    clk_ok = clk_init_144();                 /* HSE 8 MHz × 18 = 144 MHz，USBCLK = /3 = 48 MHz */
    lcd_init();
    draw_frame();
    usb_cdc_init();

    build_frame(frame);

    for (;;) {
        (void)usb_cdc_send(frame, sizeof frame);   /* 没枚举好 / 上一包还没被读走 ⇒ 跳过 */
        lcd_fill_rect(GRID_X, 7, 10, 10, on ? RGB565(0xFF, 0xFF, 0xFF) : HDR_BG);
        lcd_fill_rect(140, 3, 16, 16, usb_state_color(clk_ok));
        draw_lamps();
        on = !on;
        delay_ms(500);
    }
    return 0;
}
