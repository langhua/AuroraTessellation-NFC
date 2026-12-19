/*
 * st7789.c —— 1.9″ ST7789 驱动（SPI1，只发不收）
 *
 * ★ 初始化序列按 ST7789V 常见 170×320 IPS 模块（PORCTRL/GCTRL/VCOMS…/GAMMA 那套）写。
 *   真机上唯一可能要动的两处：
 *     · 颜色反了（黑变白）⇒ `0x21 INVON` 改 `0x20 INVOFF`
 *     · 画面横竖/镜像不对 ⇒ 改 `0x36 MADCTL` 那个字节（0x00 / 0x60 / 0xC0 / 0xA0）
 */
#include "regs.h"
#include "st7789.h"

/* ── 针脚（GPIOA）─────────────────────────────────────────────────────────── */
#define PIN_BLK     1u
#define PIN_CS      2u
#define PIN_DC      3u
#define PIN_RES     4u
#define PIN_SCK     5u
#define PIN_MOSI    7u

#define CS_LOW()    gpioa_low(PIN_CS)
#define CS_HIGH()   gpioa_high(PIN_CS)
#define DC_LOW()    gpioa_low(PIN_DC)
#define DC_HIGH()   gpioa_high(PIN_DC)
#define RES_LOW()   gpioa_low(PIN_RES)
#define RES_HIGH()  gpioa_high(PIN_RES)

/* ★ 分频看 PCLK2（= HCLK，PLL 之后 144 MHz）：
 *     BR=/8 ⇒ **18 MHz**（面包板 + 20 cm 杜邦线，稳；全屏 108.8 KB ≈ 48 ms）
 *     BR=/2 ⇒ 72 MHz 超了 ST7789 的 62.5 MHz ✗；BR=/4 ⇒ 36 MHz 也能用，但线长时先别冒这个险
 */
#define SPI_BR      SPI_CTLR1_BR_DIV8

static void spi1_init(void)
{
    RCC_APB2PCENR |= RCC_APB2EN_IOPA | RCC_APB2EN_SPI1;
    (void)RCC_APB2PCENR;

    gpioa_cfg(PIN_SCK, GPIO_CFG_AF_PP_50M);
    gpioa_cfg(PIN_MOSI, GPIO_CFG_AF_PP_50M);
    gpioa_cfg(PIN_CS, GPIO_CFG_OUT_PP_50M);
    gpioa_cfg(PIN_DC, GPIO_CFG_OUT_PP_50M);
    gpioa_cfg(PIN_RES, GPIO_CFG_OUT_PP_50M);
    gpioa_cfg(PIN_BLK, GPIO_CFG_OUT_PP_50M);

    CS_HIGH();
    DC_HIGH();
    RES_HIGH();
    gpioa_low(PIN_BLK);              /* 背光先关：等面板初始化完再开，免得看到雪花 */

    SPI1_CTLR1 = SPI_CTLR1_MSTR | SPI_BR | SPI_CTLR1_SSM | SPI_CTLR1_SSI;
    SPI1_CTLR2 = 0;
    SPI1_CTLR1 |= SPI_CTLR1_SPE;
}

static void spi_tx(uint8_t b)
{
    while (!(SPI1_STATR & SPI_STATR_TXE)) {
    }
    SPI1_DATAR = b;
}

static void spi_wait_idle(void)
{
    while (SPI1_STATR & SPI_STATR_BSY) {
    }
}

/* 一条命令 + 0..N 个参数字节；整条期间 CS 一直拉着、DC 只在命令那一下是低 */
static void lcd_write(uint8_t cmd, const uint8_t *data, unsigned n)
{
    unsigned i;

    CS_LOW();
    DC_LOW();
    spi_tx(cmd);
    spi_wait_idle();
    DC_HIGH();
    for (i = 0; i < n; i++) {
        spi_tx(data[i]);
    }
    spi_wait_idle();
    CS_HIGH();
}

static void set_window(int x0, int y0, int x1, int y1)
{
    uint8_t c[4];
    uint8_t r[4];

    x0 += LCD_XOFF;
    x1 += LCD_XOFF;
    y0 += LCD_YOFF;
    y1 += LCD_YOFF;

    c[0] = (uint8_t)(x0 >> 8); c[1] = (uint8_t)x0;
    c[2] = (uint8_t)(x1 >> 8); c[3] = (uint8_t)x1;
    r[0] = (uint8_t)(y0 >> 8); r[1] = (uint8_t)y0;
    r[2] = (uint8_t)(y1 >> 8); r[3] = (uint8_t)y1;

    lcd_write(0x2A, c, 4);           /* CASET */
    lcd_write(0x2B, r, 4);           /* RASET */
}

static const uint8_t PORCTRL[]   = { 0x0C, 0x0C, 0x00, 0x33, 0x33 };
static const uint8_t GCTRL[]     = { 0x35 };
static const uint8_t VCOMS[]     = { 0x19 };
static const uint8_t LCMCTRL[]   = { 0x2C };
static const uint8_t VDVVRHEN[]  = { 0x01 };
static const uint8_t VRHS[]      = { 0x12 };
static const uint8_t VDVS[]      = { 0x20 };
static const uint8_t FRCTRL2[]   = { 0x0F };
static const uint8_t PWCTRL1[]   = { 0xA4, 0xA1 };
static const uint8_t MADCTL[]    = { 0x00 };
static const uint8_t COLMOD[]    = { 0x55 };          /* 16 bit/pixel（RGB565）*/
static const uint8_t PVGAMCTRL[] = { 0xD0, 0x04, 0x0D, 0x11, 0x13, 0x2B, 0x3F,
                                     0x54, 0x4C, 0x18, 0x0D, 0x0B, 0x1F, 0x23 };
static const uint8_t NVGAMCTRL[] = { 0xD0, 0x04, 0x0C, 0x11, 0x13, 0x2C, 0x3F,
                                     0x44, 0x51, 0x2F, 0x1F, 0x1F, 0x20, 0x23 };

void lcd_init(void)
{
    spi1_init();

    /* 硬复位：RES 低 ≥10 µs（这里给 10 ms，宽点没坏处）*/
    RES_HIGH();
    delay_ms(10);
    RES_LOW();
    delay_ms(10);
    RES_HIGH();
    delay_ms(120);

    lcd_write(0x01, 0, 0);           /* SWRESET */
    delay_ms(150);
    lcd_write(0x11, 0, 0);           /* SLPOUT */
    delay_ms(120);

    lcd_write(0x36, MADCTL, sizeof MADCTL);
    lcd_write(0x3A, COLMOD, sizeof COLMOD);
    lcd_write(0xB2, PORCTRL, sizeof PORCTRL);
    lcd_write(0xB7, GCTRL, sizeof GCTRL);
    lcd_write(0xBB, VCOMS, sizeof VCOMS);
    lcd_write(0xC0, LCMCTRL, sizeof LCMCTRL);
    lcd_write(0xC2, VDVVRHEN, sizeof VDVVRHEN);
    lcd_write(0xC3, VRHS, sizeof VRHS);
    lcd_write(0xC4, VDVS, sizeof VDVS);
    lcd_write(0xC6, FRCTRL2, sizeof FRCTRL2);
    lcd_write(0xD0, PWCTRL1, sizeof PWCTRL1);
    lcd_write(0xE0, PVGAMCTRL, sizeof PVGAMCTRL);
    lcd_write(0xE1, NVGAMCTRL, sizeof NVGAMCTRL);
    lcd_write(0x21, 0, 0);           /* INVON：IPS 屏一般要反显 */
    delay_ms(10);
    lcd_write(0x29, 0, 0);           /* DISPON */
    delay_ms(20);

    gpioa_high(PIN_BLK);             /* 背光开 */
}

void lcd_fill_rect(int x, int y, int w, int h, uint16_t color)
{
    uint32_t n;
    uint8_t hi = (uint8_t)(color >> 8);
    uint8_t lo = (uint8_t)color;

    if (w <= 0 || h <= 0) {
        return;
    }
    if (x < 0 || y < 0 || x + w > LCD_W || y + h > LCD_H) {
        return;
    }

    set_window(x, y, x + w - 1, y + h - 1);
    lcd_write(0x2C, 0, 0);           /* RAMWR */

    CS_LOW();                        /* 像素流期间 CS 一直低、DC 一直高 */
    DC_HIGH();
    for (n = (uint32_t)w * (uint32_t)h; n; n--) {
        spi_tx(hi);
        spi_tx(lo);
    }
    spi_wait_idle();
    CS_HIGH();
}

void lcd_fill(uint16_t color)
{
    lcd_fill_rect(0, 0, LCD_W, LCD_H, color);
}
