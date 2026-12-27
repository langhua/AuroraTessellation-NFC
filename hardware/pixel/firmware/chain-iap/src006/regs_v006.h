/*
 * regs_v006.h —— **CH32V006F8U7** 用到的寄存器（从 `min-bringup/src/regs.h` 那份 CH32V003 的抄来，
 *                 逐条对过 —— 见下）
 *
 * ★★ 2026-12-22：换芯片（CH32V003 → CH32V006）要核的就这些，结论是 **基本一模一样**：
 *   · 存储器映射 **同 CH32V003**（核对自 ch32fun `ch32fun/ch32x00xhw.h`，它这份头就写着
 *     "supports the CH32V00X and CH32M00X family"）：PERIPH_BASE 0x40000000、APB2 +0x10000、
 *     AHB +0x20000 ⇒ GPIOA 0x40010800 / GPIOC 0x40011000 / GPIOD 0x40011400 / ADC1 0x40012400 /
 *     RCC 0x40021000 / FLASH_R 0x40022000 **全同** ✓
 *   · GPIO 结构同（CFGLR 0x00 / CFGHR 0x04 / INDR 0x08 / OUTDR 0x0C / BSHR 0x10 / BCR 0x14）✓
 *     CFGLR 里每根脚 4 位、MODE/CNF 编码同 ✓
 *   · RCC 结构同（APB2PCENR 0x18 / APB1PCENR 0x1C / RSTSCKR 0x24）✓，位也同
 *     （IOPC 0x10 / IOPD 0x20 / ADC1 0x200 / SPI1 0x1000）✓
 *   · ADC 结构同（STATR 0x00 / CTLR1 0x04 / CTLR2 0x08 / SAMPTR1 0x0C / SAMPTR2 0x10 /
 *     RSQR1 0x2C / RSQR3 0x34 / RDATAR 0x4C）✓ 位也同（CTLR2 的 ADON 1 / CAL 4 / RSTCAL 8 /
 *     SWSTART 0x400000）✓ SAMPTR2 的 SMP0..SMP7 = 通道 0…7（SMP6 在 bit18）✓ —— 和 CH32V003
 *     一样 ⇒ `rc.c` 那句 `ADC1_SAMPTR2 = (… & ~(7<<18)) | (7<<18)` 原样能用 ✓
 *   · 引脚：PD6 = **A6**（ADC_IN6，线圈包络）、PD5 = A5（放电）、PC6 = LED、PC1 = 链 DATA_IN、
 *     PD2 = 链 DATA_OUT、PD1 = SWIO ✓（`CH32V006DS0` 引脚表：`PD6/…/A6`、`PD5/…/A5`）
 *   · 内核是青稞 **V2C（RV32EmC）**，但 ch32fun 给 CH32V006 编的也是 `-march=rv32ec -mabi=ilp32e`
 *     （见 `ch32fun.mk`）⇒ 编译选项**不用改**（rv32ec 是 rv32emc 的子集 ✓）
 *
 * ⚠ **不一样的地方**：
 *   1. **Flash 页 = 256 B**（CH32V006DS0：`tprog_page 页（256 字节）`；CH32V003 是 64 B）
 *      ⇒ `chain.h` 的 `CH_PAGE 64` 那套 **IAP 写 Flash 在 V006 上不成立** ⇒ 这一版 **不做 IAP**
 *      （`flashw.c` 里 `CHIP_V006` 走空壳；节点照常答 `READV`、照样采样，只是不能「链上刷机」）
 *   2. **`TICKS_PER_MS` 要重新标**（CH32V003 那个 1000 是拿逻辑分析仪量的）
 *      ⇒ 先按 1000 编；上机后拿逻辑分析仪量链上位宽（应 4 / 16 / 26 µs）不对再改
 *   3. 复位后系统时钟同样是 **HSI 24 MHz**（DS：「系统时钟源 HSI 默认开启…复位后内部 24MHz 的
 *      RC 振荡器作为默认的 CPU 时钟」）⇒ 和 CH32V003 一样，不用配 PLL ✓
 *   4. 中断向量表更长（有 DMA / TIM3 / USART2…）—— 本固件**不开任何中断**，全部 trap ✓
 *
 * 下面 = `min-bringup/src/regs.h` 那份 CH32V003 的内容（实测记录留在注释里，那是标定依据）。
 */
#ifndef PIXEL_REGS_V006_H
#define PIXEL_REGS_V006_H

#include <stdint.h>

#define REG32(a) (*(volatile uint32_t *)(a))
#define REG16(a) (*(volatile uint16_t *)(a))

/* ── 存储器映射（与 CH32V003 相同，见文件头）── */
#define FLASH_R_BASE   0x40022000u
#define RCC_BASE       0x40021000u
#define GPIOA_BASE     0x40010800u
#define GPIOC_BASE     0x40011000u
#define GPIOD_BASE     0x40011400u
#define ADC1_BASE      0x40012400u
#define SPI1_BASE      0x40013000u

/* ── RCC ── */
#define RCC_CTLR       REG32(RCC_BASE + 0x00)
#define RCC_CFGR0      REG32(RCC_BASE + 0x04)
#define RCC_APB2PCENR  REG32(RCC_BASE + 0x18)
#define RCC_APB1PCENR  REG32(RCC_BASE + 0x1C)
#define RCC_RSTSCKR    REG32(RCC_BASE + 0x24)

/* RCC_RSTSCKR 位（复位原因）*/
#define RCC_RSTSCKR_RMVF     0x01000000u
#define RCC_RSTSCKR_PINRSTF  0x04000000u
#define RCC_RSTSCKR_PORRSTF  0x08000000u
#define RCC_RSTSCKR_SFTRSTF  0x10000000u
#define RCC_RSTSCKR_IWDGRSTF 0x20000000u
#define RCC_RSTSCKR_WWDGRSTF 0x40000000u
#define RCC_RSTSCKR_ADCRSTF  0x00800000u  /* bit23: ADC 复位标志 */
#define RCC_RSTSCKR_OPCMRSTF 0x02000000u  /* bit25: OPA/CMP 复位标志 */

/* EXTEN（0x40023800）：LOCKUP 复位（CH32V006 独有；LKUPEN 复位默认=1） */
#define EXTEN_BASE           0x40023800u
#define EXTEN_CTR            REG32(EXTEN_BASE + 0x00u)
#define EXTEN_LOCKUP_EN      0x00000040u  /* bit6 */
#define EXTEN_LOCKUP_RSTF    0x00000080u  /* bit7: CPU lockup 复位标志 */

/* RCC_APB2PCENR 位 */
#define RCC_APB2EN_AFIO    0x00000001u
#define RCC_APB2EN_IOPA    0x00000004u
#define RCC_APB2EN_IOPC    0x00000010u
#define RCC_APB2EN_IOPD    0x00000020u
#define RCC_APB2EN_ADC1    0x00000200u
#define RCC_APB2EN_SPI1    0x00001000u

/* ── FLASH ── */
#define FLASH_ACTLR    REG32(FLASH_R_BASE + 0x00)

/* ── GPIO ── */
#define GPIOA_CFGLR    REG32(GPIOA_BASE + 0x00)
#define GPIOC_CFGLR    REG32(GPIOC_BASE + 0x00)
#define GPIOD_CFGLR    REG32(GPIOD_BASE + 0x00)
#define GPIOD_OUTDR    REG32(GPIOD_BASE + 0x0C)
#define GPIOD_INDR     REG32(GPIOD_BASE + 0x08)
#define GPIOD_BSHR     REG32(GPIOD_BASE + 0x10)
#define GPIOD_BCR      REG32(GPIOD_BASE + 0x14)
#define GPIOC_INDR     REG32(GPIOC_BASE + 0x08)
#define GPIOC_BSHR     REG32(GPIOC_BASE + 0x10)
#define GPIOC_BCR      REG32(GPIOC_BASE + 0x14)

#define GPIO_CFG_SHIFT(pin)   (4u * (pin))
#define GPIO_CFG_ANALOG       0x0u
#define GPIO_CFG_IN_PU        0x8u
/* ★★ 2026-12-24（`-13.sr` + WCH EVT `ch32v00X_gpio.h` 核出来的）：**CH32V006 的输出档只有 30 MHz 一档**
 *   （`GPIO_Speed_30MHz = 1`）⇒ 输出 nibble = `CNF<<2 | 01`：推挽 **0x1**、开漏 **0x5**、AF_PP 0x9、AF_OD 0xD。
 *   我们原来照 CH32V003 写的 0x6 / 0x2 / 0x3 / 0xB（MODE=10/11）**在 006 上无效**：
 *   · 写 0x6（开漏）→ 读回 **0x4**（浮空输入）⇒ **`link_rx_low(1)` 拉不动 DATA 线**（反向永远没人答 ✗）
 *   · 写 0x3（推挽）→ 读回 **0x1**（推挽）⇒ LED 照常亮（所以一直没露馅）
 *   · `rc_low()` 的 PD5 放电脚也是 0x6 ⇒ 在 006 上**根本没放电**（读数一直靠 D4 漏电那点电平）
 *   ⇒ 这一版全改成 006 的编码 ✓（名字沿用旧名，调用处不用动）*/
#define GPIO_CFG_OUT_OD_2M    0x5u     /* 开漏（006 只有 30 MHz 一档）*/
#define GPIO_CFG_OUT_PP_2M    0x1u     /* 推挽 */
#define GPIO_CFG_OUT_PP_50M   0x1u     /* 推挽（006 只有 30 MHz 一档）*/
#define GPIO_CFG_AF_PP_50M    0x9u     /* 复用推挽 */

/* ── SysTick（QingKe V2 核心自带，0xE000F000；CTLR bit0 = STRE、bit1 = STCLK）──
 * ⚠⚠ **CH32V006 的计数口径还没实测**：下面 1000 是 CH32V003 上量出来的（1 tick ≈ 1 µs）。
 *    上机后拿逻辑分析仪量链上位宽（'0' 应 4 µs、'1' 16 µs、起始 26 µs，见 `chain.h`），
 *    不对就改 `TICKS_PER_MS` —— 链协议**全靠它**（`link.c` 的位宽 / `node_boot.c` 的反向窗口
 *    都是 `SYSTICK_CNTL` 的 tick 数当 µs 用）*/
#define SYSTICK_CTLR   REG32(0xE000F000u)
#define SYSTICK_SR     REG32(0xE000F004u)
#define SYSTICK_CNTL   REG32(0xE000F008u)

#define TICKS_PER_MS 1000u              /* ★ V006 待标（先照 V003 的实测值）*/

static inline void delay_us(uint32_t us)
{
    uint32_t t0;
    uint32_t guard = 4000u;

    SYSTICK_CTLR = 1u;
    t0 = SYSTICK_CNTL;
    while (SYSTICK_CNTL == t0 && --guard) {
        __asm__ volatile("nop");
    }
    if (guard == 0u) {              /* 计数不动 ⇒ 空循环兜底 */
        uint32_t n = us * 4u;
        while (n--) {
            __asm__ volatile("nop");
        }
        return;
    }
    t0 = SYSTICK_CNTL;
    while ((uint32_t)(SYSTICK_CNTL - t0) < us) {
    }
}

static inline void delay_ms(uint32_t ms)
{
    uint32_t ticks = ms * TICKS_PER_MS;
    uint32_t t0;
    uint32_t guard = 4000u;

    SYSTICK_CTLR = 1u;
    t0 = SYSTICK_CNTL;
    while (SYSTICK_CNTL == t0 && --guard) {
        __asm__ volatile("nop");
    }
    if (guard == 0u) {
        uint32_t n = ms * 4800u;
        while (n--) {
            __asm__ volatile("nop");
        }
        return;
    }
    t0 = SYSTICK_CNTL;
    while ((uint32_t)(SYSTICK_CNTL - t0) < ticks) {
    }
}

/* ── ADC1 ── */
#define ADC1_STATR     REG32(ADC1_BASE + 0x00)
#define ADC1_CTLR1     REG32(ADC1_BASE + 0x04)
#define ADC1_CTLR2     REG32(ADC1_BASE + 0x08)
#define ADC1_SAMPTR1   REG32(ADC1_BASE + 0x0C)
#define ADC1_SAMPTR2   REG32(ADC1_BASE + 0x10)
#define ADC1_WDHTR     REG32(ADC1_BASE + 0x24)
#define ADC1_WDLTR     REG32(ADC1_BASE + 0x28)
#define ADC1_RSQR1     REG32(ADC1_BASE + 0x2C)
#define ADC1_RSQR2     REG32(ADC1_BASE + 0x30)
#define ADC1_RSQR3     REG32(ADC1_BASE + 0x34)
#define ADC1_RDATAR    REG32(ADC1_BASE + 0x4C)

#define ADC_STATR_EOC       0x00000002u
#define ADC_CTLR2_ADON      0x00000001u
#define ADC_CTLR2_CAL       0x00000004u
#define ADC_CTLR2_RSTCAL    0x00000008u
#define ADC_CTLR2_SWSTART   0x00400000u

#define ADC_SMPT_241CYCLES  7u

#endif /* PIXEL_REGS_V006_H */
