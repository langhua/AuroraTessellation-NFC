/*
 * flashw.c —— 自己写自己的 Flash（IAP 的写侧），**照 WCH EVT 的 fast 模式**抄
 *
 * 出处（逐条核过 ✓，见 ../README.md §5）：
 *   · `Peripheral/src/ch32v00x_flash.c`：`FLASH_Unlock_Fast()`（KEYR + MODEKEYR 两次钥匙）、
 *     `FLASH_ErasePage_Fast()`、`FLASH_BufReset()`、`FLASH_BufLoad()`、`FLASH_ProgramPage_Fast()`
 *   · `Peripheral/inc/ch32v00x.h`：寄存器偏移（ACTLR 0x00 / KEYR 0x04 / STATR 0x0C / CTLR 0x10 /
 *     ADDR 0x14 / MODEKEYR 0x24）与位（PAGE_PG 1<<16 / PAGE_ER 1<<17 / BUF_LOAD 1<<18 /
 *     BUF_RST 1<<19 / STRT 1<<6 / FLOCK 1<<15 / LOCK 1<<7 / BSY 1<<0）
 *   · `FLASH_ROM_WRITE()`：buf 复位 → 16 次「写一个字 + BUF_LOAD」→ PAGE_PG + ADDR + STRT
 *   ⇒ 一页 = **64 B**（fast 模式）；擦也是 64 B 一页 ✓
 *
 * ★★ 为什么把这一小段放进 **RAM** 跑（`.ramfunc`）：
 *   擦/写期间 `BSY=1`，而我们的 bootloader **就在同一片 Flash 里**取指 ⇒ 在 Flash 里跑这条路
 *   属于「边写边取指」（社区 `ch32fun` 实测能跑 ✓，但这是踩钢丝）。
 *   WCH 自己的 SWIO 编程算法也是把这段拷到 RAM 里跑的 ✓ ⇒ 照做（代价 = 几十字节 RAM）。
 */
#include "regs.h"
#include "chain.h"

/* ★★ 2026-12-29：**CH32V006 也能写了**（原来这里是空壳，见 git 历史）
 *   两份芯片的 Flash 控制器**寄存器偏移与位全同**（`FLASH_R_BASE 0x40022000`：KEYR 0x04 /
 *   STATR 0x0C / CTLR 0x10 / ADDR 0x14 / MODEKEYR 0x24；PAGE_PG 1<<16 / PAGE_ER 1<<17 /
 *   BUF_LOAD 1<<18 / BUF_RST 1<<19 / STRT 1<<6），**只有页大小不同**：
 *     · CH32V003 = **64 B** 一页 ⇒ 页缓冲 16 个字
 *     · CH32V006 = **256 B** 一页 ⇒ 页缓冲 **64 个字**（`CH_PAGE` 见 `chain.h`，按芯片分档）
 *   依据（逐条核过，2026-12-29 抄自 WCH `ch32v006` EVT）：
 *     `EVT/EXAM/SRC/Peripheral/src/ch32v00X_flash.c` —— `FLASH_Unlock_Fast()`（KEYR×2 ＋ MODEKEYR×2）、
 *     `FLASH_ErasePage_Fast()`（"1page = 256Byte"）、`FLASH_BufReset()` / `FLASH_BufLoad()`、
 *     `FLASH_ProgramPage_Fast()`（"1page = 256Byte"）、`FLASH_ROM_WRITE()`（`size = 64` 个字一轮）；
 *     以及 `EVT/EXAM/FLASH/FLASH_Program/User/main.c`（`Fsize = (256>>2)`）。
 *   ⇒ 代码**只有一处**（不再分 003/006 两套），差的就是 `CH_PAGE/4` 这个字数。
 * ⚠ V006 的 256 B 页 = 擦一页会带走 256 B ⇒ 链上按 64 B 分块、节点攒满一页才写（见 chain.h 的 CH_CHUNK）。*/

#define F_KEYR      REG32(FLASH_R_BASE + 0x04u)
#define F_STATR     REG32(FLASH_R_BASE + 0x0Cu)
#define F_CTLR      REG32(FLASH_R_BASE + 0x10u)
#define F_ADDR      REG32(FLASH_R_BASE + 0x14u)
#define F_MODEKEYR  REG32(FLASH_R_BASE + 0x24u)

#define F_KEY1          0x45670123u
#define F_KEY2          0xCDEF89ABu

/* ★★ 2026-12-17 修：**Flash 控制器只认 `0x08000000` 基址**。
 *   本工程是按 `0x00000000` 链接的（上电别名；`APP_BASE = 0x1000`），但 WCH 的
 *   `ch32v00x_flash.c` 每个函数一进门就先判 `StartAddr >= FLASH_BASE(0x08000000)`
 *   —— 擦/编程的 `ADDR` 和"往页缓冲写一个字"都要给 **0x0800_0000 + 偏移**。
 *   ⇒ 之前传 0x1000：擦/写**静默没干**（`BSY` 立刻放行 ⇒ 看着像 1.2 ms 就干完了），
 *     读回当然还是 0xFF ⇒ `flash_equals` 不过 ⇒ 节点**紫 → 红**、`expect_page` 一直 0
 *     ⇒ 后面 9 页全被当成"页号不对"丢掉（灯只在每帧闪一下白）✓ 和 `-5.sr` 一模一样 */
#define F_ADDR_OFF      0x08000000u

#define F_BSY           0x00000001u
#define F_CTLR_STRT     0x00000040u
#define F_CTLR_LOCK     0x00000080u
#define F_CTLR_FLOCK    0x00008000u
#define F_CTLR_PAGE_PG  0x00010000u
#define F_CTLR_PAGE_ER  0x00020000u
#define F_CTLR_BUF_LOAD 0x00040000u
#define F_CTLR_BUF_RST  0x00080000u

void flash_unlock(void)
{
    F_KEYR = F_KEY1;
    F_KEYR = F_KEY2;
    F_MODEKEYR = F_KEY1;           /* fast（页）模式解锁 */
    F_MODEKEYR = F_KEY2;
}

void flash_lock(void)
{
    F_CTLR |= F_CTLR_FLOCK;
    F_CTLR |= F_CTLR_LOCK;
}

/* 擦掉一页（`CH_PAGE`：V003 64 B / V006 256 B）＋ 写进 `CH_PAGE/4` 个字 ＋ 等忙完。
 * ★ 必须在 RAM 里跑（`.ramfunc`，见文件头）⇒ 这里**不调用任何函数**（只写寄存器）*/
__attribute__((section(".ramfunc"), noinline))
void flash_page_erase_program(uint32_t addr, const uint32_t *words)
{
    uint32_t a = addr + F_ADDR_OFF;          /* ★ 0x0800_0000 基址（见文件头 F_ADDR_OFF）*/
    volatile uint32_t *dst = (volatile uint32_t *)a;
    uint32_t i;

    F_CTLR &= ~(F_CTLR_PAGE_ER | F_CTLR_PAGE_PG);   /* 先把可能残留的模式位清掉（照 WCH 库）*/

    F_CTLR |= F_CTLR_PAGE_ER;      /* ① 擦一页 */
    F_ADDR = a;
    F_CTLR |= F_CTLR_STRT;
    while ((F_STATR & F_BSY) != 0u) {
    }
    F_CTLR &= ~F_CTLR_PAGE_ER;

    F_CTLR |= F_CTLR_PAGE_PG;      /* ② 清页缓冲 */
    F_CTLR |= F_CTLR_BUF_RST;
    while ((F_STATR & F_BSY) != 0u) {
    }

    for (i = 0u; i < (CH_PAGE / 4u); i++) {   /* ③ 装 CH_PAGE/4 个字（16 / 64 个）*/
        dst[i] = words[i];
        F_CTLR |= F_CTLR_BUF_LOAD;
        while ((F_STATR & F_BSY) != 0u) {
        }
    }

    F_ADDR = a;                    /* ④ 写这一页 */
    F_CTLR |= F_CTLR_STRT;
    while ((F_STATR & F_BSY) != 0u) {
    }
    F_CTLR &= ~F_CTLR_PAGE_PG;
}
