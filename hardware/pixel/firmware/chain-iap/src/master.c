/*
 * master.c —— 主控：循环把内嵌的 app 镜像发给下游，并**问得出谁成功了**
 *
 * 每轮：
 *   ① `ENUM(0)` —— 位置枚举（§4.2）：每块收下 N、转发 N+1 ⇒ 一路走完，每块自知第几块
 *   ② `BEGIN` → `DATA` × N（每页 64 B）→ `END`（同以前）
 *   ③ **回读（§4.4 的台架简化版）**：`QUERY(index)` × 8 ⇒ 被点名那块在反向时隙把线拉低 ⇒
 *      主控松手（TX 脚 → 输入上拉）采样，看到低 = 那块应答了 ⇒ 汇成位图 `REPORT(mask)` 发下去
 *   ⇒ 节点收到 `REPORT`：自己的位是 1 ⇒ 跳 app（洋红）；0 ⇒ **红，停住**（= 主控没收到你的应答）
 *   ④ 等 0.5 s 再来一轮（节点上电那一瞬能被抓住 ✓，没烧成功的自动重试 ✓）
 *
 * 主控没有灯、也不点名听帧 —— 它只在回读窗口里「听」一下（TX 脚当输入用）。
 */
#include "regs.h"
#include "chain.h"
#ifdef CHIP_V006
#include "app_img_006.h"               /* ★ 2026-12-29：006 版 master 内嵌 006 的 app 镜像 */
#else
#include "app_img.h"
#endif

#define GAP_ENUM_MS    400u        /* ENUM 之后等：节点要闪「蓝 n+1 下」报位置（≤ 8 块也够 ✓）*/
#define GAP_BEGIN_MS   100u
#define GAP_PAGE_MS    100u
/* ★★ 2026-12-17 晚（用户：「然后 3 —— 扩大链长」）：**`END` 之前要多等一会儿**
 *   瓶颈：`DATA10 → END` 在**主控**那里只隔 `17.08(帧) + GAP_PAGE_MS(100) = 117.08 ms`，
 *   而第 k 颗节点要：「转发 17.08 ＋ 白闪 10 ＋ 写页 8.2 ＋ 绿闪 12 = 47.3 ms」才开始听；
 *   每多一跳整体再晚 17.08 ms ⇒ 不等式（k = 第几颗，从 1 数）：
 *     (k+1)·17.08 + 30.2 ≤ (17.08 + 100 + GAP_END_MS) + (k-1)·1.65
 *     ⇒ **k ≤ (68.15 + GAP_END_MS) / 15.43**
 *   `GAP_END_MS = 0`（之前）⇒ 最多 **4 颗**（第 4 颗只剩 6.4 ms 余量，实测 3 颗时 21.9 ms ✓）
 *   ⇒ 现在取 **120 ms** ⇒ **k ≤ 12 颗** ✓（每轮多花 120 ms，无所谓 ✓）*/
#define GAP_END_MS     120u
#define GAP_ROUND_MS   500u

#define POLL_INDEXES   8u          /* 最多问 8 个位置（位图就 1 字节）*/
/* ★ 回读窗也要跟着链长放大：第 k 颗的窗口起点 = T + (k+1)·1.65 + 10 ms（白闪），被点名后 2 ms 拉低 ⇒
 *   主控采样要盖住 `(k+1)·1.65 + 12.5 ms`；`POLL_SAMPLE_US = 34000` ⇒ **k ≤ 14 颗** ✓
 *   （节点那边的窗口 `REV_WINDOW_US = 24000` 同理 ⇒ k ≤ 14 ✓）*/
#define POLL_SAMPLE_US 34000u
#define POLL_QUIET_MS  8u

/* 问第 `idx` 块：发 QUERY，然后**松手 + 采样**，看到低 ⇒ 1 */
static int poll_one(uint8_t idx)
{
    uint8_t payload[1];
    uint32_t t0;
    int seen = 0;

    payload[0] = idx;
    frame_send(CH_CMD_QUERY, payload, 1u);

    link_tx_release();                        /* 让出总线（TX 脚 → 输入上拉 ⇒ 空闲高）*/
    delay_us(200u);                           /* 换配置那一下的毛刺别当应答 ✓ */
    t0 = SYSTICK_CNTL;
    while ((uint32_t)(SYSTICK_CNTL - t0) < POLL_SAMPLE_US) {
        if ((GPIOD_INDR & (1u << 2)) == 0u) { /* PD2 = 下游线；低 ⇒ 有人应答 */
            delay_us(50u);
            if ((GPIOD_INDR & (1u << 2)) == 0u) {
                seen = 1;
            }
        }
    }
    link_tx_init();                           /* 收回总线（推挽、空闲高）*/
    delay_ms(POLL_QUIET_MS);                  /* 等节点的窗口也走完，再问下一个 */
    return seen;
}

void main(void)
{
    uint8_t payload[CH_MAX_PAYLOAD];
    uint32_t pg, i;
    uint8_t mask;

    chain_clock_init();
    /* ★ 2026-12-29：**只驱动 PD2** —— 006 的 `chain-master-006.hex` 是烧在**主板 U1** 上的，
     *   PD5/PD6 那里挂着 USART1（接屏 U2）⇒ 不能像老 003 转接板那样 7 只 PD 一起驱动 ✗
     *   （和 `master_uart.c` 同一条口径，见 chain.h 的 PIN_TX_SOLO 注释）*/
    link_tx_mask(PIN_TX_SOLO);
    link_tx_init();

    for (;;) {
        uint16_t len = (uint16_t)APP_IMG_LEN;
        uint32_t nchunks = (uint32_t)len / CH_CHUNK;   /* ★ 链上 64 B 一块（节点自己攒页，见 chain.h）*/
        uint16_t crc = 0xFFFFu;

        /* ① 位置枚举：N 从 0 开始，节点各自 +1 往下传 */
        payload[0] = 0u;
        frame_send(CH_CMD_ENUM, payload, 1u);
        delay_ms(GAP_ENUM_MS);

        /* ② 镜像 */
        payload[0] = (uint8_t)(len & 0xFFu);
        payload[1] = (uint8_t)((len >> 8) & 0xFFu);
        frame_send(CH_CMD_BEGIN, payload, 2u);
        delay_ms(GAP_BEGIN_MS);

        for (pg = 0u; pg < nchunks; pg++) {
            payload[0] = (uint8_t)pg;
            for (i = 0u; i < CH_CHUNK; i++) {
                payload[1u + i] = app_img[pg * CH_CHUNK + i];
            }
            crc = crc16_bytes(crc, &payload[1], CH_CHUNK);
            frame_send(CH_CMD_DATA, payload, CH_MAX_PAYLOAD);
            delay_ms(GAP_PAGE_MS);
        }

        payload[0] = (uint8_t)(crc & 0xFFu);
        payload[1] = (uint8_t)((crc >> 8) & 0xFFu);
        delay_ms(GAP_END_MS);                 /* ★ 链越长、最后一颗越晚才听得见 ⇒ 这里多等 ✓ */
        frame_send(CH_CMD_END, payload, 2u);
        delay_ms(20u);                        /* 让节点写完元数据页（~8 ms）再回读 */

        /* ③ 回读：谁成功谁应答 */
        mask = 0u;
        for (i = 0u; i < POLL_INDEXES; i++) {
            if (poll_one((uint8_t)i) != 0) {
                mask |= (uint8_t)(1u << i);
            }
        }
        payload[0] = mask;
        frame_send(CH_CMD_REPORT, payload, 1u);

        delay_ms(GAP_ROUND_MS);
    }
}
