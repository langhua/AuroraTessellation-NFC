/*
 * chain.h —— 链上 IAP 台架最小验证（2 颗 CH32V003）的共用定义
 *
 * 设计口径（细节与依据见 ../README.md）：
 *   物理层：一根 DATA 线，空闲高（外部 10 kΩ 上拉），说话的一方推挽驱动、另一方高阻输入
 *   符号  ：一个**低脉冲**，宽度编码（单位 µs，时间基准 = SYSTICK，实测 ≈1 MHz）
 *             起始位 24 ｜ '0' 2 ｜ '1' 14 ｜ 位周期 18（⇒ ≈45 kbit/s；2026-12-17 拉宽）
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

/* ★★ 2026-12-20：**读数回传**（`bus-protocol.md` §4.4 的台架版，这次真的带回一个字节）
 *
 *   下行 `READV(index)`（载荷 1 B）⇒ 被点名的那块（`index == n`）在反向时隙里发
 *   **一个起始标记 ＋ 8 个数据脉冲**，宽度编码（和链上 TX 那套同一个思路 ✓）：
 *
 *       起始标记：低 **3 ms**          ← 主控先等它（「你在不在」＋ 定个起点）
 *       数据位  ：低 **0.5 ms** = 0 ｜ 低 **1.5 ms** = 1   （**高位先出** bit7 → bit0）
 *       脉冲之间：高电平 **≥ 2 ms**
 *
 *   ★ 为什么不用「固定时隙」编码：两块芯片的 SYSTICK 各有误差（HSI ±1~2%），
 *     8 个时隙走下来就漂出半格 ✗。**宽度编码只看单个脉冲多宽** ⇒ 不依赖两台时钟对齐 ✓
 *   ★ 中间节点照旧只做「低脉冲接力」（只传不造 ✓）—— 脉冲宽 0.5 ms，接力毫无压力
 *     （之前 ACK 那版也是 0.5 ms 的脉冲 ✓）
 */
#define CH_CMD_READV  0x05u
#define RV_MARK_US    3000u        /* 起始标记：低多久 */
#define RV_LOW0_US     500u        /* 数据位 0：低多久 */
#define RV_LOW1_US    1500u        /* 数据位 1：低多久 */
#define RV_GAP_US     2000u        /* 脉冲之间至少这么长的高电平 */
#define RV_DELAY_US   2000u        /* 被点名的：收到后先等这么久再发标记（让上游都进窗口）*/
#define RV_TOTAL_US  60000u        /* 整个反向窗口（接力要一直干到这儿；主控也按它安排节奏）
                                    * ★ 取 60 ms 的下限是：「上游节点不能比被点名的那块先关窗」：
                                    *   被点名的第 k 块（k=1…8）把剧本发完要先走
                                    *   1.7·(k+1)（收、转发各 1.7 一拍，第 1 块的窗口从 t≈3.4 ms 起）
                                    *   ＋ 7.5（`cm_read()` 1 点）＋ 2（`RV_DELAY_US`）＋ 35（剧本 `3+2+8×3.5`）
                                    *   = 1.7·(k+1) + 44.5 ms；第 1 块的窗口关在 3.4 + RV_TOTAL
                                    *   ⇒ 必须 ≥ **42.5 + 1.7·(k−1)** ms ⇒ k=8 时 **54.4 ms** ⇒ 取 60（余 5.6 ms）✓
                                    *   ✗ 不能更小：上游先关窗就会 `link_tx_init()` 把总线夺回去 ⇒ 答案被截断 ✗
                                    *   ★ 2026-12-21：80 → **60**（提速；原来 80 是按「~54 ms 需求」拍的保险值）*/
/* 主控判别门限（都在 0 与 1 之间 / 标记与数据之间取中值 ✓）*/
#define RV_T_MARK_MIN 2200u        /* > 这么宽 ⇒ 是起始标记 */
#define RV_T_ONE_MIN  1000u        /* 数据脉冲：> 这么宽 ⇒ 1，否则 0 */

/* ★★ 2026-12-20 晚：**主控问完一块之后要等多久才能问下一块** —— 原来写死 `RV_TOTAL_US + 3 ms`
 *   = 83 ms，比节点真正忙的时间短 ⇒ 下一个 `READV` **正好落在节点的反向窗口里**（那时它听不了）
 *   ⇒ 白丢一轮 ⇒ 隔一块才回一次（单节点就是每 2 轮才有 1 次读数）✗
 *   节点的忙时（从收到帧那一刻算）＝ 量线圈 ~8 ms ＋ 反向窗口 `RV_TOTAL_US` ＋ 灯显示 ~17 ms
 *   ⇒ 主控给 `RV_TOTAL_US + 40 ms`（2026-12-21 起 = 100 ms；原先 120）✓ */
#define RV_QUIET_US  (RV_TOTAL_US + 40000u)

/* ── 烧写粒度（★ 2026-12-29 改：006 也要做 IAP）──
 * `CH_CHUNK` = 链上一帧 `CH_CMD_DATA` 带多少数据（**链上计量单位**）
 *   ⚠ 帧的 LEN 是 1 字节 ⇒ 载荷最多 255 B ⇒ 一帧装不下 V006 的 256 B 页
 *   ⇒ 链上固定 **64 B 一块**，节点自己攒满一页再擦写：
 *        V003：1 块 = 1 页（和以前一模一样 ✓）｜ V006：4 块 = 1 页（256 B）✓
 * `CH_PAGE`  = **芯片的 Flash 页**（fast 编程：V003 = 64 B、V006 = 256 B）
 * `APP_BASE` = 应用区起点（V003 0x2000 / V006 0x4000，都要 1 KB 对齐 = `mtvec` 的要求）
 * `META_ADDR` = 元数据页（各芯片 Flash 的**最后一页**：V003 16 K 的 0x3FC0、V006 62 K 的 0xF700）*/
#define CH_CHUNK       64u
#define CH_MAX_PAYLOAD (1u + CH_CHUNK)

#ifdef CHIP_V006
#define CH_PAGE       256u
#define APP_BASE      0x00004000u
#define META_ADDR     0x0000F700u
#else
#define CH_PAGE       64u
#define APP_BASE      0x00002000u
#define META_ADDR     0x00003FC0u
#endif
#define CH_CHUNKS_PER_PAGE (CH_PAGE / CH_CHUNK)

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
/* ★★ 2026-12-20：**主板（U1）上 PD5/PD6 不是链脚了** —— 它们是 USART1（接 U2：`PD5=TX → U2.PA10`、
 *   `PD6=RX ← U2.PA9`），节点板上 PD5/PD6 是线圈采样脚（`PD5` 放电、`PD6`=A6）。
 *   ⇒ 所有固件**必须**在 `link_tx_init()` 之前调 `link_tx_mask(1u << PIN_TX)`，只驱动 PD2 ✓
 *   （丢掉了「7 只 PD 一起驱动」那个冗余办法，换 USART1/ADC 更值 ✓）*/
#define PIN_TX_SOLO   (1u << PIN_TX)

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

/* ── 应用区（常量在上面的「烧写粒度」那块，按芯片分档）──
 * 沿革（V003）：bootloader 2 KB → 4 KB → 6 KB → **8 KB**（2026-12-21，`chain-node.hex` 只剩 52 B 才让的）
 * ⇒ APP_BASE 0x2000、元数据页 0x3FC0（16 K 的最后一页）。
 * V006（★ 2026-12-29）：bootloader **16 KB**（`ld/ch32v006_boot.ld`）⇒ APP_BASE **0x4000**、
 *   元数据页 **0xF700**（62 K = 0xF800 的最后一页 = 256 B 一页）。app 区 = 0x4000…0xF6FF（≈ 45.75 K）。
 * ★ APP_BASE 必须 **1 KB 对齐**（`mtvec` 的要求）✓ —— 与 `ld/ch32v003_app.ld` / `ld/ch32v006_app.ld` 的 ORIGIN 一致
 * ⚠ **动了 APP_BASE ⇒ 节点 bootloader 与 app 两个都要重烧**（镜像搬家，老 app 位置就找不到了）
 *   见 README §5.3 */

/* ── 时间基准（SYSTICK_CNTL 实测 ≈1 MHz ⇒ 1 tick ≈ 1 µs）── */
void chain_clock_init(void);

/* ── 物理层 ＋ 帧层 ── */
void link_tx_init(void);
void link_tx_mask(uint32_t mask);  /* ★ 2026-12-20：换 TX 掩码（默认 PIN_TX_MASK）；`PIN_TX_SOLO` = 只 PD2 */
void link_rx_init(uint32_t pin);   /* 把 `pin`（0…7 = PC0…PC7）设成 RX 脚 ✓ */
/* ★ 反向时隙（§4.4 的台架简化版）：TX 脚让出总线 / RX 脚开漏拉低再放开 */
void link_tx_release(void);        /* 所有 TX 脚 → 输入上拉（总线交给下游）*/
void link_rx_low(int on);          /* on=1：RX 脚开漏拉低；on=0：放开成输入上拉 */
/* ★ 2026-12-21（抓包 12）：RX 线现在是不是被拉低（= 主控正在发帧）—— 给「后台量线圈」当打断信号 ✓ */
int  link_rx_is_low(void);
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
