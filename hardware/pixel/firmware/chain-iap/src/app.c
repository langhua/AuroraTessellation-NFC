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

/* `QUERY` 的反向时隙窗（= `node_boot.c` 的 `REV_WINDOW_US`）*/
#define APP_REV_WINDOW_US  24000u

/* 反向通道的**纯接力**：只把「下游被拉低」镜像到自己的上游线上（不自己造脉冲）✓
 *   ★ 2027-01-02 第二刀：`QUERY(index)` 的应答是**下游那颗**拉低、逐跳往上传的
 *     （bootloader 在 `reverse_slot()` 里做这件事）。app 只转发正向帧、**不做反向接力** ⇒
 *     被点名的那颗（节点2/3）应答了、主控却收不到 ⇒ `REPORT` 的位=0 ⇒ 它们每轮都走完
 *     9 页却记不得成功（灯一直是「白闪」）✗ —— 实测就是这样：节点2/3 一直闪白。
 */
static void relay_reverse(uint32_t window_us)
{
    uint32_t t0;
    int driving = 0;

    link_tx_release();                 /* 让出下游线（输入上拉）*/
    link_rx_low(0);                    /* 上游线也放开 */
    t0 = SYSTICK_CNTL;
    while ((uint32_t)(SYSTICK_CNTL - t0) < window_us) {
        int want = ((GPIOD_INDR & (1u << PIN_TX)) == 0u) ? 1 : 0;

        if (want != driving) {
            driving = want;
            link_rx_low(driving);
        }
    }
    link_rx_low(0);
    link_rx_init(PIN_RX);
    link_tx_init();
}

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
        if (cmd == CH_CMD_QUERY) {                   /* 回读时隙：把下游的应答脉冲往上传 ✓ */
            relay_reverse(APP_REV_WINDOW_US);
        } else if (cmd == CH_CMD_READV) {            /* 读数反向窗（整套 60 ms）也接力 */
            relay_reverse(RV_TOTAL_US);
        }
        if (was_fresh) {                             /* 转发完把灯刷回标记色（别留在帧的白）✓ */
            ws_rgb(255u, 0u, 120u);
        } else {
            ws_rgb(0u, 255u, 0u);
        }
    }
}
