/*
 * regs.h —— 主板主控 U2（nanoCH32V203 = CH32V203C8T6）用到的寄存器
 *
 * 口径同 `../min-bringup/src/regs.h`：**不用 WCH SDK**，只写这一版真要用的寄存器。
 * 地址/位定义来自 EVT 的 `ch32v20x.h`（`doc/EVT/EXAM/SRC/Peripheral/inc/`）与
 * `CH32V20x_30xRM_cn.PDF`：
 *   APB1 = 0x4000_0000 ｜ APB2 = 0x4001_0000 ｜ AHB = 0x4002_0000
 *   GPIOA = 0x4001_0800 ｜ SPI1 = 0x4001_3000 ｜ USART1 = 0x4001_3800 ｜ RCC = 0x4002_1000
 *
 * ★ 时钟：**不配 PLL** —— 复位后 SYSCLK = HSI 8 MHz ⇒ SPI1 = PCLK2/2 = 4 MHz
 *   （`SPI_CTLR1_BR_DIV2`）。等屏点亮了再上 PLL 提速（见 README 下一步）。
 */
#ifndef REGS_H
#define REGS_H

#include <stdint.h>

#define REG32(a)   (*(volatile uint32_t *)(a))
#define REG16(a)   (*(volatile uint16_t *)(a))

/* ── RCC ──────────────────────────────────────────────────────────────────── */
#define RCC_BASE        0x40021000u
#define RCC_CTLR        REG32(RCC_BASE + 0x00)   /* bit0 HSION ｜ bit1 HSIRDY ｜ bit24 PLLON */
#define RCC_CFGR0       REG32(RCC_BASE + 0x04)   /* bit1:0 SW ｜ bit3:2 SWS */
#define RCC_APB2PCENR   REG32(RCC_BASE + 0x18)

#define RCC_APB2EN_AFIO     (1u << 0)
#define RCC_APB2EN_IOPA     (1u << 2)
#define RCC_APB2EN_SPI1     (1u << 12)
#define RCC_APB2EN_USART1   (1u << 14)

/* ── GPIOA（STM32F1 那套 CFGLR/CFGHR + MODE/CNF 的排法，WCH 照抄）──────────── */
#define GPIOA_BASE      0x40010800u
#define GPIOA_CFGLR     REG32(GPIOA_BASE + 0x00)   /* pin 0…7，每脚 4 bit */
#define GPIOA_CFGHR     REG32(GPIOA_BASE + 0x04)   /* pin 8…15 */
#define GPIOA_INDR      REG32(GPIOA_BASE + 0x08)
#define GPIOA_OUTDR     REG32(GPIOA_BASE + 0x0C)
#define GPIOA_BSHR      REG32(GPIOA_BASE + 0x10)   /* 写 1 置高 */
#define GPIOA_BCR       REG32(GPIOA_BASE + 0x14)   /* 写 1 置低 */

#define GPIO_CFG_OUT_PP_50M   0x3u   /* MODE=11 CNF=00 ⇒ 推挽输出 50 MHz */
#define GPIO_CFG_AF_PP_50M    0xBu   /* MODE=11 CNF=10 ⇒ 复用推挽 50 MHz */
#define GPIO_CFG_IN_FLOAT     0x4u   /* MODE=00 CNF=01 ⇒ 浮空输入 */

/* ── SPI1（寄存器是 16 位的；偏奇数地址的 0x02 那半是保留）────────────────── */
#define SPI1_BASE       0x40013000u
#define SPI1_CTLR1      REG16(SPI1_BASE + 0x00)
#define SPI1_CTLR2      REG16(SPI1_BASE + 0x04)
#define SPI1_STATR      REG16(SPI1_BASE + 0x08)
#define SPI1_DATAR      REG16(SPI1_BASE + 0x0C)

#define SPI_CTLR1_CPHA      0x0001u
#define SPI_CTLR1_CPOL      0x0002u
#define SPI_CTLR1_MSTR      0x0004u
#define SPI_CTLR1_BR_DIV2   0x0000u   /* BR[2:0] = 000 ⇒ fPCLK2 / 2 */
#define SPI_CTLR1_BR_DIV4   0x0008u
#define SPI_CTLR1_BR_DIV8   0x0010u
#define SPI_CTLR1_SPE       0x0040u   /* 外设使能 */
#define SPI_CTLR1_LSBFIRST  0x0080u
#define SPI_CTLR1_SSI       0x0100u   /* SSM=1 时它就是 NSS 电平 ⇒ 主模式必须给 1 */
#define SPI_CTLR1_SSM       0x0200u   /* 软件管 NSS（不用 PA4 那只硬件 NSS）*/
#define SPI_CTLR1_DFF       0x0800u   /* 1 = 16 位一帧；我们发 8 位 ⇒ 清 0 */

#define SPI_STATR_RXNE      0x0001u
#define SPI_STATR_TXE       0x0002u
#define SPI_STATR_OVR       0x0040u
#define SPI_STATR_BSY       0x0080u

/* ── SysTick（QingKe 核自带，基址 0xE000F000；结构照 `core_riscv.h` 的 SysTick_Type）──
 *   CTLR bit0 = STRE（计数使能）｜bit4 = MODE（**比较/重装模式**）｜bit5 = 自动重装
 *   SR   bit0 = CNTIF（到比较值）｜CNT = 当前值（64 位）｜CMP = 比较值（64 位，0x10 起）
 *
 * ★ 用法照 WCH 自己的 `doc/EVT/EXAM/SRC/Debug/debug.c`（Delay_Us / Delay_Ms）：
 *     `p_us = SystemCoreClock / 8000000` ⇒ 比较值 = 微秒数 × (SYSCLK/8 MHz)
 *     —— 也就是 **SysTick 的计数频率 = SYSCLK/8**（8 MHz ⇒ 1 MHz ⇒ 1 ms = 1000 ✓）。
 *   为什么不自己读 CNT 做"空跑计数"：`../min-bringup`（CH32V003）实测过那种用法
 *   拿到的不是 HCLK、也不是 HCLK/8（是 HCLK/24）✗；WCH 这套比较模式是官方例程在
 *   一样的内核上跑出来的口径 ⇒ 照抄它最稳 ✓
 */
#define SYSCLK_HZ       8000000u

#define SYSTICK_CTLR    REG32(0xE000F000u)
#define SYSTICK_SR      REG32(0xE000F004u)
#define SYSTICK_CMP     (*(volatile uint64_t *)0xE000F010u)

static inline void delay_ticks(uint32_t n)
{
    uint32_t guard = 4000000u;

    SYSTICK_SR &= ~1u;
    SYSTICK_CMP = (uint64_t)n;
    SYSTICK_CTLR |= (1u << 4);          /* 比较模式 */
    SYSTICK_CTLR |= (1u << 5) | 1u;     /* 自动重装 + 开跑 */
    while (!(SYSTICK_SR & 1u) && --guard) {
    }
    SYSTICK_CTLR &= ~1u;
}

static inline void delay_us(uint32_t us)
{
    delay_ticks(us * (SYSCLK_HZ / 8000000u));
}

static inline void delay_ms(uint32_t ms)
{
    delay_ticks(ms * (SYSCLK_HZ / 8000u));
}

/* ── GPIO 小工具（只碰 GPIOA 的 pin 0…7 ⇒ 全在 CFGLR 里）──────────────────── */
static inline void gpioa_cfg(uint32_t pin, uint32_t nibble)
{
    uint32_t sh = 4u * pin;

    GPIOA_CFGLR = (GPIOA_CFGLR & ~(0xFu << sh)) | ((nibble & 0xFu) << sh);
}

static inline void gpioa_high(uint32_t pin) { GPIOA_BSHR = (1u << pin); }
static inline void gpioa_low(uint32_t pin)  { GPIOA_BCR  = (1u << pin); }

#endif /* REGS_H */
