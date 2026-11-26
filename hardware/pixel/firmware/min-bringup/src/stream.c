/*
 * stream —— 台架「逻辑分析仪数据流」探针（2026-11-26）
 *
 * 用途 ✓：把 `rc_read12()` 的**每一次采样（12-bit 原始码）**通过 **已有的 LED 数据线**
 *         连续送出去 ⇒ 逻辑分析仪就是一台**带时间戳的 12-bit 数据记录仪** ✓
 *         （本板 UART 没有引到可探的地方 ✗，见 README §7）
 *
 * 一帧的编码（WS2812B，顺序 G→R→B）：
 *   遥测：R = 0x5A，G = code>>4，B = (code & 0x0F) << 4
 *   显示：R = 0，G = 0，B = 8（**极暗蓝**，只用来表示"在跑"；✗ 不参与解码）
 * ⇒ 逻辑分析仪每看到一对 `[0x5A][暗蓝]` 就是一次采样；
 *   解码后的时间戳就是采样时刻（比串口更准，因为不需要额外引线 ✓）。
 *
 * 采样周期 ≈ 6.4 ms（放电 2 ms ＋ 积分 3 ms ＋ 16 次 ADC ＋ 2 帧 ≈ 1.1 ms）⇒ ~155 Hz。
 * 判据（台架 Phase D）：
 *   · 无场 60 s：p-p 应 < 100 mV（12-bit 码 1 码 ≈ 1.2 mV）
 *   · 有场 10 s：读数应随距离单调下降，且没有丢帧（帧间隔恒定）
 *
 * ✗ 会覆盖正常固件：测完请重新烧 `build/min-bringup.hex` ✗
 */
#include "regs.h"
#include "ws2812.h"
#include "rc.h"

#define STREAM_MARKER 0x5Au

int main(void)
{
    ws_init();
    rc_init();

    /* 先亮一下暖白，证明烧进去了；随后由循环里的暗蓝表示"在流数据" */
    ws_rgb(52, 40, 24);
    delay_ms(300);

    for (;;) {
        uint16_t code = rc_read12();

        /* 遥测帧：0x5A 是唯一标记（普通显示帧的 R=0，不会混 ✓） */
        ws_rgb_raw(STREAM_MARKER,
                   (uint8_t)(code >> 4),
                   (uint8_t)((code & 0x0Fu) << 4));

        /* 显示帧放最后 ⇒ 灯只显示这一帧（避免遥测帧被人眼看到） */
        ws_rgb_raw(0u, 0u, 8u);
        ws_latch();
    }
}
