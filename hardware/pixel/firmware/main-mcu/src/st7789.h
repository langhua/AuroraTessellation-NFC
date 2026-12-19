/*
 * st7789.h —— 1.9″ 屏（`LCD1` = 库件 `TFTSPI1.9in`，ST7789 170×320）驱动
 *
 * 走 **SPI1**（nano 上排，见 `../../../firmware/chain-iap/README.md` §11.1）：
 *   PA5 = SCK ｜ PA7 = MOSI ｜ PA2 = CS ｜ PA3 = DC ｜ PA4 = RES ｜ PA1 = BLK
 * 面板可见窗在控制器 RAM 里的偏移：列 **35…204**（240 宽的中间 170）、行 0…319。
 */
#ifndef ST7789_H
#define ST7789_H

#include <stdint.h>

#define LCD_W       170          /* 可见宽（像素）*/
#define LCD_H       320          /* 可见高 */
#define LCD_XOFF    35           /* CASET 偏移：240 − 170 = 70 ⇒ 两边各 35 */
#define LCD_YOFF    0

/* RGB565 */
#define RGB565(r, g, b)  ((uint16_t)((((r) & 0xF8u) << 8) | (((g) & 0xFCu) << 3) | ((b) >> 3)))

void lcd_init(void);                                     /* 引脚 + SPI1 + 面板初始化（含背光）*/
void lcd_fill(uint16_t color);                           /* 整屏刷一个色 */
void lcd_fill_rect(int x, int y, int w, int h, uint16_t color);

#endif /* ST7789_H */
