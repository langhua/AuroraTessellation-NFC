/*
 * usb_cdc.c —— CH32V203 的 USBFS 设备：最小 CDC-ACM（虚拟串口）
 *
 * ★ 寄存器语义照 WCH EVT 的 `USBFS/DEVICE/CompatibilityHID`（同一个 USBFS 控制器）：
 *     · SETUP 包落在 **EP0 的 DMA 缓冲**里（就是 ep0_buf）
 *     · 每条 UEPn_TX_CTRL / RX_CTRL 的低 2 位 = 应答（ACK/NAK/STALL），bit2 = DATA0/1 翻转
 *     · 中断里 `INT_FG = UIF_TRANSFER` 是**写 1 清**；bus reset 也一样
 * ★ 数据缓冲 = 普通 RAM 数组（4 字节对齐），`UEPn_DMA` 里存的就是它们的**地址** ✓
 * ★ 描述符共 67 字节（config）⇒ 枚举时会被拆成 64 + 3 两包发，EP0 的 IN 中断要接着发 ✗ 别忘了
 */
#include "regs.h"
#include "usb_cdc.h"

/* ── 端点缓冲 ─────────────────────────────────────────────────────────────── */
static volatile uint8_t ep0_buf[64] __attribute__((aligned(4)));
static volatile uint8_t ep1_buf[64] __attribute__((aligned(4)));
static volatile uint8_t ep2_buf[64] __attribute__((aligned(4)));
static volatile uint8_t ep3_buf[64] __attribute__((aligned(4)));

/* 没有 libc：自己给一份，免得 gcc 把字节循环优化成对 memcpy 的调用 */
void *memcpy(void *d, const void *s, unsigned n);
void *memset(void *d, int c, unsigned n);

void *memcpy(void *d, const void *s, unsigned n)
{
    uint8_t *p = (uint8_t *)d;
    const uint8_t *q = (const uint8_t *)s;

    while (n--) {
        *p++ = *q++;
    }
    return d;
}

void *memset(void *d, int c, unsigned n)
{
    uint8_t *p = (uint8_t *)d;

    while (n--) {
        *p++ = (uint8_t)c;
    }
    return d;
}

static void copy_to_ep0(const uint8_t *src, unsigned n)
{
    unsigned i;

    for (i = 0; i < n; i++) {
        ep0_buf[i] = src[i];
    }
}

/* ── 描述符（CDC-ACM：通信接口 + 数据接口，单功能所以不带 IAD）──────────────── */
static const uint8_t dev_desc[] = {
    0x12, 0x01,              /* bLength / DEVICE */
    0x10, 0x01,              /* bcdUSB 1.10 */
    0x02, 0x02, 0x01,        /* class = CDC / ACM / AT */
    0x40,                    /* bMaxPacketSize0 = 64 */
    0x86, 0x1A,              /* idVendor  = 0x1a86 */
    0x21, 0x80,              /* idProduct = 0x8021（自定义；故意避开 CH340 的 0x7523 ✗）*/
    0x00, 0x01,              /* bcdDevice 1.00 */
    /* ★★ 三张字符串**都不给**（2026-12-20 晚）：Windows 读到 iProduct 那张（索引 2）之后
     *   就不往下走了（第 7 个 SETUP，卡死，不重试、不复位）—— 字符串字节本身核对过是对的，
     *   同一段代码对索引 0 也过 ⇒ 干脆不给字符串（都填 0）：主机就不会来问，直接去 SET_CONFIGURATION。
     *   代价：设备在 Windows 里叫「USB 串行设备 (COMx)」而不是 "pixel-main"，对台架无所谓 ✓
     *   （`str_*` 那几张表先留着，等有空再把「字符串到底哪一步不对」查清楚）
     */
    0x00, 0x00, 0x00,        /* iManufacturer / iProduct / iSerialNumber = 没有 */
    0x01                     /* bNumConfigurations */
};

static const uint8_t cfg_desc[] = {
    /* 配置（9）*/
    0x09, 0x02, 67, 0x00, 0x02, 0x01, 0x00, 0x80, 0x32,
    /* ★ 没有 IAD —— 设备类 02 是"单功能 CDC"，配 IAD 就自相矛盾：
     *   2026-12-20 实测：带 IAD 时 Windows 给这个设备算的兼容 ID 是
     *   `USB\Class_02&SubClass_01&Prot_00`（`usbser.inf` 要的是 `...SubClass_02&Prot_01`）
     */
    /* 接口 0：CDC 通信（9）bInterfaceNumber=0 bAlternateSetting=0 bNumEndpoints=1 */
    /*                 ↓bLength   ↓type    ↓num       ↓alt        ↓nEp        ↓class     ↓sub       ↓proto     ↓iStr */
    0x09, 0x04, 0x00, 0x00, 0x01, 0x02, 0x02, 0x01, 0x00,
    0x05, 0x24, 0x00, 0x10, 0x01,        /* Header (bcdCDC 1.10) */
    0x05, 0x24, 0x01, 0x00, 0x01,        /* Call Management：不用，数据接口 = 1 */
    0x04, 0x24, 0x02, 0x02,              /* ACM：支持 Set/Get_Line_Coding 等 */
    0x05, 0x24, 0x06, 0x00, 0x01,        /* Union：主 0 → 从 1 */
    0x07, 0x05, 0x81, 0x03, 0x08, 0x00, 0x10,   /* EP1 IN 中断，8 字节 */
    /* 接口 1：CDC 数据（9）bInterfaceNumber=1 bAlternateSetting=0 bNumEndpoints=2 class=0x0A */
    0x09, 0x04, 0x01, 0x00, 0x02, 0x0A, 0x00, 0x00, 0x00,
    0x07, 0x05, 0x02, 0x02, 0x40, 0x00, 0x00,   /* EP2 OUT 批量，64 字节 */
    0x07, 0x05, 0x83, 0x02, 0x40, 0x00, 0x00    /* EP3 IN  批量，64 字节 */
};

/* ★★ 2026-12-20 晚抓到的**真元凶**：接口 1 那条一开始就少写了一个 `0x00`（bAlternateSetting）
 *   ⇒ 后面所有字段整体前移一格：bNumEndpoints 变成 0x0A、bInterfaceClass 变成 0x00 ✗
 *   接口 0 的 bAlternateSetting 也误写成 1、bNumEndpoints 误写成 2（实际只有 EP1 IN 一根）
 *   ⇒ 主机按 bNumEndpoints=10 往后数端点，读到的全是别的描述符 ⇒ 配置描述符判为非法
 *     ⇒ Windows **不发 SET_CONFIGURATION**（屏上状态方块一直青）、算出的兼容 ID 也是乱的
 *     （`Class_02&SubClass_01&Prot_00`，跟设备描述符的 02/02/01 对不上 —— 就是这个原因）。
 *   字节数由下面这个 assert 钉死；**字段对齐**由 `tools/check_usb_desc.py` 逐字段核（C 的
 *   `_Static_assert` 里不能用数组元素，所以那个检查放在电脑侧）✓
 */
_Static_assert(sizeof cfg_desc == 67, "cfg_desc 的 wTotalLength（第 2/3 字节）要与 sizeof 一致");

_Static_assert(sizeof dev_desc == 18, "dev_desc 必须 18 字节");

static const uint8_t str_lang[] = { 4, 3, 0x09, 0x04 };                  /* 0x0409 en-US */
static const uint8_t str_man[]  = { 16, 3, 'M', 0, 'u', 0, 's', 0, 'e', 0, 'L', 0, 'a', 0, 'b', 0 };
static const uint8_t str_prod[] = { 22, 3, 'p', 0, 'i', 0, 'x', 0, 'e', 0, 'l', 0, '-', 0,
                                    'm', 0, 'a', 0, 'i', 0, 'n', 0 };
static const uint8_t str_ser[]  = { 10, 3, '0', 0, '0', 0, '0', 0, '1', 0 };

/* ── 控制传输的状态 ───────────────────────────────────────────────────────── */
static const uint8_t *req_ptr;          /* 描述符发到哪了 */
static uint16_t req_left;               /* 还剩多少字节 */
static uint8_t  req_code;               /* 当前 bRequest */
static uint8_t  addr_pending;
static uint8_t  dev_cfg;                /* 0 = 还没 SET_CONFIGURATION */
static uint8_t  scratch[8];

static volatile uint8_t  tx_busy;        /* EP3 上已挂一包，等 IN 完成 */
static volatile unsigned rx_len;         /* 主机发来的最近一包长度 */

/* ★ 2026-12-20：EP2 OUT 的字节搬进环形缓冲（`px_feed()` 逐字节吃）——
 *   电脑当「假 U1」时就是从这条路灌 64 字节读数进来（见 ../tools/cdc_send.py）*/
#define USB_RX_RING 256u
static volatile uint8_t  rx_ring[USB_RX_RING];
static volatile uint16_t rx_head;
static volatile uint16_t rx_tail;
volatile uint32_t usb_rx_cnt;
volatile uint32_t usb_rx_ovf;

int usb_cdc_rx_pop(uint8_t *out)
{
    if (rx_tail == rx_head) {
        return 0;
    }
    *out = rx_ring[rx_tail];
    rx_tail = (uint16_t)((rx_tail + 1u) % USB_RX_RING);
    return 1;
}

volatile uint32_t usb_reset_cnt;         /* 诊断：总线复位次数 */
volatile uint32_t usb_setup_cnt;         /* 诊断：SETUP 包个数 */
volatile uint8_t  usb_last_req = 0xFF;   /* 诊断：最后处理的那条 SETUP 的 bRequest */
volatile uint8_t  usb_last_type = 0xFF;  /* 诊断：最后那条 SETUP 的 wValue 高字节 */
volatile uint8_t  usb_last_idx  = 0xFF;  /* 诊断：最后那条 SETUP 的 wValue 低字节 */
volatile uint8_t  usb_last_wlen = 0xFF;  /* 诊断：最后那条 SETUP 的 wLength 低字节 */

volatile uint8_t  usb_log[USB_LOG_N][8];
volatile uint8_t  usb_log_err[USB_LOG_N];
volatile uint8_t  usb_log_cnt;

/* 把刚到的 8 字节 SETUP 记到 `[0]`，旧的往后挪一格（丢最老的）*/
static void log_setup(void)
{
    uint8_t i, s;

    for (s = USB_LOG_N - 1u; s > 0u; s--) {
        for (i = 0; i < 8u; i++) {
            usb_log[s][i] = usb_log[s - 1u][i];
        }
        usb_log_err[s] = usb_log_err[s - 1u];
    }
    for (i = 0; i < 8u; i++) {
        usb_log[0][i] = ep0_buf[i];
    }
    usb_log_err[0] = 0u;
    if (usb_log_cnt < 255u) {
        usb_log_cnt++;
    }
}

int usb_cdc_ready(void)
{
    return dev_cfg != 0u;
}

unsigned usb_cdc_rx_len(void)
{
    return rx_len;
}

int usb_cdc_send(const uint8_t *buf, unsigned len)
{
    unsigned i;

    if (!dev_cfg || tx_busy || len == 0u || len > 64u) {
        return 0;
    }
    for (i = 0; i < len; i++) {
        ep3_buf[i] = buf[i];
    }
    tx_busy = 1u;
    USBFS->UEP3_TX_LEN  = (uint16_t)len;
    USBFS->UEP3_TX_CTRL = (USBFS->UEP3_TX_CTRL & ~UEP_T_RES_MASK) | UEP_T_RES_ACK | UEP_AUTO_TOG;
    return 1;
}

/* ── EP0：SETUP 包 ────────────────────────────────────────────────────────── */
static void usb_on_setup(void)
{
    uint8_t  type = ep0_buf[0];
    uint8_t  code = ep0_buf[1];
    uint16_t val  = (uint16_t)(ep0_buf[2] | ((uint16_t)ep0_buf[3] << 8));
    uint16_t wlen = (uint16_t)(ep0_buf[6] | ((uint16_t)ep0_buf[7] << 8));
    const uint8_t *p = 0;
    uint16_t n = 0;
    uint8_t  err = 0;

    USBFS->UEP0_TX_CTRL = UEP_T_TOG | UEP_T_RES_NAK;
    USBFS->UEP0_RX_CTRL = UEP_R_TOG | UEP_R_RES_ACK;
    log_setup();
    req_code = code;
    usb_last_req  = code;
    usb_last_type = (uint8_t)(val >> 8);
    usb_last_idx  = (uint8_t)val;
    usb_last_wlen = (uint8_t)wlen;
    req_ptr  = 0;
    req_left = 0;

    if ((type & 0x60u) == 0x00u) {                   /* 标准请求 */
        switch (code) {
        case 0x06:                                   /* GET_DESCRIPTOR */
            switch (val >> 8) {
            case 0x01: p = dev_desc; n = sizeof dev_desc; break;
            case 0x02: p = cfg_desc; n = sizeof cfg_desc; break;
            case 0x03:
                switch (val & 0xFFu) {
                case 0:  p = str_lang; n = sizeof str_lang; break;
                case 1:  p = str_man;  n = sizeof str_man;  break;
                case 2:  p = str_prod; n = sizeof str_prod; break;
                case 3:  p = str_ser;  n = sizeof str_ser;  break;
                default: err = 1; break;
                }
                break;
            default: err = 1; break;                 /* 含设备限定符 / BOS ⇒ STALL ✓ */
            }
            break;

        case 0x05:                                   /* SET_ADDRESS（状态阶段完才生效）*/
            addr_pending = (uint8_t)val;
            break;

        case 0x08:                                   /* GET_CONFIGURATION */
            scratch[0] = dev_cfg; p = scratch; n = 1;
            break;

        case 0x09:                                   /* SET_CONFIGURATION */
            dev_cfg = (uint8_t)val;
            USBFS->UEP1_TX_CTRL = UEP_T_RES_NAK;
            USBFS->UEP2_RX_CTRL = UEP_R_RES_ACK | UEP_AUTO_TOG;
            USBFS->UEP3_TX_CTRL = UEP_T_RES_NAK | UEP_AUTO_TOG;
            tx_busy = 0u;
            break;

        case 0x00:                                   /* GET_STATUS */
            scratch[0] = 0; scratch[1] = 0; p = scratch; n = 2;
            break;

        case 0x01:                                   /* CLEAR_FEATURE */
            break;

        case 0x0A:                                   /* GET_INTERFACE */
            scratch[0] = 0; p = scratch; n = 1;
            break;

        case 0x0B:                                   /* SET_INTERFACE */
            break;

        default: err = 1; break;
        }
    } else if ((type & 0x60u) == 0x20u) {            /* CDC 类请求 */
        switch (code) {
        case 0x20:                                   /* SET_LINE_CODING：OUT 7 字节，收下丢掉 */
            break;
        case 0x21:                                   /* GET_LINE_CODING：115200 8N1 */
            scratch[0] = 0x00; scratch[1] = 0xC2; scratch[2] = 0x01; scratch[3] = 0x00;
            scratch[4] = 0x00; scratch[5] = 0x00; scratch[6] = 0x08;
            p = scratch; n = 7;
            break;
        case 0x22:                                   /* SET_CONTROL_LINE_STATE */
        case 0x23:                                   /* SEND_BREAK */
            break;
        default: err = 1; break;
        }
    } else {
        err = 1;                                     /* 厂商请求 / HID 请求：STALL */
    }

    if (err) {
        usb_log_err[0] = 1u;
        USBFS->UEP0_TX_CTRL = UEP_T_TOG | UEP_T_RES_STALL;
        USBFS->UEP0_RX_CTRL = UEP_R_TOG | UEP_R_RES_STALL;
        return;
    }

    if (p) {                                         /* 有数据要回 ⇒ 先按 wLength 截断 */
        if (wlen < n) {
            n = wlen;
        }
        req_ptr  = p;
        req_left = n;
    }

    if (type & 0x80u) {                              /* IN：先塞第一包 */
        uint16_t k = (req_left >= 64u) ? 64u : req_left;

        if (k) {
            copy_to_ep0(req_ptr, k);
            req_ptr  += k;
            req_left -= k;
        }
        USBFS->UEP0_TX_LEN  = k;
        USBFS->UEP0_TX_CTRL = UEP_T_TOG | UEP_T_RES_ACK;
        USBFS->UEP0_RX_CTRL = UEP_R_TOG | UEP_R_RES_ACK;
    } else {                                         /* 无数据 / OUT 数据 ⇒ 状态阶段回零长包 */
        USBFS->UEP0_TX_LEN  = 0;
        USBFS->UEP0_TX_CTRL = UEP_T_TOG | UEP_T_RES_ACK;
        USBFS->UEP0_RX_CTRL = UEP_R_TOG | UEP_R_RES_ACK;
    }
}

/* ── EP0：IN 完成（接着发下一包 / 收尾）────────────────────────────────────── */
static void usb_on_ep0_in(void)
{
    if (req_left) {
        uint16_t k = (req_left >= 64u) ? 64u : req_left;

        copy_to_ep0(req_ptr, k);
        req_ptr  += k;
        req_left -= k;
        USBFS->UEP0_TX_LEN   = k;
        USBFS->UEP0_TX_CTRL ^= UEP_T_TOG;
        return;
    }
    if (req_code == 0x05u) {                         /* SET_ADDRESS 现在才生效 */
        USBFS->DEV_ADDR = (uint8_t)(addr_pending & 0x7Fu);
    }
    USBFS->UEP0_TX_LEN  = 0;
    USBFS->UEP0_TX_CTRL = UEP_T_RES_NAK;
    USBFS->UEP0_RX_CTRL = UEP_R_RES_ACK;
}

/* ── USBHD 中断（向量表脚标 16 + 59 = 75）────────────────────────────────── */
void __attribute__((interrupt)) usbhd_isr(void)
{
    uint8_t fg = USBFS->INT_FG;

    if (fg & UIF_TRANSFER) {
        uint8_t token = (uint8_t)(USBFS->INT_ST & UIS_TOKEN_MASK);
        uint8_t ep    = (uint8_t)(USBFS->INT_ST & UIS_ENDP_MASK);

        if (token == UIS_TOKEN_SETUP) {
            usb_setup_cnt++;
            usb_on_setup();
        } else if (token == UIS_TOKEN_IN) {
            if (ep == 0u) {
                usb_on_ep0_in();
            } else if (ep == 3u) {                   /* 批量 IN 发完了 ⇒ 可以再挂下一包 */
                USBFS->UEP3_TX_CTRL = (USBFS->UEP3_TX_CTRL & ~UEP_T_RES_MASK) | UEP_T_RES_NAK;
                tx_busy = 0u;
            } else if (ep == 1u) {
                USBFS->UEP1_TX_CTRL = (USBFS->UEP1_TX_CTRL & ~UEP_T_RES_MASK) | UEP_T_RES_NAK;
            }
        } else if (token == UIS_TOKEN_OUT) {
            if (ep == 2u && (USBFS->INT_ST & UIS_TOG_OK)) {
                unsigned n = USBFS->RX_LEN;
                unsigned i;

                if (n > 64u) {
                    n = 64u;
                }
                rx_len = n;
                for (i = 0u; i < n; i++) {           /* ★ 搬进环形缓冲：主循环 20 ms 才来取一次，
                                                      *   直接留在 ep2_buf 里会被下一包盖掉 ✗ */
                    uint16_t nx = (uint16_t)((rx_head + 1u) % USB_RX_RING);

                    if (nx == rx_tail) {
                        usb_rx_ovf++;
                    } else {
                        rx_ring[rx_head] = ep2_buf[i];
                        rx_head = nx;
                        usb_rx_cnt++;
                    }
                }
            }
        }
        USBFS->INT_FG = UIF_TRANSFER;
    } else if (fg & UIF_BUS_RST) {
        usb_reset_cnt++;
        USBFS->DEV_ADDR = 0;
        dev_cfg  = 0;
        tx_busy  = 0;
        req_left = 0;
        USBFS->UEP0_TX_CTRL = UEP_T_RES_NAK;
        USBFS->UEP0_RX_CTRL = UEP_R_RES_ACK;
        USBFS->UEP1_TX_CTRL = UEP_T_RES_NAK;
        USBFS->UEP2_RX_CTRL = UEP_R_RES_ACK | UEP_AUTO_TOG;
        USBFS->UEP3_TX_CTRL = UEP_T_RES_NAK | UEP_AUTO_TOG;
        USBFS->INT_FG = UIF_BUS_RST;
    } else if (fg & UIF_SUSPEND) {
        USBFS->INT_FG = UIF_SUSPEND;
    } else {
        USBFS->INT_FG = fg;
    }
}

/* ── 初始化 ───────────────────────────────────────────────────────────────── */
void usb_cdc_init(void)
{
    RCC_APB2PCENR |= RCC_APB2EN_IOPA;
    RCC_AHBPCENR  |= RCC_AHBEN_USBFS;
    (void)RCC_AHBPCENR;

    /* ★★ PA11/PA12（D-/D+）= **输入下拉** —— 照 WCH 自己的 USB IAP（`IAP/USB_UART/.../hw_config.c`
     *   的 `USB_Port_Set(ENABLE)`）：CH32V203（D6）走 `#else` 那条 = `CFGHR |= 0x00088000`（IPD）
     *   ＋ `OUTDR &= ~(3<<11)`（下拉）。D8/D8W 才是 floating（0x00044000）。
     *   ⇒ 之前 PA11/PA12 是复位缺省的"浮空输入"（0x4444）⇒ 上拉位写了、D+ 读数也是 1，
     *     但主机就是看不见设备 ✗（2026-12-20 踩过）
     */
    GPIOA_CFGHR = (GPIOA_CFGHR & 0xFFF00FFFu) | 0x00088000u;
    GPIOA_OUTDR &= ~(3u << 11);

    delay_us(100);

    USBFS->BASE_CTRL  = 0x00;
    USBFS->UEP4_1_MOD = UEP1_TX_EN;                      /* EP1：单 64 字节 IN */
    USBFS->UEP2_3_MOD = UEP2_RX_EN | UEP3_TX_EN;         /* EP2 OUT / EP3 IN */
    USBFS->UEP5_6_MOD = 0;
    USBFS->UEP7_MOD   = 0;

    USBFS->UEP0_DMA = (uint32_t)ep0_buf;
    USBFS->UEP1_DMA = (uint32_t)ep1_buf;
    USBFS->UEP2_DMA = (uint32_t)ep2_buf;
    USBFS->UEP3_DMA = (uint32_t)ep3_buf;

    USBFS->UEP0_RX_CTRL = UEP_R_RES_ACK;
    USBFS->UEP0_TX_CTRL = UEP_T_RES_NAK;
    USBFS->UEP1_TX_CTRL = UEP_T_RES_NAK;
    USBFS->UEP1_RX_CTRL = UEP_R_RES_NAK;
    USBFS->UEP2_RX_CTRL = UEP_R_RES_ACK | UEP_AUTO_TOG;
    USBFS->UEP2_TX_CTRL = UEP_T_RES_NAK;
    USBFS->UEP3_TX_CTRL = UEP_T_RES_NAK | UEP_AUTO_TOG;
    USBFS->UEP3_RX_CTRL = UEP_R_RES_NAK;

    USBFS->INT_FG   = 0xFF;
    USBFS->INT_EN   = UIE_TRANSFER | UIE_BUS_RST | UIE_SUSPEND;
    USBFS->DEV_ADDR = 0x00;

    USBFS->BASE_CTRL = UC_DEV_PU_EN | UC_INT_BUSY | UC_DMA_EN;
    USBFS->UDEV_CTRL = UD_PD_DIS | UD_PORT_EN;

    EXTEN_CTR |= EXTEN_USBD_PU_EN;                       /* ★ D+ 上拉：这一句不做，主机看不见设备 */

    PFIC_IENR1 |= USBHD_IRQ_BIT;
    __asm__ volatile("csrs mstatus, 8" ::: "memory");    /* 开全局中断 */
}
