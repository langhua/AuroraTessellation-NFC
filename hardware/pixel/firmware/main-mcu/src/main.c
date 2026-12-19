/*
 * main.c —— 主板主控 U2（CH32V203C8T6）第一版固件：**点亮 1.9″ 屏**
 *
 * 这一步只验一件事：屏那 6 根信号（SPI1 + 3 根控制线）＋ 背光接对了没有。
 * 画的是**假数据**的 8×8 热力图（中心强、边缘弱）＋ 角上一颗心跳点 —— 真数据要等
 * `USART1 ↔ U1` 那一版（README「下一步」）。
 *
 * 判据：上电 ~0.5 s 后屏亮：黑底、中间 8×8 彩块 —— **中央 4×4 红 → 橙 → 绿 → 青 → 四角蓝**，
 * 标题带上一颗小白点 1 Hz 闪（竖屏坐标的左上 ⇒ 屏横着放时它在右上 ✓ 2026-12-20 用户实拍确认）。
 *
 * ★ 这不是 6 档全用上：`band = 5 − d2/20`，d2 最大 98 ⇒ 5 − 4 = **1（蓝）**，**黑（档 0）画不出来**
 *   （实拍就是四角蓝 ✓，别再照文档写"四角黑" ✗）。
 */
#include "regs.h"
#include "st7789.h"

#define BG          0x0000u          /* 黑 */
#define HDR_BG      0x18E3u          /* 深灰（170×320 上沿那条标题带）*/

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

static void draw_frame(void)
{
    unsigned r, c;

    lcd_fill(BG);
    lcd_fill_rect(0, 0, LCD_W, 24, HDR_BG);              /* 标题带（先不写字，见 README 下一步）*/

    for (r = 0; r < 8; r++) {
        for (c = 0; c < 8; c++) {
            int dr = 2 * (int)r - 7;
            int dc = 2 * (int)c - 7;
            int d2 = dr * dr + dc * dc;                  /* 0（中心）… 98（角）*/
            int band = 5 - d2 / 20;

            if (band < 0) {
                band = 0;
            }
            lcd_fill_rect(GRID_X + (int)c * CELL_W, GRID_Y + (int)r * CELL_H,
                          CELL_W - GAP, CELL_H - GAP, BAND[band]);
        }
    }
}

int main(void)
{
    int on = 0;

    lcd_init();
    draw_frame();

    for (;;) {
        lcd_fill_rect(GRID_X, 7, 10, 10, on ? RGB565(0xFF, 0xFF, 0xFF) : HDR_BG);
        on = !on;
        delay_ms(500);
    }
    return 0;
}
