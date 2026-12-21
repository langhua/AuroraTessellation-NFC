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
#define RCC_AHBPCENR    REG32(RCC_BASE + 0x14)
#define RCC_APB2PCENR   REG32(RCC_BASE + 0x18)

#define RCC_CTLR_HSION      0x00000001u
#define RCC_CTLR_HSIRDY     0x00000002u
#define RCC_CTLR_HSEON      0x00010000u
#define RCC_CTLR_HSERDY     0x00020000u
#define RCC_CTLR_PLLON      0x01000000u
#define RCC_CTLR_PLLRDY     0x02000000u

#define RCC_CFGR0_SW_PLL    0x00000002u
#define RCC_CFGR0_SWS_PLL   0x00000008u
#define RCC_CFGR0_PPRE1_DIV2 0x00000400u
#define RCC_CFGR0_PLL_SRC_HSE  0x00010000u
#define RCC_CFGR0_PLL_XTPRE    0x00020000u
#define RCC_CFGR0_PLL_MULL_MASK 0x003C0000u
#define RCC_CFGR0_PLL_MULL18    0x003C0000u      /* PLL = 8 MHz × 18 = 144 MHz */
#define RCC_CFGR0_USBPRE_MASK   0x00C00000u
#define RCC_CFGR0_USBPRE_DIV3   0x00800000u      /* USBCLK = PLL / 3 = 48 MHz */

#define RCC_AHBEN_USBFS     (1u << 12)           /* RCC_AHBPeriph_OTG_FS */
#define RCC_APB2EN_AFIO     (1u << 0)
#define RCC_APB2EN_IOPA     (1u << 2)
#define RCC_APB2EN_SPI1     (1u << 12)
#define RCC_APB2EN_USART1   (1u << 14)

/* 系统时钟（Hz）—— 由 `clk_init_144()` 设置；复位后是 HSI 8 MHz ✓（定义在 main.c）*/
extern uint32_t g_sysclk_hz;

/* 上 PLL：HSE 8 MHz × 18 = **144 MHz**（照 WCH `system_ch32v20x.c` 的 SetSysClockTo144），
 * 顺带把 **USBCLK 设成 PLL/3 = 48 MHz**（USBFS 必须 48 MHz，这一条不做 USB 就不工作 ✗）。
 * 返回 1 = 成功；0 = HSE 没起振 / PLL 没锁 / 切不过去（那就留在 8 MHz 的 HSI 上 ⇒ 屏还能亮、
 * USB 不可用）—— ★ 2026-12-21 起 `main.c` 见到 0 就**整屏报错**（`clk_fail_screen()`），不再悄悄跑下去 ✓ */
static inline int clk_init_144(void)
{
    uint32_t guard = 0x10000u;

    RCC_CTLR |= RCC_CTLR_HSEON;
    while (!(RCC_CTLR & RCC_CTLR_HSERDY) && --guard) {
    }
    if (!(RCC_CTLR & RCC_CTLR_HSERDY)) {
        return 0;
    }

    RCC_CFGR0 &= ~((0xFu << 4) | (0x7u << 8) | (0x7u << 11));   /* AHB /1、APB1 /1、APB2 /1 */
    RCC_CFGR0 |= RCC_CFGR0_PPRE1_DIV2;                         /* APB1 = 72 MHz（APB2 = 144）*/
    RCC_CFGR0 &= ~(RCC_CFGR0_PLL_SRC_HSE | RCC_CFGR0_PLL_XTPRE | RCC_CFGR0_PLL_MULL_MASK);
    RCC_CFGR0 |= RCC_CFGR0_PLL_SRC_HSE | RCC_CFGR0_PLL_MULL18;

    RCC_CTLR |= RCC_CTLR_PLLON;
    /* ★ 2026-12-21：这两条原来都是**无界死等** —— PLL 不锁 / 切不过去就卡在这儿，屏上什么都不说 ✗
     *   （用户定：`clk_init_144()` 失败要有提示 ⇒ 现在超时就返回 0，由 `main.c` 的故障屏报信 ✓）*/
    guard = 0x10000u;
    while (!(RCC_CTLR & RCC_CTLR_PLLRDY) && --guard) {
    }
    if (!(RCC_CTLR & RCC_CTLR_PLLRDY)) {
        RCC_CTLR &= ~RCC_CTLR_PLLON;
        return 0;
    }
    RCC_CFGR0 = (RCC_CFGR0 & ~3u) | RCC_CFGR0_SW_PLL;
    guard = 0x10000u;
    while ((RCC_CFGR0 & 0xCu) != RCC_CFGR0_SWS_PLL && --guard) {
    }
    if ((RCC_CFGR0 & 0xCu) != RCC_CFGR0_SWS_PLL) {
        return 0;
    }

    RCC_CFGR0 = (RCC_CFGR0 & ~RCC_CFGR0_USBPRE_MASK) | RCC_CFGR0_USBPRE_DIV3;
    g_sysclk_hz = 144000000u;
    return 1;
}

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
#define GPIO_CFG_IN_PU        0x8u   /* MODE=00 CNF=10 ⇒ 输入上拉（要 OUTDR 那一位置 1）*/
#define GPIO_CFG_IN_PD        0x8u   /* 同上，OUTDR 那一位清 0 ⇒ 下拉 */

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
#define SYSTICK_CTLR    REG32(0xE000F000u)
#define SYSTICK_SR      REG32(0xE000F004u)
#define SYSTICK_CNT     (*(volatile uint64_t *)0xE000F008u)
#define SYSTICK_CMP     (*(volatile uint64_t *)0xE000F010u)

/* ★★ 2026-12-20 实测抓到的坑：**每次延时前必须把 CNT 清零**。
 *   比较模式（MODE=1）是「CNT **恰好等于** CMP」才算到点 —— 不是 ≥。
 *   不清零的话 CNT 只会一路往上走：一旦 CNT 超过了某个 CMP（哪怕只超过一次），
 *   后面所有 ≤ 它的延时**永远不命中** ⇒ 每次都跑满 `guard` 空循环（≈190 ms 固定值）。
 *   症状：`delay_ms(500)` 实测只有 ~190 ms（＋画屏 ~75 ms）⇒ cdc_read.py 里帧周期 268 ms 而不是 574 ms；
 *   屏照常亮、USB 照常通（因为有 guard 兜底），所以特别隐蔽。
 *   照 LiteOS 的 V4A port（`los_timer.c: HalSysTickReload`）：`SysTick->CNT = 0; SysTick->SR = 0;`
 */
static inline void delay_ticks(uint32_t n)
{
    uint32_t guard = 4000000u;

    SYSTICK_CTLR &= ~1u;                /* 停表 */
    SYSTICK_CNT   = 0;                  /* ★ 计数器归零（否则见上面那段）*/
    SYSTICK_SR   &= ~1u;                /* 清 CNTIF */
    SYSTICK_CMP   = (uint64_t)n;
    SYSTICK_CTLR |= (1u << 4);          /* 比较模式 */
    SYSTICK_CTLR |= (1u << 5) | 1u;     /* 自动重装 + 开跑 */
    while (!(SYSTICK_SR & 1u) && --guard) {
    }
    SYSTICK_CTLR &= ~1u;
}

static inline void delay_us(uint32_t us)
{
    delay_ticks(us * (g_sysclk_hz / 8000000u));
}

static inline void delay_ms(uint32_t ms)
{
    delay_ticks(ms * (g_sysclk_hz / 8000u));
}

/* ── EXTEN（AHB 上的"扩展控制"，0x4002_3800）─────────────────────────────────
 * ★★ **D+ 上拉使能在这里**（`EXTEN_USBD_PU_EN` = bit1）—— 光写 USBFS 的 `UC_DEV_PU_EN` **不够** ✗
 *   证据：EVT `USB/USBFS/DEVICE/CompositeKM/.../ch32v20x_usbotg_device.c:277`
 *        `EXTEN->EXTEN_CTR |= EXTEN_USBD_PU_EN;`（就在 USBDeviceInit() 之后）
 *   ⇒ 少了这一句：D+ 不上去 ⇒ 主机看不见设备 ⇒ 屏上状态方块恒黄、`cdc_read.py --ports` 没口
 *   （2026-12-20 踩过：WCH 的 CompatibilityHID 例程里**没有**这一句，我照它抄的 ✗）
 */
#define EXTEN_BASE      0x40023800u
#define EXTEN_CTR       REG32(EXTEN_BASE + 0x00)
#define EXTEN_USBD_LS        (1u << 0)      /* 低速（1.5 Mbps）*/
#define EXTEN_USBD_PU_EN     (1u << 1)      /* ★ USB 设备上拉使能 */

/* ── USBFS（USB 设备控制器，基址 0x5000_0000；结构照 `ch32v20x.h` 的 USBOTG_FS_TypeDef）──
 *   数据缓冲由控制器 **DMA** 搬运：`UEPn_DMA` 存的是**系统 RAM 里的地址** ✓（4 字节对齐）
 */
typedef struct {
    volatile uint8_t  BASE_CTRL;        /* 0x00 */
    volatile uint8_t  UDEV_CTRL;        /* 0x01 */
    volatile uint8_t  INT_EN;           /* 0x02 */
    volatile uint8_t  DEV_ADDR;         /* 0x03 */
    volatile uint8_t  RESERVE0;         /* 0x04 */
    volatile uint8_t  MIS_ST;           /* 0x05 */
    volatile uint8_t  INT_FG;           /* 0x06 */
    volatile uint8_t  INT_ST;           /* 0x07 */
    volatile uint32_t RX_LEN;           /* 0x08 */
    volatile uint8_t  UEP4_1_MOD;       /* 0x0C */
    volatile uint8_t  UEP2_3_MOD;       /* 0x0D */
    volatile uint8_t  UEP5_6_MOD;       /* 0x0E */
    volatile uint8_t  UEP7_MOD;         /* 0x0F */
    volatile uint32_t UEP0_DMA;         /* 0x10 */
    volatile uint32_t UEP1_DMA;         /* 0x14 */
    volatile uint32_t UEP2_DMA;         /* 0x18 */
    volatile uint32_t UEP3_DMA;         /* 0x1C */
    volatile uint32_t UEP4_DMA;         /* 0x20 */
    volatile uint32_t UEP5_DMA;         /* 0x24 */
    volatile uint32_t UEP6_DMA;         /* 0x28 */
    volatile uint32_t UEP7_DMA;         /* 0x2C */
    volatile uint16_t UEP0_TX_LEN;      /* 0x30 */
    volatile uint8_t  UEP0_TX_CTRL;     /* 0x32 */
    volatile uint8_t  UEP0_RX_CTRL;     /* 0x33 */
    volatile uint16_t UEP1_TX_LEN;      /* 0x34 */
    volatile uint8_t  UEP1_TX_CTRL;     /* 0x36 */
    volatile uint8_t  UEP1_RX_CTRL;     /* 0x37 */
    volatile uint16_t UEP2_TX_LEN;      /* 0x38 */
    volatile uint8_t  UEP2_TX_CTRL;     /* 0x3A */
    volatile uint8_t  UEP2_RX_CTRL;     /* 0x3B */
    volatile uint16_t UEP3_TX_LEN;      /* 0x3C */
    volatile uint8_t  UEP3_TX_CTRL;     /* 0x3E */
    volatile uint8_t  UEP3_RX_CTRL;     /* 0x3F */
} USBFS_Type;

#define USBFS           ((USBFS_Type *)0x50000000u)

/* BASE_CTRL */
#define UC_DEV_PU_EN    0x20u           /* 设备使能 + 内部上拉 */
#define UC_INT_BUSY     0x08u           /* 中断挂起期间自动回 busy */
#define UC_DMA_EN       0x01u
/* UDEV_CTRL */
#define UD_PD_DIS       0x80u
#define UD_PORT_EN      0x01u
/* INT_EN */
#define UIE_SUSPEND     0x04u
#define UIE_TRANSFER    0x02u
#define UIE_BUS_RST     0x01u
/* INT_FG */
#define UIF_FIFO_OV     0x10u
#define UIF_SUSPEND     0x04u
#define UIF_TRANSFER    0x02u
#define UIF_BUS_RST     0x01u
/* INT_ST */
#define UIS_IS_SETUP    0x80u
#define UIS_TOG_OK      0x40u
#define UIS_TOKEN_MASK  0x30u
#define UIS_TOKEN_OUT   0x00u
#define UIS_TOKEN_SOF   0x10u
#define UIS_TOKEN_IN    0x20u
#define UIS_TOKEN_SETUP 0x30u
#define UIS_ENDP_MASK   0x0Fu
/* 端点缓冲模式（UEPn_RX_EN / UEPn_TX_EN / UEPn_BUF_MOD）*/
#define UEP1_RX_EN      0x80u
#define UEP1_TX_EN      0x40u
#define UEP2_RX_EN      0x08u
#define UEP2_TX_EN      0x04u
#define UEP3_RX_EN      0x80u
#define UEP3_TX_EN      0x40u
/* UEPn_TX_CTRL / UEPn_RX_CTRL */
#define UEP_AUTO_TOG    0x08u
#define UEP_T_TOG       0x04u
#define UEP_R_TOG       0x04u
#define UEP_T_RES_MASK  0x03u
#define UEP_R_RES_MASK  0x03u
#define UEP_T_RES_ACK   0x00u
#define UEP_T_RES_NAK   0x02u
#define UEP_T_RES_STALL 0x03u
#define UEP_R_RES_ACK   0x00u
#define UEP_R_RES_NAK   0x02u
#define UEP_R_RES_STALL 0x03u

/* ── PFIC（中断使能）──
 *   USBHD_IRQn = **59** ⇒ IENR[1]（IRQn 32…63）bit 27 ⇒ 0xE000E100 + 4 ✓
 *   USART1_IRQn = **53** ⇒ 同一个 IENR[1] 的 bit 21 ✓
 */
#define PFIC_IENR1      REG32(0xE000E104u)
#define USBHD_IRQ_BIT   (1u << (59u - 32u))
#define USART1_IRQ_BIT  (1u << (53u - 32u))

/* ── USART1（0x4001_3800）── U1（CH32V003 链主控）↔ U2 的连线：
 *     PA9  = USART1_TX → U1.PD6
 *     PA10 = USART1_RX ← U1.PD5
 *   ⚠ 这一版固件**只开 RX**（PA9 保持输入）——理由见 usart1.c 的注释（U1 还是 chain-master.hex 时
 *     PD5/PD6 被它当链 TX 推挽驱动，两头一起推会顶牛）。
 */
#define USART1_BASE     0x40013800u
#define USART1_STATR    REG32(USART1_BASE + 0x00)
#define USART1_DATAR    REG32(USART1_BASE + 0x04)
#define USART1_BRR      REG32(USART1_BASE + 0x08)
#define USART1_CTLR1    REG32(USART1_BASE + 0x0C)
#define USART1_CTLR2    REG32(USART1_BASE + 0x10)
#define USART1_CTLR3    REG32(USART1_BASE + 0x14)

#define USART1_STATR_PE    0x0001u
#define USART1_STATR_FE    0x0002u
#define USART1_STATR_NE    0x0004u
#define USART1_STATR_ORE   0x0008u
#define USART1_STATR_IDLE  0x0010u
#define USART1_STATR_RXNE  0x0020u
#define USART1_STATR_TC    0x0040u
#define USART1_STATR_TXE   0x0080u

#define USART1_CTLR1_UE      0x2000u
#define USART1_CTLR1_TXEIE   0x0080u
#define USART1_CTLR1_TCIE    0x0040u
#define USART1_CTLR1_RXNEIE  0x0020u
#define USART1_CTLR1_TE      0x0008u
#define USART1_CTLR1_RE      0x0004u

/* ── GPIO 小工具（pin 0…7 在 CFGLR，pin 8…15 在 CFGHR）────────────────────── */
static inline void gpioa_cfg(uint32_t pin, uint32_t nibble)
{
    uint32_t sh = 4u * pin;

    GPIOA_CFGLR = (GPIOA_CFGLR & ~(0xFu << sh)) | ((nibble & 0xFu) << sh);
}

static inline void gpioa_cfg_hi(uint32_t pin, uint32_t nibble)
{
    uint32_t sh = 4u * (pin - 8u);

    GPIOA_CFGHR = (GPIOA_CFGHR & ~(0xFu << sh)) | ((nibble & 0xFu) << sh);
}

static inline void gpioa_high(uint32_t pin) { GPIOA_BSHR = (1u << pin); }
static inline void gpioa_low(uint32_t pin)  { GPIOA_BCR  = (1u << pin); }

#endif /* REGS_H */
