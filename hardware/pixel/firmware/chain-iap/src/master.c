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
#include "app_img.h"

#define GAP_ENUM_MS    400u        /* ENUM 之后等：节点要闪「蓝 n+1 下」报位置（3 下 ≤ 240 ms）*/
#define GAP_BEGIN_MS   100u
#define GAP_PAGE_MS    100u
#define GAP_ROUND_MS   500u

#define POLL_INDEXES   8u          /* 最多问 8 个位置（位图就 1 字节）*/
#define POLL_SAMPLE_US 22000u      /* 回读采样窗：盖住最远那块的回传（3 块 ≈ 9 ms、6 块 ≈ 14 ms ✓）*/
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
    link_tx_init();

    for (;;) {
        uint16_t len = (uint16_t)APP_IMG_LEN;
        uint32_t npages = (uint32_t)len / CH_PAGE;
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

        for (pg = 0u; pg < npages; pg++) {
            payload[0] = (uint8_t)pg;
            for (i = 0u; i < CH_PAGE; i++) {
                payload[1u + i] = app_img[pg * CH_PAGE + i];
            }
            crc = crc16_bytes(crc, &payload[1], CH_PAGE);
            frame_send(CH_CMD_DATA, payload, CH_MAX_PAYLOAD);
            delay_ms(GAP_PAGE_MS);
        }

        payload[0] = (uint8_t)(crc & 0xFFu);
        payload[1] = (uint8_t)((crc >> 8) & 0xFFu);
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
