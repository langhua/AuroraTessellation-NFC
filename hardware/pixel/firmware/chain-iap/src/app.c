/*
 * app.c —— 被 IAP 写进去的那份「新固件」
 *
 * 链接在 `APP_BASE`（V003 0x2000 ／ V006 0x4000，`chain.h` 与 `ld/ch32v00x_app.ld`）——
 * 不在 0x0000 ⇒ 只有 bootloader 跳过来才会执行到它 ✓
 *
 * 灯色（★ 2026-12-17 晚 改：用户要能一眼区分「刚被链上刷过」和「本来就有 app」✓）
 *   洋红常亮 (255,0,120) = **这一次上电是刚被 IAP 刷进来的**
 *                          （bootloader 跳转前在 RAM 里留了 `CH_FRESH_MAGIC` ✓ 见 chain.h）
 *   亮绿常亮 (0,255,0)   = 本来是「本来就有可用 app、2 s 没收到帧就跳过来」
 *
 * ★★ 2027-01-02（3 节点串烧实测：**只有节点1 变洋红，下游两颗永远等不到帧**）：
 *   app 原来**只点灯、不转发** ⇒ 哪颗一刷成功、一跳进 app，它就是这根链的**终点**
 *   （PD2 不再发帧）⇒ 主控那套 `BEGIN … END` 传不到下游 ✗ ⇒ 下游两颗永远刷不完。
 *   ⇒ 现在 app 也**当中继**：收到什么帧就原样往 PD2 转发（`ENUM` 按老口径把位置 +1）；
 *     它**不写 Flash**（IAP 的活只归 bootloader）✓、灯色照旧 ✓
 */
#include "regs.h"
#include "chain.h"
#include "ws2812.h"

void main(void)
{
    volatile uint32_t *fresh = (volatile uint32_t *)CH_FRESH_ADDR;
    uint32_t was_fresh = (*fresh == CH_FRESH_MAGIC) ? 1u : 0u;
    uint8_t payload[CH_MAX_PAYLOAD];
    uint8_t cmd, plen;

    *fresh = 0u;                       /* 用掉这个标记 ⇒ 再跳进来就不算“刚刷过”了 ✓ */
    ws_init();

    chain_clock_init();
    link_tx_mask(PIN_TX_SOLO);         /* 只驱动 PD2（PD5/PD6 是线圈采样脚）✓ */
    link_tx_init();
    link_rx_init(PIN_RX);              /* PC1 = DATA_IN（上行那条；换脚那条路只归 bootloader）*/

    if (was_fresh) {
        ws_rgb(255u, 0u, 120u);        /* 洋红常亮 = 刚被链上刷过 ✓ */
    } else {
        ws_rgb(0u, 255u, 0u);          /* 亮绿常亮 = 直接跑老 app ✓ */
    }

    for (;;) {
        if (frame_recv(&cmd, payload, &plen, 3u) == 0) {
            continue;
        }
        if (cmd == CH_CMD_ENUM && plen >= 1u) {      /* 位置枚举：认领 N、往下发 N+1 */
            uint8_t n = payload[0];

            payload[0] = (uint8_t)(n + 1u);
            frame_send(cmd, payload, plen);
            payload[0] = n;
        } else {
            frame_send(cmd, payload, plen);          /* 其余（BEGIN/DATA/END/QUERY/READV/REPORT…）原样转发 */
        }
        if (was_fresh) {                             /* 转发完把灯刷回标记色（别留在帧的白）✓ */
            ws_rgb(255u, 0u, 120u);
        } else {
            ws_rgb(0u, 255u, 0u);
        }
    }
}
