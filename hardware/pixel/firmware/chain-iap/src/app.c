/*
 * app.c —— 被 IAP 写进去的那份「新固件」
 *
 * 链接在 `APP_BASE` = 0x2000（`ld/ch32v003_app.ld` · `chain.h`，2026-12-21 从 0x1800 挪上来）——
 * 不在 0x0000 ⇒ 只有 bootloader 跳过来才会执行到它 ✓
 *
 * 灯色（★ 2026-12-17 晚 改：用户要能一眼区分「刚被链上刷过」和「本来就有 app」✓）
 *   洋红常亮 (255,0,120) = **这一次上电是刚被 IAP 刷进来的**
 *                          （bootloader 跳转前在 RAM 里留了 `CH_FRESH_MAGIC` ✓ 见 chain.h）
 *   亮绿常亮 (0,255,0)   = 本来是「本来就有可用 app、2 s 没收到帧就跳过来」
 */
#include "regs.h"
#include "chain.h"
#include "ws2812.h"

void main(void)
{
    volatile uint32_t *fresh = (volatile uint32_t *)CH_FRESH_ADDR;
    uint32_t was_fresh = (*fresh == CH_FRESH_MAGIC) ? 1u : 0u;

    *fresh = 0u;                       /* 用掉这个标记 ⇒ 再跳进来就不算“刚刷过”了 ✓ */
    ws_init();

    for (;;) {
        if (was_fresh) {
            ws_rgb(255u, 0u, 120u);    /* 洋红常亮 = 刚被链上烧过 */
        } else {
            ws_rgb(0u, 255u, 0u);      /* 亮绿常亮 = 直接跑老 app */
        }
    }
}
