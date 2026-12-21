/*
 * font5x7.h —— 5×7 点阵字库（标题带写读数用）
 *
 * 只收**屏上真的要写的那几个字**：`0-9 - m V` ＋ 档位名那 14 个大写字母
 * （WHT/BLU/GRN/YEL/ORG/RED）—— 不认识的字符一律当空格 ✓（省 Flash）
 *
 * 字形存法：一个字符 = **5 列 × 7 行**，每列 1 字节，**bit0 = 最上面那一行**（bit6 = 最下面）。
 */
#ifndef PIXEL_FONT5X7_H
#define PIXEL_FONT5X7_H

#include <stdint.h>

#define FONT5X7_COLS 5
#define FONT5X7_ROWS 7

/* 返回 5 个列字节（不认识的字符返回空格的字形，永远不返回 NULL）*/
const uint8_t *font5x7_glyph(char c);

#endif /* PIXEL_FONT5X7_H */
