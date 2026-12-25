/*
 * main.c —— 主板主控 U2（CH32V203C8T6）固件
 *
 * ① 点亮 1.9″ 屏（SPI1）＋ ② **USB-CDC 上报 64 个读数**（2026-12-20 ✓）
 * ③ **USART1 ↔ U1**（2026-12-20 加）：收 `AA 55 40 40 <64 B> CRC8` 的读数帧，
 *   屏上的 8×8 和 USB 上报的 64 字节就都换成**真读数**；还没收到读数时用**假模板**
 *   （`band_of()` 那张"中央强、边缘弱"的图）先顶着 —— 所以「屏还是那张假图」= 还没收到读数 ✓
 *   ★ 电脑可以**当假 U1**：`tools/cdc_send.py` 走 USB-CDC 灌同样的帧（`px_feed()` 同一个解析器）
 *
 * ★ 2026-12-20 晚：屏有一阵让给 **USB 诊断**（`draw_setup_log()`，`USB_DIAG_SCREEN = 1` 打开）——
 *   枚举卡死那一晚靠它定位（真元凶是 cfg_desc 字段错位，见 `usb_cdc.c`）。CDC 通了、热力图换回来了 ✓。
 *   热力图判据：黑底 + 中央 4×4 红 → 橙 → 黄 → 绿 → 四角蓝
 *   （`band = 5 − d2/20`，d2 最大 98 ⇒ 5 − 4 = 1（蓝），**黑（档 0）画不出来**；2026-12-20 实拍确认 ✓）。
 *
 * USB 判据：电脑上多出一个 COM 口，每 ~0.5 s 来 **64 字节**（8×8，值 0…255，行优先）。
 *   ★ 2026-12-20 实拍确认：COM14 + 帧内容 255/204/153/102/51 ✓（枚举已通）。
 *
 * ★★ 2026-12-21：**`clk_init_144()` 失败 ⇒ 故障屏**（`clk_fail_screen()`：整屏红底 ＋ 会闪的粗白 X）——
 *   以前是悄悄退回 8 MHz、屏上照画热力图（看着像正常）✗ ⇒ 现在一眼就能看出"时钟没起来" ✓
 */
#include "regs.h"
#include "st7789.h"
#include "usb_cdc.h"
#include "usart1.h"
#include "pixlink.h"
#include "font5x7.h"

#define BG          0x0000u          /* 黑 */
#define HDR_BG      0x18E3u          /* 深灰（170×320 上沿那条标题带）*/

uint32_t g_sysclk_hz = 8000000u;         /* 复位后 HSI 8 MHz；`clk_init_144()` 改成 144 MHz */

/* 5 档（照节点那颗 1010 灯的分档：没场 → 强）*/
static const uint16_t BAND[6] = {
    /* ★★ 2026-12-22（用户：LED 上「蓝 / 暗蓝 / 深蓝 / 青」分不出来）⇒ 整条梯度重排成
     *   **暖白 → 蓝 → 绿 → 黄 → 橙 → 红**（冷→热，每档都分得开），灯和屏**同一套** ✓
     *   0 档 = **暖白**：原来是纯黑（看不见 ✗）、中间试过深蓝（和 1 档蓝混 ✗）*/
    RGB565(0x6E, 0x58, 0x34),        /* 0 暖白：没场（< 500 mV）—— 比灯的 (52,40,24) 亮一点，
                                      *   屏上这么暗才看得见（和「从没答过」的灰 0x528A 靠色相分开）*/
    RGB565(0x00, 0x00, 0xFF),        /* 1 蓝：很弱（500–800 mV）*/
    RGB565(0x00, 0xFF, 0x00),        /* 2 绿（800–1500 mV）*/
    RGB565(0xFF, 0xFF, 0x00),        /* 3 黄（1500–2500 mV）*/
    RGB565(0xFF, 0x80, 0x00),        /* 4 橙（2500–3500 mV）*/
    RGB565(0xFF, 0x00, 0x00),        /* 5 红：最强（≥ 3500 mV）*/
};

#define GRID_X      5
#define GRID_Y      34
#define CELL_W      20               /* 8 × 20 = 160，左右各留 5 */
#define CELL_H      34               /* 8 × 34 = 272，下面还剩 14 */
#define GAP         1                /* 格子之间留 1 px 黑缝 */

/* 8×8 里的某一格属于哪一档（0…5）—— **假模板**用（"中央强、边缘弱"那张图）*/
static int band_of(int r, int c)
{
    int dr = 2 * r - 7;
    int dc = 2 * c - 7;
    int d2 = dr * dr + dc * dc;                          /* 2（中心）… 98（角）*/
    int band = 5 - d2 / 20;

    return (band < 0) ? 0 : band;
}

/* ★ 读数（0…255）→ 档位（0…5）：**和节点灯的门限一模一样**
 *   （`min-bringup/main.c` / `chain-iap` 的 `led_band_show`：500/800/1500/2500/3500 mV
 *    ⇒ 12-bit 码 410/656/1232/2048/2864 ⇒ `v = 码>>4` = **26/41/77/128/179**）✓
 *   ★ 2026-12-20 晚改：原来是 `v*6>>8`（每档均分 0…255）⇒ 屏上的颜色和节点灯上的颜色**对不上** ✗ */
static uint8_t band_of_val(uint8_t v)
{
    if (v < 26u) {
        return 0u;                   /* 暖白：没场（< 500 mV）*/
    }
    if (v < 41u) {
        return 1u;                   /* 蓝：500–800 mV */
    }
    if (v < 77u) {
        return 2u;                   /* 绿：800–1500 mV */
    }
    if (v < 128u) {
        return 3u;                   /* 黄：1500–2500 mV */
    }
    if (v < 179u) {
        return 4u;                   /* 橙：2500–3500 mV */
    }
    return 5u;                       /* 红：≥ 3500 mV */
}

/* ★ 2026-12-20 晚：屏暂时让给 **USB 诊断** 那一版已经用完（枚举已通 ✓），热力图换回来。
 *   要再看 SETUP 日志屏就把下面这个开关改成 1（`draw_setup_log()` 还在）。*/
#define USB_DIAG_SCREEN 0

/* ★ 局部刷新（2026-12-20 晚，用户提「整屏重画看着闪」）——
 *   屏上「现在是什么」记在 `shown[][]`，每轮只重画**变了**的格子；
 *   背景 + 标题带 只在 `screen_init()` 里画一次，之后不再碰它（也就不闪了）。
 *   整屏重画 = 76 800 px = 153 KB 像素流 ≈ 70 ms，每 0.5 s 来一次，肉眼就是闪一下。
 */
#define AREA_W      (LCD_W - 2 * GRID_X)                 /* 160：格子区宽 */
#define AREA_H      (CELL_H * 8)                         /* 272：格子区高（和 8×8 一样，下面留 14）*/

static uint8_t shown[64];                                /* 每格画过的状态 band | cls<<4（0xFF = 还没画过）*/
static uint8_t shown_val[64];                            /* 每格画过的读数（自适布局里格子写 mV，值变要重画）*/
static int lay_cols, lay_rows;                           /* 当前布局（节点数变了 ⇒ 整屏重画一次）*/
static uint16_t last_state = 0xFFFFu;                    /* USB 状态方块上次画的颜色（screen_init 里重置）*/
static char title_last[9];                               /* 标题带上次的字（screen_init 里重置）*/

static void screen_init(void)
{
    int i;

    lcd_fill(BG);
    lcd_fill_rect(0, 0, LCD_W, 24, HDR_BG);             /* 标题带（字由 draw_title_text() 写）*/
    for (i = 0; i < 64; i++) {
        shown[i] = 0xFFu;
        shown_val[i] = 0xFFu;
    }
    for (i = 0; i < 9; i++) {
        title_last[i] = (char)0xFF;                      /* 标题带被清了 ⇒ 下次一定重写 */
    }
    last_state = 0xFFFFu;                                /* USB 状态方块也被清了 ⇒ 下次一定重画 */
}

/* 当前这 64 个数（屏 + USB 上报共用）—— 收到读数帧就是真数据，否则是假模板 */
static uint8_t readings[64];

/* ★ 2026-12-22：**读数年龄**（U1 每轮再发一帧 `0x41`）
 *   0 = 本轮刚答 ｜ 1…8 = 没答、还在保持上一次 ｜ 15 = 开机到现在一次都没答过
 *   ⇒ 屏上分三档画：新鲜的按档位色｜旧的**压暗一半**｜从没答过的画**深灰**（CDC 的 64 B 不动 ✓）*/
static uint8_t ages[64];
static uint8_t age_ok;                   /* 收到过 0x41 没有（没收到就还按老样子画）*/
static uint32_t seen_rd;                 /* 读数帧来了几次（0 = 屏上还是假模板 ⇒ 标题带不写数）*/

static void build_fake(void)
{
    /* 每档取一个代表值（`v`，0…255）—— ★ 2026-12-20 晚：`band_of_val()` 改成分档门限之后
     *   必须用「落在该档里的值」，不能再拿 `band*51`（51 会落进第 2 档 ✗）✓ */
    static const uint8_t BAND_V[6] = { 12u, 33u, 59u, 102u, 153u, 220u };
    int r, c;

    for (r = 0; r < 8; r++) {
        for (c = 0; c < 8; c++) {
            readings[r * 8 + c] = BAND_V[band_of(r, c)];
        }
    }
}

/* 格子颜色：cls 0 = 新鲜（档位色）｜1 = 旧（压暗一半）｜2 = 从没答过（深灰）*/
static uint16_t cell_color(uint8_t band, uint8_t cls)
{
    uint16_t c = BAND[band];

    if (cls == 2u) {
        return 0x528Au;                  /* 灰：这个位置一个读数都没回过
                                          * ★ 2026-12-22：原来写 0x2104（≈33,33,33）—— 太暗，
                                          *   **照片/肉眼看就是黑**（用户实拍说「和描述不一致」）⇒ 提亮到
                                          *   0x528A（≈82,82,82）✓ */
    }
    if (cls == 1u) {
        return (uint16_t)((c >> 1) & 0x7BEFu);   /* RGB565 三个分量各自减半 */
    }
    return c;
}

static void text_draw(int x, int y, const char *s, uint16_t color, int sc);
static void put_num4(char *p, uint32_t v);

/* ★★ 2026-12-25（用户）：**屏自适应节点数** —— 有几颗（答过的格子）就画几格：
 *     1…4 颗 ⇒ 一列 N 行（160 × 272/N）｜ 5…8 颗 ⇒ 两列 ｜ 还没收到年龄帧 / >8 颗 ⇒ 8×8 老样子
 *   大格子里写 `N:xxxxmV`（1 列：2× 字｜2 列：1× 字）；只重画变了的格（和原来一样的局部刷新）✓ */
static int nodes_now(int *ids, int maxn)
{
    int k, n = 0;

    if (age_ok == 0u) {
        return 0;
    }
    for (k = 0; k < 64 && n < maxn; k++) {
        /* ★★ 2026-12-25 晚：**只数「最近还在答」的**（age 0…7；8 = 连 8 轮没答 = 已经不在了，
         *   15 = 从没答过）—— 原来「age != 15」会把「曾经答过一次、后来不答」的格子也算成一颗
         *   （8 小时那次抓到的主控瞬态：idx 3…6 各被误判一次 ok ⇒ 屏上变成 7 格两列）✗ */
        if (ages[k] != 15u && ages[k] < 8u) {
            ids[n++] = k;
        }
    }
    return n;
}

static void draw_cell_text(int x, int y, int cw, int ch, int k, uint8_t v, int sc)
{
    char s[9];
    uint32_t mv = ((uint32_t)v * 1251u) >> 6;
    int tw, tx, ty;

    mv = ((mv + 5u) / 10u) * 10u;
    s[0] = (char)('0' + (char)((k + 1) % 10));
    s[1] = ':';
    put_num4(s + 2, mv);
    s[6] = 'm';
    s[7] = 'V';
    s[8] = '\0';
    tw = 8 * (FONT5X7_COLS + 1) * sc;
    tx = x + (cw - tw) / 2;
    ty = y + (ch - FONT5X7_ROWS * sc) / 2;
    text_draw(tx, ty, s, 0x0000u, sc);
}

static void draw_changed_cells(void)
{
    int ids[8];
    int n = nodes_now(ids, 8);
    int cols, rows, cw, ch, i, k;

    if (n >= 1 && n <= 4) {
        cols = 1;
        rows = n;
    } else if (n >= 5 && n <= 8) {
        cols = 2;
        rows = (n + 1) / 2;
    } else {
        cols = 8;
        rows = 8;
    }
    cw = (cols == 8) ? CELL_W : (AREA_W / cols);
    ch = (rows == 8) ? CELL_H : (AREA_H / rows);

    if (cols != lay_cols || rows != lay_rows) {
        screen_init();                   /* 布局变了（接了/拔了节点）⇒ 整屏重画一次 */
        lay_cols = cols;
        lay_rows = rows;
    }

    for (i = 0; i < ((cols == 8) ? 64 : n); i++) {
        int r, c;
        uint8_t b, cls, st;

        k = (cols == 8) ? i : ids[i];
        r = i / cols;
        c = i % cols;
        b = band_of_val(readings[k]);
        cls = 0u;
        if (age_ok != 0u) {
            if (ages[k] == 15u) {
                cls = 2u;
            } else if (ages[k] != 0u) {
                cls = 1u;
            }
        }
        st = (uint8_t)(b | (uint8_t)(cls << 4));
        if (st == shown[k] && readings[k] == shown_val[k]) {
            continue;
        }
        shown[k] = st;
        shown_val[k] = readings[k];
        lcd_fill_rect(GRID_X + c * cw, GRID_Y + r * ch, cw - GAP, ch - GAP, cell_color(b, cls));
        if (cols != 8) {
            draw_cell_text(GRID_X + c * cw, GRID_Y + r * ch, cw - GAP, ch - GAP, k, readings[k],
                           (cols == 1) ? 2 : 1);
        }
    }
}

/* ── 标题带上的读数文字（★ 2026-12-22 加）：`N:2340mV` ──────────────────────
 *   写的是**有答的格子里读数最大的那格**（★ 2026-12-25 起；原来是固定 0 格）：`v` = 8-bit 读数，`(peak−base)>>4`
 *   ⇒ 物理值 mV = 12-bit 码 × 1251 / 1024 = (v<<4) × 1251 / 1024 = **v × 1251 / 64** ✓
 *   文字颜色 = 这一格**档位色**（和热力图 / 节点灯同一个颜色 ✓）
 *   ★ 2026-12-22 二改（用户：**「去掉后面的英文吧？字的颜色已经表达了颜色」**）⇒ 不再写 `GRN/RED`，
 *     省下的位子把字放大到 **3 倍**（15×21，6 个字 = 108 px）✓
 *   ★★ 2026-12-25 三改（用户：**「加格子号」**）：写成 `N:xxxxmV`（N = 最亮那一格，**1…8**：
 *     和开机「蓝闪 N+1 下」一个口径；一格都没答过 ⇒ `0: ---mV`），
 *     3 倍放不下（8 个字 = 144 px 撞上右上 USB 方块）⇒ **字号 3 → 2**（10×14，8 个字 = 96 px）✓
 *   只在**收到过真读数**之后才写（假模板那阵标题带空着，不然会写假数）；字没变就不重画（不闪）*/
#define TXT_SC   2                       /* 字放大 2 倍 ⇒ 10×14，8 个字 = 96 px */
#define TXT_X   18                       /* 左边那颗 1 Hz 白点在 (5,7) 10×10 ⇒ 从 18 起 */
#define TXT_Y    5                       /* 标题带 24 高 ⇒ 14 高的字居中 (24−14)/2 = 5 */
#define TXT_N    8                       /* 字数（`1:2340mV` / `1: ---mV`）*/

static void text_draw(int x, int y, const char *s, uint16_t color, int sc)
{
    while (*s != '\0') {
        const uint8_t *g = font5x7_glyph(*s);
        int col;

        for (col = 0; col < FONT5X7_COLS; col++) {
            int row = 0;

            while (row < FONT5X7_ROWS) {
                int r0;

                if ((g[col] & (1u << row)) == 0u) {
                    row++;
                    continue;
                }
                r0 = row;
                while (row < FONT5X7_ROWS && (g[col] & (1u << row)) != 0u) {
                    row++;               /* 竖着连着的一串一起画（一个 fill_rect）*/
                }
                lcd_fill_rect(x + col * sc, y + r0 * sc, sc, (row - r0) * sc, color);
            }
        }
        x += (FONT5X7_COLS + 1) * sc;       /* 5 列 ＋ 1 列字距 */
        s++;
    }
}

/* 4 位右对齐的十进制（前导 0 换空格）*/
static void put_num4(char *p, uint32_t v)
{
    char d[4];
    int i;

    if (v > 9999u) {
        v = 9999u;
    }
    for (i = 3; i >= 0; i--) {
        d[i] = (char)('0' + (char)(v % 10u));
        v /= 10u;
    }
    for (i = 0; i < 3; i++) {
        if (d[i] != '0') {
            break;
        }
        d[i] = ' ';
    }
    for (i = 0; i < 4; i++) {
        p[i] = d[i];
    }
}

static void draw_title_text(void)
{
    char *last = title_last;
    char s[TXT_N + 1];
    uint8_t v;
    uint8_t b;
    int i;

    if (seen_rd == 0u) {                 /* 还没收到过真读数 ⇒ 假模板不写数 */
        return;
    }
    /* ★ 2026-12-25：标题带写 `N:xxxxmV` —— N = **有答的格子里读数最大的那格**（原来只写 0 格）。
     *   从没答过的格（age 15）不参与；一格都没答过 ⇒ `N: ---mV` ✓ */
    v = 0u;
    {
        unsigned k;
        uint8_t any = 0u;
        uint8_t bi = 0u;

        for (k = 0u; k < 64u; k++) {
            if (age_ok != 0u && ages[k] == 15u) {
                continue;
            }
            if (any == 0u || readings[k] > v) {
                v = readings[k];
                bi = (uint8_t)k;
                any = 1u;
            }
        }
        b = band_of_val(v);
        /* ★ 2026-12-25 四改（用户）：**格子号从 1 起**（`1 = 第 1 颗`）—— 和开机「蓝闪 N+1 下」
         *   （`blink_index()`）一个口径 ✓；一格都没答过 ⇒ 写 `0: ---mV`（0 = 没有）*/
        s[0] = (char)('0' + (char)(((any != 0u) ? (bi + 1u) : 0u) % 10u));
        s[1] = ':';
        if (any == 0u) {                 /* 一格都没答过 */
            s[2] = ' ';
            s[3] = '-';
            s[4] = '-';
            s[5] = '-';
        } else {
            /* 12-bit 码 × 1251 / 1024，再四舍五入到 **10 mV**（读数一格 = 19.5 mV，省得末位乱跳）*/
            uint32_t mv = ((uint32_t)v * 1251u) >> 6;

            mv = ((mv + 5u) / 10u) * 10u;
            put_num4(s + 2, mv);
        }
    }
    s[6] = 'm';
    s[7] = 'V';
    s[TXT_N] = '\0';

    for (i = 0; i <= TXT_N; i++) {
        if (s[i] != last[i]) {
            break;
        }
    }
    if (i > TXT_N) {
        return;                          /* 没变 ⇒ 不重画（省得闪）*/
    }
    for (i = 0; i <= TXT_N; i++) {
        last[i] = s[i];
    }
    lcd_fill_rect(TXT_X, TXT_Y, TXT_N * (FONT5X7_COLS + 1) * TXT_SC,
                  FONT5X7_ROWS * TXT_SC, HDR_BG);                            /* 先抹掉旧字 */
    text_draw(TXT_X, TXT_Y, s, BAND[b], TXT_SC);
}

/* 有新读数进来 ⇒ 换成真数据（`px_rd_ok` 变了就说明来了一帧）*/
static int adopt_readings(void)
{
    unsigned i;

    if (px_rd_ok == seen_rd) {
        return 0;
    }
    seen_rd = px_rd_ok;
    for (i = 0u; i < 64u; i++) {
        readings[i] = px_readings[i];
    }
    return 1;
}

/* ★ 2026-12-22：年龄帧（`0x41`）来了就抄进 `ages[]`（跟读数帧分开计数 —— 两帧前后脚到）*/
static uint32_t seen_age;
static int adopt_ages(void)
{
    unsigned i;

    if (px_age_ok == seen_age) {
        return 0;
    }
    seen_age = px_age_ok;
    for (i = 0u; i < 64u; i++) {
        ages[i] = px_age[i];
    }
    age_ok = 1u;
    return 1;
}

/* ★ USB 状态方块（标题带右边那一颗，颜色就看这一段）—— 屏是唯一"不用电脑也能看"的诊断口 ✓
 *   黄 = PLL 好了，但一次总线复位都没收到 ⇒ 主机根本没看见设备（上拉/USB 线/供电）
 *   青 = 收到总线复位了，但一直没 SET_CONFIGURATION ⇒ 枚举卡在 EP0
 *   绿 = 枚举成功 ⇒ 电脑上应当有 COM 口
 *   ★ 2026-12-21：原来还有「红 = HSE/PLL 没起来」一支 —— 现在 `clk_init_144()` 返回 0 会
 *   直接进 `clk_fail_screen()`（整屏报错），走不到这里 ⇒ 那一支删了 ✓ */
static uint16_t usb_state_color(void)
{
    if (usb_reset_cnt == 0u) {
        return RGB565(0xFF, 0xFF, 0x00);
    }
    if (!usb_cdc_ready()) {
        return RGB565(0x00, 0xFF, 0xFF);
    }
    return RGB565(0x00, 0xFF, 0x00);
}

/* ★★ 2026-12-21 22:3x —— 用户定（清单 ⑤）：**`clk_init_144()` 失败要有明确提示，不许悄悄退回 8 MHz**
 *
 *   以前：返回 0 ⇒ 系统留在 HSI 8 MHz（SPI 慢 ~9 倍、USB 没有 48 MHz 时钟 ⇒ 一定不通），
 *   可屏照常亮、还画着那张（假模板）热力图 ⇒ **看着像"一切正常"** ✗ —— 只有标题带一颗 16×16 红方块在提示。
 *   现在：失败 ⇒ **整屏红底 ＋ 中间一个粗白 X，X 每 0.5 s 反色闪**（= 固件活着但时钟起不来），
 *   并且**不画热力图、不开 USB/USART**（8 MHz 下 USB 不可能通，开了只会更迷惑）。
 *
 *   看到这张屏，按顺序查：① 晶振（HSE 8 MHz）焊没焊好 / 被 WCHISPTool 的选项字动过；
 *   ② 那两颗负载电容；③ 万用表：`OSCIN/OSCOUT` 起振时约 1.0 V 偏置；
 *   ④ 也可能是「HSE 起振了但 PLL 没锁 / 切不过去」——`clk_init_144()` 里那两处等待现在都有超时 ✓
 *   ⚠ 8 MHz 下刷屏慢（整屏 ~0.3 s），这里的闪烁比正常心跳慢是**正常的**。
 */
static void clk_fail_screen(void)
{
    const uint16_t RED = RGB565(0xC0, 0x00, 0x00);
    const int S = 110;                       /* X 的外框边长 */
    const int T = 14;                        /* 线宽（每小段方块）*/
    int x0 = (LCD_W - S) / 2;
    int y0 = (LCD_H - S) / 2;
    int i, k = 0;

    lcd_fill(RED);
    for (;;) {
        uint16_t c = (k & 1) ? RED : 0xFFFFu;    /* 白 X ↔ 红 X 交替 = 闪 */

        for (i = 0; i <= S - T; i += 2) {
            lcd_fill_rect(x0 + i, y0 + i, T, T, c);
            lcd_fill_rect(x0 + S - T - i, y0 + i, T, T, c);
        }
        k++;
        delay_ms(500u);
    }
}

/* ★ SETUP 日志屏（2026-12-20 换成这个 —— 一张照片 = 最近 8 条 SETUP 全看得见）：
 *
 *   标题带：`24` 起 8 颗小灯 = `usb_log_cnt`（一共来过几个 SETUP，**左→右 = b7…b0**）
 *   中间 8 行 = 最近 8 条 SETUP（**最上面那行 = 最新那条**，往下越老）；每行 3 组 8 颗灯：
 *       组① = 字节 1（bRequest：0x06 GET_DESCRIPTOR｜0x05 SET_ADDRESS｜0x09 SET_CONFIGURATION…）
 *       组② = 字节 2（wValue 低 = 描述符索引）
 *       组③ = 字节 3（wValue 高 = 描述符类型：01 设备｜02 配置｜03 字符串）
 *     每组的 8 颗灯**左→右 = b7…b0**（左 1 亮 = 0x80，最右 1 亮 = 0x01）
 *     `16` 号灯颜色：白 = 我们回了数据；**橙 = 我们 STALL 了**（`usb_log_err`）
 *   最底一行 = 最新那条的字节 6（wLength 低），8 颗大灯，同样左= b7
 */
#if USB_DIAG_SCREEN
static void draw_setup_log(void)
{
    static const uint16_t WHITE = 0xFFFFu;
    static const uint16_t DIM   = 0x18E3u;
    int r, i;
    uint8_t cnt = usb_log_cnt;

    for (i = 0; i < 8; i++) {                    /* 标题带右边的小灯 = usb_log_cnt */
        lcd_fill_rect(24 + i * 12, 8, 8, 8,
                      ((cnt >> (7 - i)) & 1u) ? WHITE : DIM);
    }

    for (r = 0; r < USB_LOG_N; r++) {
        uint8_t b1 = usb_log[r][1];              /* bRequest */
        uint8_t b2 = usb_log[r][2];              /* wValue 低 */
        uint8_t b3 = usb_log[r][3];              /* wValue 高 */
        uint16_t lit = usb_log_err[r] ? RGB565(0xFF, 0x80, 0x00) : WHITE;
        int y = 40 + r * 32;

        for (i = 0; i < 24; i++) {
            uint8_t v = (i < 8) ? b1 : ((i < 16) ? b2 : b3);
            int k = i & 7;
            uint16_t c = ((v >> (7 - k)) & 1u) ? lit : DIM;

            lcd_fill_rect(10 + i * 9 + (i / 8) * 5, y, 8, 22, c);
        }
    }

    for (i = 0; i < 8; i++) {                    /* 最底行：最新那条的 wLength 低字节 */
        lcd_fill_rect(15 + i * 26, 300, 18, 12,
                      ((usb_log[0][6] >> (7 - i)) & 1u) ? WHITE : DIM);
    }
}
#endif /* USB_DIAG_SCREEN */

int main(void)
{
    uint16_t sc;
    uint16_t tick = 0;
    uint8_t b;
    int on = 0;
    int clk_ok;

    clk_ok = clk_init_144();                 /* HSE 8 MHz × 18 = 144 MHz，USBCLK = /3 = 48 MHz */
    lcd_init();
    if (!clk_ok) {
        clk_fail_screen();                   /* ★ 不返回：整屏报错（不画热力图、不开 USB/USART）*/
    }
    usb_cdc_init();
    usart1_init();

    build_fake();
#if USB_DIAG_SCREEN
    lcd_fill(BG);                            /* 诊断屏还是整屏重画（只有调试时才开）*/
#else
    screen_init();                           /* 背景＋标题带 只画这一次 */
#endif

    for (;;) {
        /* ── 每一轮（20 ms）：把两个来源的字节都喂给同一个帧解析器 ── */
        while (usb_cdc_rx_pop(&b)) {         /* 电脑当「假 U1」走这条 */
            px_feed(b);
        }
        while (usart1_rx_pop(&b)) {          /* U1（链主控）走这条 */
            px_feed(b);
        }

        if (++tick >= 25u) {                 /* 25 × 20 ms = 0.5 s */
            tick = 0;
            (void)adopt_readings();          /* 有新读数就换成真数据（屏 + USB 一起换）*/
            (void)adopt_ages();              /* ★ 2026-12-22：年龄帧来了就抄进来（画屏用）*/
            (void)usb_cdc_send(readings, sizeof readings);   /* 没枚举好/上一包没读完 ⇒ 跳过 */

#if USB_DIAG_SCREEN
            draw_setup_log();
#else
            draw_changed_cells();            /* ★ 只画变了的那几格 */
            draw_title_text();               /* ★ 2026-12-22：标题带写 0 格的读数（mV）＋档位名 */
#endif
            sc = usb_state_color();          /* 状态方块：颜色没变就别重画 */
            if (sc != last_state) {
                lcd_fill_rect(140, 3, 16, 16, sc);
                last_state = sc;
            }
            lcd_fill_rect(GRID_X, 7, 10, 10, on ? RGB565(0xFF, 0xFF, 0xFF) : HDR_BG);
            on = !on;
        }
        delay_ms(20);
    }
    return 0;
}
