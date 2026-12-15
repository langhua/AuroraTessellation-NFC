/*
 * app.c —— 被 IAP 写进去的那份「新固件」：**亮绿常亮** = 它在跑
 *
 * 链接在 `APP_BASE` = 0x1000（`ld/ch32v003_app.ld` · `chain.h`）—— 不在 0x0000 ⇒
 * 只有 bootloader 跳过来才会执行到它 ⇒ 灯变亮绿 = 「链上烧录＋跳转」真的成了 ✓
 */
#include "regs.h"
#include "ws2812.h"

void main(void)
{
    ws_init();

    for (;;) {
        ws_rgb(0u, 255u, 0u);          /* 亮绿常亮（帧＋1 ms 锁存 ≈ 1 ms 一轮）*/
    }
}
