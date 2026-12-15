/*
 * master.c —— 主控（台架 2 颗里「发镜像的那块」）：循环把内嵌的 app 镜像发给下游
 *
 * 内嵌镜像 `app_img[]` 由 `tools/bin2h.py` 从 `build/chain-app.bin` 生成（`build/app_img.h`）。
 * 每轮：`IAP_BEGIN` → `IAP_DATA` × N（每页 64 B）→ `IAP_END`，然后等 0.5 s 再来一轮
 *   ⇒ 节点**上电那一瞬**就能被抓住（它的「先听 2 s」窗口里一定撞得到一轮 ✓）
 *   ⇒ 也顺便让「没烧成功」可以自动重试 ✓
 *
 * 只有 `PD2`（下游脚）要说 —— 没有灯、也不听（主控不必是接力链的一环）。
 */
#include "regs.h"
#include "chain.h"
#include "app_img.h"

#define GAP_BEGIN_MS   100u
#define GAP_PAGE_MS    100u
#define GAP_ROUND_MS   500u

void main(void)
{
    uint8_t payload[CH_MAX_PAYLOAD];
    uint32_t pg, i;

    chain_clock_init();
    link_tx_init();

    for (;;) {
        uint16_t len = (uint16_t)APP_IMG_LEN;
        uint32_t npages = (uint32_t)len / CH_PAGE;
        uint16_t crc = 0xFFFFu;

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
        delay_ms(GAP_ROUND_MS);
    }
}
