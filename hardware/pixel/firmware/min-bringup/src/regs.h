/*
 * regs.h —— CH32V003F4U6 用到的寄存器（只写本固件需要的那些）
 *
 * ★ 这里**不引用 WCH SDK**：地址与位定义都照
 *   ① 数据手册 `CH32V003DS0.PDF`（V1.8）
 *   ② MounRiver Studio 2 自带 EVT 里的 `ch32v00x.h` / `ch32v00x_adc.c` / `ch32v00x_rcc.h`
 *      （只用来核对数值，不拷代码）
 *   核对记录见同目录 README「数字从哪来」。
 */
#ifndef PIXEL_REGS_H
#define PIXEL_REGS_H

/* ★★ 2026-12-22：换芯片（CH32V003 → **CH32V006F8U7**）—— `-DCHIP_V006` 时整份换成
 *   `chain-iap/src006/regs_v006.h`（用 `-Isrc006` 找到它）。那份是照这份抄的，差别只 4 处
 *   （Flash 页 256 B 不做 IAP / TICKS_PER_MS 待标 / 中断表更长 / 内核 V2C）—— 详见它的文件头 ✓
 *   ⇒ 这一份 CH32V003 的内容**一个字没动**，只是包进 `#else` ✓ */
#ifdef CHIP_V006
#include "regs_v006.h"
#else

#include <stdint.h>

#define REG32(a) (*(volatile uint32_t *)(a))
#define REG16(a) (*(volatile uint16_t *)(a))

/* ── 存储器映射（ch32v00x.h：PERIPH_BASE=0x40000000、APB2=+0x10000、AHB=+0x20000）── */
#define FLASH_R_BASE   0x40022000u          /* AHBPERIPH_BASE + 0x2000 */
#define RCC_BASE       0x40021000u          /* AHBPERIPH_BASE + 0x1000 */
#define GPIOA_BASE     0x40010800u          /* APB2PERIPH_BASE + 0x0800 */
#define GPIOC_BASE     0x40011000u          /* APB2PERIPH_BASE + 0x1000 */
#define GPIOD_BASE     0x40011400u          /* APB2PERIPH_BASE + 0x1400 */
#define ADC1_BASE      0x40012400u          /* APB2PERIPH_BASE + 0x2400 */
#define SPI1_BASE      0x40013000u          /* APB2PERIPH_BASE + 0x3000 */

/* ── RCC（结构照 RCC_TypeDef）── */
#define RCC_CTLR       REG32(RCC_BASE + 0x00)
#define RCC_CFGR0      REG32(RCC_BASE + 0x04)
#define RCC_APB2PCENR  REG32(RCC_BASE + 0x18)
#define RCC_APB1PCENR  REG32(RCC_BASE + 0x1C)   /* 2026-12-18：TIM2 的时钟使能在这儿 ✓ */
#define RCC_RSTSCKR    REG32(RCC_BASE + 0x24)   /* ★ 2026-12-22：复位原因（RCC_TypeDef 第 10 个字）*/

/* RCC_RSTSCKR 位（ch32v00x.h：RCC_FLAG_*）—— 读出来就知道「上一次怎么复位的」✓ */
#define RCC_RSTSCKR_RMVF     0x01000000u  /* 写 1 清掉下面这些标志 */
#define RCC_RSTSCKR_PINRSTF  0x04000000u  /* 外部复位脚（NRST）*/
#define RCC_RSTSCKR_PORRSTF  0x08000000u  /* 上电 / 掉电（POR/PDR）*/
#define RCC_RSTSCKR_SFTRSTF  0x10000000u  /* 软件复位 */
#define RCC_RSTSCKR_IWDGRSTF 0x20000000u  /* ★ 独立看门狗（IWDG）*/
#define RCC_RSTSCKR_WWDGRSTF 0x40000000u  /* 窗口看门狗（WWDG）*/

/* RCC_APB1PCENR 位（ch32v00x.h：RCC_APB1Periph_TIM2） */
#define RCC_APB1EN_TIM2    0x00000001u

/* RCC_APB2PCENR 位（ch32v00x_rcc.h：RCC_APB2Periph_*） */
#define RCC_APB2EN_AFIO    0x00000001u
#define RCC_APB2EN_IOPA    0x00000004u
#define RCC_APB2EN_IOPC    0x00000010u
#define RCC_APB2EN_IOPD    0x00000020u
#define RCC_APB2EN_ADC1    0x00000200u
#define RCC_APB2EN_SPI1    0x00001000u

/* ── FLASH（结构照 FLASH_TypeDef：ACTLR 是第 0 个字）── */
#define FLASH_ACTLR    REG32(FLASH_R_BASE + 0x00)

/* ── GPIO（结构照 GPIO_TypeDef；CH32V003 每个口只有 8 根脚 ⇒ 只有 CFGLR）── */
#define GPIOA_CFGLR    REG32(GPIOA_BASE + 0x00)
#define GPIOC_CFGLR    REG32(GPIOC_BASE + 0x00)
#define GPIOD_CFGLR    REG32(GPIOD_BASE + 0x00)

/* ★ 2026-11-10 ✓：PD5（RC 节点的**放电脚**）需要 OUTDR/BSHR/BCR —— 与 GPIOC 同一套偏移 ✓ */
#define GPIOD_OUTDR    REG32(GPIOD_BASE + 0x0C)
#define GPIOD_INDR     REG32(GPIOD_BASE + 0x08)   /* 2026-12-17：反向时隙要读 PD2 那根线的电平 ✓ */
#define GPIOD_BSHR     REG32(GPIOD_BASE + 0x10)
#define GPIOD_BCR      REG32(GPIOD_BASE + 0x14)

/* 位设置/清除寄存器（CH32V00x：BSHR 0x10 置位、BCR 0x14 清零）——
 * 只给 src/probe.c（探针版）用：PC6 当普通输出 ✓ */
#define GPIOC_INDR     REG32(GPIOC_BASE + 0x08)
#define GPIOC_BSHR     REG32(GPIOC_BASE + 0x10)
#define GPIOC_BCR      REG32(GPIOC_BASE + 0x14)

/* CFGLR 里每根脚 4 位：低 2 位 = MODE，高 2 位 = CNF；脚 n 在 bit[4n+3:4n] */
#define GPIO_CFG_SHIFT(pin)   (4u * (pin))
/* 常用组合（MODE: 00=输入 10=输出2MHz 11=输出50MHz；CNF 在输入时: 00=模拟 01=浮空 10=上下拉；在输出时: 00=推挽 10=复用推挽） */
#define GPIO_CFG_ANALOG       0x0u   /* MODE=00 CNF=00 ⇒ 模拟输入 */
#define GPIO_CFG_IN_PU        0x8u   /* MODE=00 CNF=10 ⇒ **输入上拉**（反向时隙让出总线／空闲拉高 ✓）*/
#define GPIO_CFG_OUT_OD_2M    0x6u   /* MODE=10 CNF=01 ⇒ **开漏**输出 2 MHz（PD5 放电用 ✓）*/
#define GPIO_CFG_OUT_PP_2M    0x2u   /* MODE=10 CNF=00 ⇒ 推挽输出 2 MHz */
#define GPIO_CFG_OUT_PP_50M   0x3u   /* MODE=11 CNF=00 ⇒ 推挽输出 50 MHz */
#define GPIO_CFG_AF_PP_50M    0xBu   /* MODE=11 CNF=10 ⇒ 复用推挽 50 MHz */

/* ── TIM2 ＋ PFIC —— 只给 `two.c` 的「WFI 睡眠唤醒」用（2026-12-18 ✓）
 *   为什么用 TIM2 不用 SysTick：SysTick 被 `delay_ms()` 当时基（下面那一节）——
 *   给它开「中断 / 自动重装」会把 `delay_ms()` 的计数弄乱 ✗ ⇒ 另找一个定时器。
 *   TIM2：基址 0x40000000（APB1）；时钟 = PCLK1 = HCLK = 24 MHz（不配 PLL）✓
 *   寄存器偏移照 `TIM_TypeDef`（ch32v00x.h）：CTLR1 0x00、DMAINTENR 0x0C、
 *     INTFR 0x10、SWEVGR 0x14、CNT 0x24、PSC 0x28、ATRLR 0x2C。
 *   IRQn = **38**（ch32v00x.h 的 TIM2_IRQn）⇒ PFIC 的 IENR[1]（32..63）bit6
 *     ⇒ 地址 0xE000E100 + 4 = **0xE000E104**（`core_riscv.h` 的 `NVIC->IENR[IRQn>>5]`）✓
 */
#define TIM2_BASE      0x40000000u
#define TIM2_CTLR1     REG16(TIM2_BASE + 0x00)
#define TIM2_DMAINTENR REG16(TIM2_BASE + 0x0C)
#define TIM2_INTFR     REG16(TIM2_BASE + 0x10)
#define TIM2_SWEVGR    REG16(TIM2_BASE + 0x14)
#define TIM2_CNT       REG16(TIM2_BASE + 0x24)
#define TIM2_PSC       REG16(TIM2_BASE + 0x28)
#define TIM2_ATRLR     REG16(TIM2_BASE + 0x2C)

#define TIM_CEN        0x0001u   /* CTLR1.CEN：开计数器 */
#define TIM_UIE        0x0001u   /* DMAINTENR.UIE：更新中断使能 */
#define TIM_UIF        0x0001u   /* INTFR.UIF：更新中断标志（写 0 清）*/
#define TIM_UG         0x0001u   /* SWEVGR.UG：软件产生一次更新事件 */

#define PFIC_IENR1     REG32(0xE000E104u)   /* IRQn 32..63 的中断使能（写 1 有效）*/
#define PFIC_TIM2_BIT  (1u << 6)            /* 38 - 32 = 6 ✓ */

/* ── SysTick（QingKe V2 核心自带，基址 0xE000F000；结构照 ch32v00x.h 的 SysTick_Type）──
 *   CTLR  bit0 = STRE（计数使能）、bit1 = STCLK（0 = HCLK，1 = HCLK/8）
 *   SR    bit0 = CNTIF（到比较值标志）
 *   CNTL  = 当前计数值（**向上计数**）
 * ★ 本机不配 PLL ⇒ HCLK = HSI = 24 MHz ⇒ **1 ms = 24000 个计数** ✓
 */
#define SYSTICK_CTLR   REG32(0xE000F000u)
#define SYSTICK_SR     REG32(0xE000F004u)
#define SYSTICK_CNTL   REG32(0xE000F008u)

/* ── 毫秒延时（唯一实现，`main.c` / `ws2812_gpio.c` / 各 probe 共用）──
 * ★★ 2026-11-10 改：原来是 `ms × 2000` 次空循环，反汇编一看每圈 **3 条指令**
 *   （`c.nop` / `c.addi` / `c.bne`，见 `_dis` 里 `delay_ms` 的 `10c..110`）
 *   ⇒ 一圈 ≈ 5 个周期（分支占用 3）⇒ 2000 圈只有 **0.4 ms** ⇒ 所有“毫秒”都短了 2–3 倍 ✗。
 *   后果（用户实测）：标定呼吸写在纸上是 0.7 s、实际只有 ~0.25 s ⇒ 看着像“卡在紫色” ✗。
 *   现在**以 SysTick 计数为准**，不再依赖“一条指令几个周期”这种估计 ✓。
 * ★ 兜底：万一计数不动（理论上不会），退回空循环 —— **绝不把程序卡死** ✓。
 *
 * ★★★ 2026-12-08 实测修正：**SysTick 的计数口径不是 HCLK** ✗
 *   用 `stream` 的三帧相位标记量的（`bench_decode.py --marks`，24 MHz 逻辑分析仪，`capture3.sr`）：
 *
 *   | 调用 | 按 24000 tick/ms 应得 | 实测 | 倍数 |
 *   |---|---|---|---|
 *   | `delay_ms(1)`（`ws_latch`）| 1 ms | **24.02 ms** | 24.0× |
 *   | `delay_ms(2)`（放电）| 2 ms | **48.02 ms** | 24.0× |
 *   | `delay_ms(3)`（充电）| 3 ms | **71.98 ms** | 24.0× |
 *
 *   ⇒ 计数实际 ≈ **1 MHz**（24 MHz ÷ 24）⇔ **1 ms = 1000 个计数** ✓
 *   （HCLK 确是 24 MHz ✓ —— 同一份抓包里 WS2812 位宽 `'0'`=0.375 µs / `'1'`=0.75 µs 分毫不错 ✓，
 *     所以不是"主频跑慢了"，而是 SysTick 的计数频率跟手册注释不一致 ✗）
 *   ✗ 别再照 `ch32v00x.h` 写 24000 —— 那会让**所有**毫秒延时慢 24 倍：一次采样 5 ms → **152 ms** ✗、
 *     `main.c` 的零点标定（180 次）→ **3.2 分钟** ✗、滑动窗口 256 点 → 4.6 分钟 ✗。
 *   ★ 验证办法：抓 `stream` 的相位标记，`B1→B2` 应 ≈2 ms、`B2→B3` ≈3 ms、`5A→B1` ≈1 ms ✓
 */
#define TICKS_PER_MS 1000u              /* ★ 实测 ≈1 MHz（不是 HCLK 的 24000 ✗）*/

/* ── 微秒延时（2026-12-14 新增：WS2812 的**帧间复位**要用它 ✓）
 *
 * ★ 为什么需要：这颗 WS2812B 的复位门限 **> 280 µs**，而 `emit()` 连发 4 帧时帧间隔只有
 *   53–56 µs（逻辑分析仪实测 `e1-nofield.sr` / `e2-2cm.sr`）⇒ 4 帧被灯当成**一串连续数据**，
 *   唯一的像素只吃下**第一帧**（遥测标记 `R=0xA5`）⇒ 灯永远显示标记色（无场=刺眼红），
 *   最后一帧（真正的显示色）**一次也没上过灯** ✗。
 *   ⇒ 每帧之间插 **≥300 µs 低电平**，让每帧独立锁存，最后一帧才会留在灯上 ✓
 *
 * ★ 计数口径同 `delay_ms`：**1 µs = 1 个计数**（TICKS_PER_MS = 1000 ⇒ 1 MHz）✓
 */
static inline void delay_us(uint32_t us)
{
    uint32_t t0;
    uint32_t guard = 4000u;

    SYSTICK_CTLR = 1u;
    t0 = SYSTICK_CNTL;
    while (SYSTICK_CNTL == t0 && --guard) {
        __asm__ volatile("nop");
    }
    if (guard == 0u) {              /* 计数不动 ⇒ 空循环兜底（≈6 周期/圈 @24 MHz ⇒ 4 圈/µs）*/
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

    SYSTICK_CTLR = 1u;              /* STRE=1、STCLK=0 ⇒ 计数时钟 = HCLK ✓ */
    t0 = SYSTICK_CNTL;
    while (SYSTICK_CNTL == t0 && --guard) {
        __asm__ volatile("nop");
    }
    if (guard == 0u) {              /* 计数不动 ⇒ 空循环兜底 */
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

/* ── ADC1（结构照 ADC_TypeDef：STATR 0x00、CTLR1 0x04、CTLR2 0x08、
 *        SAMPTR1 0x0C、SAMPTR2 0x10、IOFR1..4 0x14..0x20、WDHTR 0x24、WDLTR 0x28、
 *        RSQR1 0x2C? —— 按 ch32v00x_adc.c 的实际用法，先把偏移核对成下表）──
 *   核对：ADC_RegularChannelConfig 写 `RSQR3/RSQR2/RSQR1`，ADC_GetConversionValue 读 RDATAR。
 */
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

/* ADC 位（ch32v00x_adc.c 里的宏值） */
#define ADC_STATR_EOC       0x00000002u   /* ADC_FLAG_EOC */
#define ADC_CTLR2_ADON      0x00000001u
#define ADC_CTLR2_CAL       0x00000004u
#define ADC_CTLR2_RSTCAL    0x00000008u
#define ADC_CTLR2_SWSTART   0x00400000u   /* 软件启动规则组转换 */

/* 采样时间编码（ch32v00x_adc.h：ADC_SampleTime_3Cycles=0 … 241Cycles=7） */
#define ADC_SMPT_241CYCLES  7u

/* ── SPI1（结构照 SPI_TypeDef：CTLR1 0x00、CTLR2 0x04、STATR 0x08、DATAR 0x0C）── */
#define SPI1_CTLR1     REG16(SPI1_BASE + 0x00)
#define SPI1_CTLR2     REG16(SPI1_BASE + 0x04)
#define SPI1_STATR     REG16(SPI1_BASE + 0x08)
#define SPI1_DATAR     REG16(SPI1_BASE + 0x0C)

#define SPI_CTLR1_CPHA      0x0001u
#define SPI_CTLR1_CPOL      0x0002u
#define SPI_CTLR1_MSTR      0x0004u
#define SPI_CTLR1_BR_DIV4   0x0008u   /* BR[2:0]=001 ⇒ PCLK2/4（SPI_BaudRatePrescaler_4） */
#define SPI_CTLR1_SPE       0x0040u
#define SPI_CTLR1_SSI       0x0100u
#define SPI_CTLR1_SSM       0x0200u   /* SPI_NSS_Soft */

#define SPI_STATR_RXNE      0x0001u
#define SPI_STATR_TXE       0x0002u
#define SPI_STATR_BSY       0x0080u

#endif /* CHIP_V006 */

#endif /* PIXEL_REGS_H */
