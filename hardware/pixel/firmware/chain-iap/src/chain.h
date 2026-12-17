/*
 * chain.h —— 链上 IAP 台架最小验证（2 颗 CH32V003）的共用定义
 *
 * 设计口径（细节与依据见 ../README.md）：
 *   物理层：一根 DATA 线，空闲高（外部 10 kΩ 上拉），说话的一方推挽驱动、另一方高阻输入
 *   符号  ：一个**低脉冲**，宽度编码（单位 µs，时间基准 = SYSTICK，实测 ≈1 MHz）
 *             起始位 16 ｜ '0' 2 ｜ '1' 8 ｜ 位周期 12（⇒ ≈56 kbit/s；2026-12-17 晚 提速第一步）
 *   字节  ：起始位 + 8 位（MSB 先出）；每个字节都自带起始位 ⇒ 收端不用恢复时钟
 *   帧    ：[0xAA][0x55][CMD][LEN][LEN 字节载荷][CRC8]
 *
 * 引脚（与最终像素板一致）：PC1 = 上游（收）｜ PD2 = 下游（发）｜ PC6 = LED（WS2812）
 * ★ PD1（SWIO）一个字不碰。
 */
#ifndef CHAIN_H
#define CHAIN_H

#include <stdint.h>

/* ── 帧 ── */
#define CH_SYNC0      0xAAu
#define CH_SYNC1      0x55u
#define CH_CMD_BEGIN  0x10u        /* 载荷 2 B：镜像长度（小端）*/
#define CH_CMD_DATA   0x11u        /* 载荷 65 B：页号 ＋ 64 B 数据 */
#define CH_CMD_END    0x12u        /* 载荷 2 B：整幅 CRC-16（CCITT-FALSE）*/
/* ★★ 2026-12-17 晚（bus-protocol.md §4.2 / §4.4 的台架落地版）：
 *   **位置枚举** + **回读（ACK）** —— 之前只有灯说事，主控不知道谁成功了 */
#define CH_CMD_ENUM   0x01u        /* 下行 1 B = 本帧要认领的位置 N；节点记下 N、转发 N+1 */
#define CH_CMD_QUERY  0x03u        /* 下行 1 B = 问第 n 块（`index == n` 且成功的那块在反向时隙应答）*/
#define CH_CMD_REPORT 0x04u        /* 下行 1 B = 主控汇总的应答位图（bit i = 第 i 块应答了）*/

#define CH_PAGE       64u          /* fast 编程的页大小 = 64 B */
#define CH_MAX_PAYLOAD (1u + CH_PAGE)

/* ── 引脚 ── */
#define PIN_RX        1u           /* PC1（默认 RX）*/
#define PIN_TX        2u           /* PD2 */
#define PIN_LED       6u           /* PC6（ws2812_gpio.c 里写死同一个数）*/
/* ★★ 2026-12-17：**RX 冗余** —— 某颗转接板的 `PC1`（pin 8）接触不上时，程序自己换脚收
 *   （开机 0.6 s 同时盯 **PC0…PC5 六只脚**，谁的下降沿多用谁；并列时取 PC1 ✓ 用户 11:10 赞成）
 *   用户只要把 `DATA_B` 多并几根跳线到这些脚（⚠ 不动焊点 ✓）—— 孔位见 README §2.2：
 *     PC0 (20,J) ｜ PC1 (19,J) ｜ PC2 (18,J) ｜ PC3 (17,J) ｜ PC4 (17,A) ｜ PC5 (18,A)  （U1）
 *   ★ PC4/PC5 是 row C 那排（pin 11/12）⇒ 在**下半条**（A/B 孔），不是 J 行 ✗
 *   ⚠ PC6 是 LED、PC7 没用 ⇒ 不参与扫描。闪黄次数 = 选中的脚号 + 1（PC1 = 0 下 = 默认 ✓）*/
#define PIN_RX_CANDS  6u

/* ★★ 2026-12-17 晚（用户 20:0x：「有这么多 PD，是不是可以跟 PC 一样，一个 PD 不通就试别的 PD？」）
 *   **TX 冗余 —— 但不是「挑一只脚」，而是「一次把 7 只 PD 脚一起驱动」**
 *   为什么不能像 RX 那样自动挑：RX 能挑是因为有**外部信号可听**；TX 是自己在输出，
 *   芯片读 `GPIOD_INDR` 读到的是**自己的焊盘**（虚焊在芯片外面）⇒ 自己看不出来 ✗
 *   ⇒ 并行驱动：同一波形同时出现在 PD0 / PD2…PD7 上，用户把**任意一只接触好的**并一根
 *     跳线到下游 DATA 线，信号就从那只出去 ✓（几只推挽脚输出同一电平 ⇒ 并到同一根线上不冲突 ✓）
 *   ⚠ **PD1 = SWIO（烧录用）绝不能驱动** ⇒ 掩码里没有 bit1 ✓
 *   孔位见 README §2.4（每颗的 PD 脚都在 row C／row G 上，同列的另一半还有空孔 ✓）*/
#define PIN_TX_MASK   ((1u << 0) | (1u << 2) | (1u << 3) | (1u << 4) \
                     | (1u << 5) | (1u << 6) | (1u << 7))

/* ── 「这一次上电是刚被 IAP 刷过的」标记（bootloader 写 → app 读）──
 * ★ 2026-12-17 晚：用户说「app 跑起来都是亮绿，分不出是正常启动还是刚刷成功」✓
 *   bootloader 跳 `APP_BASE` 之前把 `CH_FRESH_MAGIC` 写到 `CH_FRESH_ADDR`，app 启动时读它：
 *     有 magic ⇒ 洋红常亮 (255,0,120)（= 刚被链上烧过）｜ 没有 ⇒ 亮绿常亮 (= 直接跑老 app)
 *   ⚠ 必须放在**两边都不用的 RAM 中段**：bootloader 的静态区只到 0x2000_00E4、
 *     栈从 0x2000_0800 往下（用量 < 0x300）⇒ 0x2000_0400 够安全 ✓
 *   ⚠ 跳转**不清 RAM** ⇒ 标记跨 jump 保留 ✓；掉电即失 ⇒ 下次上电自然变回亮绿 ✓
 *     上电时 RAM 是随机值，撞上这个 32 位 magic 的概率 ≈ 2^-32 ⇒ 不会误报 ✓ */
#define CH_FRESH_ADDR  0x20000400u
#define CH_FRESH_MAGIC 0x49504132u

/* ── 应用区 ── */
/* bootloader 占 0x0000..0x0FFF（4 KB；先按 2 KB 划、实测链接溢出 356 B ⇒ 放到 4 KB）
 * ★ APP_BASE 必须 **1 KB 对齐**（`mtvec` 的要求）✓ —— 与 ld/ch32v003_app.ld 的 ORIGIN 一致
 * ★ 最末一页 0x3FC0 留给 bootloader 的元数据页（META_ADDR，见 node_boot.c）*/
#define APP_BASE      0x00001000u

/* ── 时间基准（SYSTICK_CNTL 实测 ≈1 MHz ⇒ 1 tick ≈ 1 µs）── */
void chain_clock_init(void);

/* ── 物理层 ＋ 帧层 ── */
void link_tx_init(void);
void link_rx_init(uint32_t pin);   /* 把 `pin`（0…7 = PC0…PC7）设成 RX 脚 ✓ */
/* ★ 反向时隙（§4.4 的台架简化版）：TX 脚让出总线 / RX 脚开漏拉低再放开 */
void link_tx_release(void);        /* 所有 TX 脚 → 输入上拉（总线交给下游）*/
void link_rx_low(int on);          /* on=1：RX 脚开漏拉低；on=0：放开成输入上拉 */
void tx_byte(uint8_t b);
int  rx_byte(uint8_t *out, uint32_t timeout_us);
uint8_t  crc8(uint8_t crc, uint8_t d);
uint16_t crc16(uint16_t crc, uint8_t d);
uint16_t crc16_bytes(uint16_t crc, const uint8_t *p, uint32_t n);
void frame_send(uint8_t cmd, const uint8_t *payload, uint8_t len);
extern uint32_t rx_pulse_count;      /* 量到过的低脉冲个数（诊断用 ✓ 见 node_boot.c）*/
/* 收到一整帧（CRC 过）⇒ 1；超时/帧坏 ⇒ 0 */
int  frame_recv(uint8_t *cmd, uint8_t *payload, uint8_t *len, uint32_t idle_ms);

#endif /* CHAIN_H */
