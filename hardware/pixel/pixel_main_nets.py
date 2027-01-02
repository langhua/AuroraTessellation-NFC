# -*- coding: utf-8 -*-
r"""**主板**（主控 ＋ 配电 ＋ 1.9″ 屏）的项目数据 —— `bb_probe` / `bb_precheck` 的判据

图在 [`pixel-main-breadboard-v2.fzz`](pixel-main-breadboard-v2.fzz)，
生成器 [`build_main_bb.py`](build_main_bb.py) ✓

= `pixel-master-breadboard.fzz`（主控 + 配电）**＋ 1.9″ 屏**（2026-12-19 用户定 ✓）：

```
              ┌── J1 (2P) = 5 V 输出 #1
   5 V 轨 ────┼── J2 (2P) = 5 V 输出 #2
              └── J3 (SH-1.0-3P-V) 链首 = **1=DATA / 2=GND / 3=5V**（2027-01-02 用户把插座转 180°）
  U2 nanoCH32V203（★ 最左，上排 20 只脚插 1C…20C）：5V 由它自己的 USB-C 进来；USART1 接 U1
  U1 CH32V006F8P7（**TSSOP20**，20 脚转接板，跑 u1-master-006.hex = 5 V 线驱动；上排 row H / 下排 row D）
       PD2 → J3.1（链首 DATA）｜ PD1 = SWIO（烧录，图上单脚）
       ★ TSSOP20 的脚序比 003/QFN20 **整体 +3 位** ⇒ EXPECT 里 U1 的 connector 号是 TSSOP 那套
         （VDD 8 ｜ VSS 6 ｜ PD2 18 ｜ PD5 1 ｜ PD6 2 ｜ PD1 17）
  LCD1 TFTSPI1.9in（ST7789 170x320，8 脚，cols 24…31）：GND→Z 轨 ＋ 7 根从 U2 上排同列 row E 引
```

★★ 2026-12-20 用户手改摆位（[`pixel-main-breadboard_byHand.fzz`](pixel-main-breadboard_byHand.fzz)）：
nano 挪到最左（USB-C 口在左边，上一版屏本体把 USB 口挡住了 ✗）、屏挪到 cols 24…31、U1 上移一行。
接线沿用用户的形状（供电 4 根、屏 GND、屏 VCC、CHAIN_DATA、UA/UB），补全屏那 6 根信号 ✓

| 网 | 屏 | nano 脚 | 怎么走 |
|---|---|---|---|
| `GND` | `connector0`（pin 1）| —— | `24J → 24Z` 进 **Z 轨** |
| `3V3` | `connector1`（pin 2）| `U2.connector23`（VDD_VIO_1，col 19）| `25G → 19E`（45°）|
| `SCK` | `connector2`（pin 3）| `U2.connector14`（PA5 = SPI1_SCK，col 10）| `10E` → 横道 y=30 → `26J` |
| `MOSI` | `connector3`（pin 4）| `U2.connector16`（PA7 = SPI1_MOSI，col 8）| `8E` → 横道 y=21 → `27J` |
| `RESET` | `connector4`（pin 5）| `U2.connector13`（PA4，col 11）| `11E` → 横道 y=39 → `28J` |
| `DC` | `connector5`（pin 6）| `U2.connector12`（PA3，col 12）| `12E` → 横道 y=48 → `29I` |
| `CS` | `connector6`（pin 7）| `U2.connector11`（PA2，col 13）| `13E` → 横道 y=57 → `30H` |
| `BLK` | `connector7`（pin 8）| `U2.connector10`（PA1，col 14）| `14E` → 横道 y=66 → `31G` |

★ nano 上排插在 row C ⇒ 本体（y=119.3…225.6）盖住 cols 1…20 的 row C/B/A ＋ 下轨 ⇒ 每根信号
  只能从**同列 row E**（y=108，离本体 11.3 单位）的孔引。
★ 6 根信号仍走 **SPI1（PA5/PA7）**（2026-12-20 用户选 A ✓）。
★★ **6 条横道 9 单位一档 = 2.54 mm（一个孔距）**（2026-12-19 晚 用户定 ✓ **A15**）：原来 3 单位一档
  太密（实物导线有粗细、手拿不住 ✗）⇒ 改成 `21/30/39/48/57/66`（上面 3 条在板顶带子里、下面 3 条在
  row J 与屏本体上沿之间 ✓）；每根形状照用户手改版 = **直上 →45°→ 横道 →45°→ 落孔** ✓
  ⇒ 交叉 **0 → 5**（3 处是屏地线 `24J→24Z` 那根竖线跨过上面 3 条横道、2 处是 `MOSI`/`SCK` 的斜段
  跨过 `RESET` 的横道）—— 换线距的代价 ✓（用户手改版自己是 6 交叉 + 4 搭线 = 10）。

网名（其余同 `pixel_master_nets.py`）：
- `UA` = U2.PA9 (USART1_TX) → U1.PD6 (USART1_RX)
- `UB` = U2.PA10 (USART1_RX) ← U1.PD5 (USART1_TX)
- `CHAIN_DATA` = U1.PD2 → J3.1

★ **2027-01-02：主控 `J3` 转 180°**（用户手改 `pixel-main-breadboard_byHand.fzz` ⇒ `fix_main_byHand.py`）
  ——脚序从「1=5V 2=GND 3=DATA」变成「**1=DATA 2=GND 3=5V**」，为的是和**节点台（`pixel-breadboard125.fzz`）
  的 `J3`** 同序（节点 `J3` = 1=DATA_IN_C / 2=GND / 3=5V_IN；节点 `J1`/`J2` 是 1=5V_IN，别接错 ✗）。
  孔位不变（仍是 `pin51F/52F/53F`）⇒ 只把 `J3` 的 **1 ↔ 3** 对调（`NETS` 与 `EXPECT` 都改）。

用法：
  py -3.13 <库仓>/tools/bb_probe.py     pixel-main-breadboard-v2.fzz --nets=hardware/pixel/pixel_main_nets.py
  py -3.13 <库仓>/tools/bb_precheck.py  pixel-main-breadboard-v2.fzz
"""
SWIO_COLOR = "#ab58a2"

NETS = {
    "5V":  [("U1", "VDD"), ("U2", "5V"), ("J1", "#1"), ("J2", "#1"), ("J3", "3")],
    "3V3": [("U2", "VDD_VIO_1"), ("LCD1", "VCC")],
    "GND": [("U1", "VSS"), ("U2", "VSS_1"), ("J1", "#2"), ("J2", "#2"), ("J3", "2"),
            ("LCD1", "GND")],
    "UA":  [("U2", "PA9"), ("U1", "PD6")],
    "UB":  [("U2", "PA10"), ("U1", "PD5")],
    "CHAIN_DATA": [("U1", "PD2"), ("J3", "1")],
    "SWIO": [("U1", "PD1")],
    "SCK": [("U2", "PA5/ADC5"), ("LCD1", "SCL")],
    "MOSI": [("U2", "PA7/ADC7"), ("LCD1", "SDA")],
    "RESET": [("U2", "PA4/ADC4"), ("LCD1", "RES")],
    "DC": [("U2", "PA3/ADC3"), ("LCD1", "DC")],
    "CS": [("U2", "PA2/ADC2"), ("LCD1", "CS")],
    "BLK": [("U2", "PA1/ADC1"), ("LCD1", "BLK")],
}

EXPECT = {
    # ★ U1 = **CH32V006F8P7（TSSOP20）**：脚序比 QFN20 / 003F4U6 整体 **+3 位**
    #   （VDD 5→8 ｜ VSS 3→6 ｜ PD2 15→18 ｜ PD5 18→1 ｜ PD6 19→2 ｜ PD1 14→17）
    # U2 = nanoCH32V203（上排 20 只脚插 1C…20C）：
    #   VSS_1=22(col1) ｜ 5V=48(col2) ｜ PA7=16(col8) ｜ PA5=14(col10) ｜ PA4=13(col11)
    #   PA3=12(col12) ｜ PA2=11(col13) ｜ PA1=10(col14) ｜ VDD_VIO_1=23(col19)
    #   下排（悬在板外）：PA9=29 ｜ PA10=30
    "5V": {"U1.connector8", "U2.connector48", "J1.connector0", "J2.connector0",
           "J3.connector2"},
    "3V3": {"U2.connector23", "LCD1.connector1"},
    "GND": {"U1.connector6", "U2.connector22", "J1.connector1", "J2.connector1",
            "J3.connector1", "LCD1.connector0"},
    "UA": {"U2.connector29", "U1.connector2"},
    "UB": {"U2.connector30", "U1.connector1"},
    "CHAIN_DATA": {"U1.connector18", "J3.connector0"},
    # 烧录脚：SWIO 单脚（烧 U1 时临时插 WCH-LinkE）
    "SWIO": {"U1.connector17"},
    # 屏（1.9″ ST7789）：6 根信号都从 U2 上排同列 row E 的孔引（2026-12-20 用户选 A ✓ 仍走 SPI1）
    "SCK": {"U2.connector14", "LCD1.connector2"},
    "MOSI": {"U2.connector16", "LCD1.connector3"},
    "RESET": {"U2.connector13", "LCD1.connector4"},
    "DC": {"U2.connector12", "LCD1.connector5"},
    "CS": {"U2.connector11", "LCD1.connector6"},
    "BLK": {"U2.connector10", "LCD1.connector7"},
}

# ★ 颜色**只能是 Fritzing 那 13 色表里的**（`fz_colors.BB` ✓ —— 不然 Fritzing 的颜色下拉会回退成
#   蓝 ✗、库仓 `file_sanity.py` 的 ① 也会点 ✗；master 那张就吃了这个亏 ✗ ⇒ 这张从头就用标准色 ✓）：
#   ★ 2026-12-19 晚 用户定：「5V 和 3V3 应该用不同颜色的线，现在都是红色，容易接错线的」✓ ⇒
#   **3V3 改黄** `#fff800`（13 色里本来还剩黄/白两个，白在浅色面包板上看不见 ✗ ⇒ 只有黄 ✓）；
#   只剩 **SWIO 跟 RESET 共用紫** ✓ —— 无妨：SWIO 图上没有线（只是图例里一行 ✓）。
COLOR = {
    "5V": "#cc1414",
    "3V3": "#fff800",
    "GND": "#404040",
    "UA": "#8c3b00",
    "UB": "#fa50e6",
    "CHAIN_DATA": "#418dd9",
    "SWIO": SWIO_COLOR,
    "SCK": "#999999",
    "MOSI": "#25cc35",
    "RESET": "#ab58a2",
    "DC": "#ef6100",
    "CS": "#a37911",
    "BLK": "#33ffc5",
}
