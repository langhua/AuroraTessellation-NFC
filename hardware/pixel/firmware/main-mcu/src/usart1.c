/*
 * usart1.c —— USART1（PA9 = TX、PA10 = RX），115200 8N1
 *
 * ★★ 为什么这一版**只开 RX、不动 PA9**：
 *   U1（CH32V003）现在烧的还是 `chain-master.hex`，那份固件的 `PIN_TX_MASK`（chain.h）把
 *   **PD0/PD2…PD7 七个脚一起当链 TX 推挽驱动** —— 其中 PD5/PD6 正好就是 U2 的 PA10/PA9 那两根线。
 *   U2 要是把 PA9 也设成复用推挽输出，两边就在同一根线上对顶（中间没有串阻）✗。
 *   ⇒ 这一版只把 PA10 设成输入上拉（收），PA9 保持复位默认的浮空输入（不驱动）。
 *   等 U1 换成「只有 PD2 出链波形 + USART1 从机」的新固件之后，再调 `usart1_tx_enable()` ✓
 *
 * ★ RX 用中断 + 256 B 环形缓冲：主循环 20 ms 一轮，靠轮询 `RXNE` 会丢字节 ✗。
 *   向量表脚标：**USART1_IRQn = 53**（CH32V20x 脚标 == IRQn ✓，见 startup.S）。
 */
#include "regs.h"
#include "usart1.h"

#define RX_RING   256u

static volatile uint8_t  rx_buf[RX_RING];
static volatile uint16_t rx_head;            /* 写指针（中断里动）*/
static volatile uint16_t rx_tail;            /* 读指针（主循环动）*/

volatile uint32_t usart1_rx_cnt;
volatile uint32_t usart1_rx_ovf;

void usart1_init(void)
{
    RCC_APB2PCENR |= RCC_APB2EN_IOPA | RCC_APB2EN_USART1;
    (void)RCC_APB2PCENR;

    /* PA10 = RX：输入上拉（串口空闲是高电平；U1 没接时也不会乱收"0"）*/
    GPIOA_BSHR = (1u << 10);
    gpioa_cfg_hi(10u, GPIO_CFG_IN_PU);

    /* PA9 = TX：**故意不配** —— 见文件头那段（U1 的 PD6 现在在推挽驱动这根线）*/

    USART1_BRR   = g_sysclk_hz / 115200u;                       /* 144 MHz ⇒ 1250 ✓ */
    USART1_CTLR1 = USART1_CTLR1_UE | USART1_CTLR1_RE | USART1_CTLR1_RXNEIE;

    PFIC_IENR1 |= USART1_IRQ_BIT;
    __asm__ volatile("csrs mstatus, 8" ::: "memory");           /* 开全局中断（重复写没事）*/
}

void usart1_tx_enable(void)
{
    gpioa_cfg_hi(9u, GPIO_CFG_AF_PP_50M);
    USART1_CTLR1 |= USART1_CTLR1_TE;
}

void usart1_tx(const uint8_t *buf, unsigned n)
{
    unsigned i;

    for (i = 0; i < n; i++) {
        while (!(USART1_STATR & USART1_STATR_TXE)) {
        }
        USART1_DATAR = buf[i];
    }
    while (!(USART1_STATR & USART1_STATR_TC)) {
    }
}

int usart1_rx_pop(uint8_t *out)
{
    if (rx_tail == rx_head) {
        return 0;
    }
    *out = rx_buf[rx_tail];
    rx_tail = (uint16_t)((rx_tail + 1u) % RX_RING);
    return 1;
}

unsigned usart1_rx_avail(void)
{
    return (unsigned)((rx_head + RX_RING - rx_tail) % RX_RING);
}

/* ── USART1 中断（向量表脚标 53）────────────────────────────────────────────── */
void __attribute__((interrupt)) usart1_isr(void)
{
    uint32_t st = USART1_STATR;

    if (st & USART1_STATR_RXNE) {
        uint8_t b = (uint8_t)USART1_DATAR;
        uint16_t nx = (uint16_t)((rx_head + 1u) % RX_RING);

        if (nx != rx_tail) {
            rx_buf[rx_head] = b;
            rx_head = nx;
            usart1_rx_cnt++;
        } else {
            usart1_rx_ovf++;
        }
    } else if (st & (USART1_STATR_ORE | USART1_STATR_FE | USART1_STATR_NE)) {
        (void)USART1_DATAR;                  /* 读 STATR 再读 DATAR ⇒ 清这几个标志 */
        usart1_rx_ovf++;
    }
}
