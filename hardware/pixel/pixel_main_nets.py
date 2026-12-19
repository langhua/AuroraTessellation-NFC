# -*- coding: utf-8 -*-
r"""**主板**（主控 ＋ 配电 ＋ 1.9″ 屏）的项目数据 —— `bb_probe` / `bb_precheck` 的判据

图在 [`pixel-main-breadboard.fzz`](pixel-main-breadboard.fzz)，
生成器 [`build_main_bb.py`](build_main_bb.py) ✓

= `pixel-master-breadboard.fzz`（主控 + 配电）**＋ 1.9″ 屏**（2026-12-19 用户定 ✓）：

```
              ┌── J1 (2P) = 5 V 输出 #1
   5 V 轨 ────┼── J2 (2P) = 5 V 输出 #2
              └── J3 (SH-1.0-3P-V) 链首 = 5V / GND / DATA
  U2 nanoCH32V203（浮放）：5V 由它自己的 USB-C 进来；USART1 接 U1；USB-C(USBD) 直连手机
  U1 CH32V003F4U6（20 脚转接板，跑 chain-master.hex = 5 V 线驱动）
       PD2 → J3.3（链首 DATA）｜ PD1 = SWIO（烧录，图上单脚）
  LCD1 TFTSPI1.9in（ST7789 170x320，8 脚）：GND→Z 轨（3Z）＋ 7 根走板顶横道到 U2 上排
```

屏的 6 根信号脚（2026-12-19 用户选 A ✓ **全走上排** ⇒ 8 根线 0 交叉、不用从 nano 底下绕）：

| 网 | 屏 | nano 脚 |
|---|---|---|
| `GND` | `connector0`（pin 1）| —— 经 `(2,J)` → `(3,Z)` 进 **Z 轨** |
| `3V3` | `connector1`（pin 2）| `U2.connector23`（VDD_VIO_1）|
| `SCK` | `connector2`（pin 3）| `U2.connector14`（PA5 = SPI1_SCK）|
| `MOSI` | `connector3`（pin 4）| `U2.connector16`（PA7 = SPI1_MOSI）|
| `RESET` | `connector4`（pin 5）| `U2.connector17`（PB0）|
| `DC` | `connector5`（pin 6）| `U2.connector18`（PB1）|
| `CS` | `connector6`（pin 7）| `U2.connector20`（PB10）|
| `BLK` | `connector7`（pin 8）| `U2.connector21`（PB11）|

★ 为什么不是 WCH 官方 `SPI_LCD` 例程那组（PB9…PB15）：`PB12/PB13/PB15` 在 nano 的**下排**
（y≈138，插在板子中间）⇒ 那三根只能从 nano 底下绕出来再爬上去（display 台架就是这么走的 ✗）。
改用 **SPI1（PA5/PA7）＋ 上排 GPIO** 之后，8 根全在板子上方那一带（y=19.5…32.1）**嵌套横道**走，
一根都不交叉 ✓。固件只是换几个 pin 定义（我们的 ST7789 驱动还没写 ✓）。

网名（其余同 `pixel_master_nets.py`）：
- `UA` = U2.PA9 (USART1_TX) → U1.PD6 (USART1_RX)
- `UB` = U2.PA10 (USART1_RX) ← U1.PD5 (USART1_TX)
- `CHAIN_DATA` = U1.PD2 → J3.3

用法：
  py -3.13 <库仓>/tools/bb_probe.py     pixel-main-breadboard.fzz --nets=hardware/pixel/pixel_main_nets.py
  py -3.13 <库仓>/tools/bb_precheck.py  pixel-main-breadboard.fzz
"""
SWIO_COLOR = "#ab58a2"

NETS = {
    "5V":  [("U1", "VDD"), ("U2", "5V"), ("J1", "#1"), ("J2", "#1"), ("J3", "1")],
    "3V3": [("U2", "VDD_VIO_1"), ("LCD1", "VCC")],
    "GND": [("U1", "VSS"), ("U2", "VSS_3"), ("J1", "#2"), ("J2", "#2"), ("J3", "2"),
            ("LCD1", "GND")],
    "UA":  [("U2", "PA9"), ("U1", "PD6")],
    "UB":  [("U2", "PA10"), ("U1", "PD5")],
    "CHAIN_DATA": [("U1", "PD2"), ("J3", "3")],
    "SWIO": [("U1", "PD1")],
    "SCK": [("U2", "PA5"), ("LCD1", "SCL")],
    "MOSI": [("U2", "PA7"), ("LCD1", "SDA")],
    "RESET": [("U2", "PB0"), ("LCD1", "RES")],
    "DC": [("U2", "PB1"), ("LCD1", "DC")],
    "CS": [("U2", "PB10"), ("LCD1", "CS")],
    "BLK": [("U2", "PB11"), ("LCD1", "BLK")],
}

EXPECT = {
    # U1 = CH32V003F4U6（20 脚）：VDD=5 ｜ VSS=3 ｜ PD2=15 ｜ PD5=18 ｜ PD6=19 ｜ PD1=14
    # U2 = nanoCH32V203：5V=49（下排第 2 脚）｜ GND=46（下排最左 G）｜ PA9=29 ｜ PA10=30
    "5V": {"U1.connector5", "U2.connector49", "J1.connector0", "J2.connector0",
           "J3.connector0"},
    "3V3": {"U2.connector23", "LCD1.connector1"},
    "GND": {"U1.connector3", "U2.connector46", "J1.connector1", "J2.connector1",
            "J3.connector1", "LCD1.connector0"},
    "UA": {"U2.connector29", "U1.connector19"},
    "UB": {"U2.connector30", "U1.connector18"},
    "CHAIN_DATA": {"U1.connector15", "J3.connector2"},
    # 烧录脚：SWIO 单脚（烧 U1 时临时插 WCH-LinkE）
    "SWIO": {"U1.connector14"},
    # 屏（1.9″ ST7789）：6 根信号线全在 U2 的上排（2026-12-19 用户选 A ✓）
    "SCK": {"U2.connector14", "LCD1.connector2"},
    "MOSI": {"U2.connector16", "LCD1.connector3"},
    "RESET": {"U2.connector17", "LCD1.connector4"},
    "DC": {"U2.connector18", "LCD1.connector5"},
    "CS": {"U2.connector20", "LCD1.connector6"},
    "BLK": {"U2.connector21", "LCD1.connector7"},
}

# ★ 颜色**只能是 Fritzing 那 13 色表里的**（`fz_colors.BB` ✓ —— 不然 Fritzing 的颜色下拉会回退成
#   蓝 ✗、库仓 `file_sanity.py` 的 ① 也会点 ✗；master 那张就吃了这个亏 ✗ ⇒ 这张从头就用标准色 ✓）：
#   13 色去掉 `#ffffff` 只剩 12 个，而本图有 13 张网 ⇒ **3V3 跟 5V 共用红**（都是电源 ✓，display
#   台架当初也是 3V3 用红 ✓）、**SWIO 跟 RESET 共用紫**（SWIO 图上没有线 ✓ 只是图例里一行 ✓）。
COLOR = {
    "5V": "#cc1414",
    "3V3": "#cc1414",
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
