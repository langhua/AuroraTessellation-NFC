/*
 * led_test.c —— 「1010 灯珠是哪一档电流」测试固件（CH32V006 节点板 · 面包板用）
 *
 * 为什么要有它：用户 2026-12-20 买了 `WS2812C` 1010 **小电流 5 mA** ×100（README §9h），
 *   到货要确认是不是真的 5 mA 版。1010 本体没有可读丝印 ⇒ 只能看料盘标签 ＋ **实测电流**：
 *     5 mA 版   ：白 ≈ 15 mA（3×5 mA）＋ 待机 ~0.7 mA
 *     普通 12–20 mA 档：白 ≈ 60 mA（= 仓库里记的那颗 `WS2812B-1010` 全白 60 mA ✓）
 *   差 3–4 倍，一次就分得出来 ✓
 *
 * 行为：上电 **白 → 红 → 绿 → 蓝** 各 2 s、满亮（255）**常亮循环** ⇒ 万用表 mA 档能稳稳读；
 *       也可以电源串 1 Ω 用示波器看台阶（1 Ω 上：白 15 mV vs 60 mV）。
 *       单通道（红/绿/蓝）那段还能顺手确认三个通道有没有接反 ✓
 *       （红 = 5 mA vs 12–20 mA，比值更大，比白更好判）
 *
 * 烧写：WCH-LinkUtility 目标 **CH32V002/4/5/6/7**（节点板那颗 006）。
 *   ⚠ 会盖掉链上节点固件 ⇒ 测完请重烧 `build/chain-node-006.hex`。
 *   产物：`build/led-test-006.hex`（`build.bat led-test`）
 */
#include "regs.h"
#include "ws2812.h"

#define STEP_MS   2000u
#define STEP_GAP  150u      /* 换色前先灭一下：肉眼能看出「一段一段」，不影响电流读数 */

static void step(uint8_t r, uint8_t g, uint8_t b)
{
    ws_rgb(r, g, b);
    delay_ms(STEP_MS);
    ws_rgb(0u, 0u, 0u);
    delay_ms(STEP_GAP);
}

void main(void)
{
    ws_init();

    for (;;) {
        step(255u, 255u, 255u);   /* 白 = 三通道满亮（判 5 mA 版的主判据）*/
        step(255u, 0u, 0u);       /* 红 = 只红通道满亮 */
        step(0u, 255u, 0u);       /* 绿 */
        step(0u, 0u, 255u);       /* 蓝 */
    }
}
