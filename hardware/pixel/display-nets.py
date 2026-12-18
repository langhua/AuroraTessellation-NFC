# -*- coding: utf-8 -*-
r"""**主控 ＋ 1.9″ 屏（170×320 ST7789，8P 排针）点亮台架**的网表判据 ——
`bb_probe` / `bb_precheck` 的判据

图在 [`pixel-display-breadboard.fzz`](pixel-display-breadboard.fzz)，
生成器 [`build_display_bb.py`](build_display_bb.py) ✓

★ 2026-12-19 用户定：主控就用 **nanoCH32V203（CH32V203C8T6 开发板）** 当未来的主控板，
  屏用**手头这块 1.9″ 170×320 ST7789（8 脚 2.54 排针：GND VCC SCL SDA RES DC CS BLK）**
  —— 库仓已有件 `TFTSPI1.9in`（"8Pin 1.9inch TFT LCD"，8 脚在**短边**顶排）✓
  ⇒ 直接插 830 面包板，8 根杜邦线到 nano 的排针，**不走 J4（12P FPC）**。

摆位（一块 830：63 列 × A–E / F–J ＋ 轨 W/X/Y/Z）：

| 件 | 落地孔 | 说明 |
|---|---|---|
| `LCD1` `TFTSPI1.9in` | `3J…10J`（`connector0…7` 左→右）| GND / VCC / SCL / SDA / RES / DC / CS / BLK |
| `U2` `CH32V203C8T6`（nanoCH32V203）| **悬空**（浮放在板子右边 x≈600…784）| 8 根杜邦线 |

网（= 屏的 8 只脚）：

| 网 | 屏 | nano 脚 | 板上排针 |
|---|---|---|---|
| `GND` | `LCD1.connector0`（pin 1）| `U2.connector22`（VSS_1）| J5-20 |
| `3V3` | `LCD1.connector1`（pin 2）| `U2.connector23`（VDD_VIO_1）| J5-2 |
| `SCK` | `LCD1.connector2`（pin 3）| `U2.connector25`（PB13 = SPI2_SCK）| J6-17 |
| `MOSI` | `LCD1.connector3`（pin 4）| `U2.connector27`（PB15 = SPI2_MOSI）| J6-15 |
| `RESET` | `LCD1.connector4`（pin 5）| `U2.connector21`（PB11）| J5-18 |
| `DC` | `LCD1.connector5`（pin 6）| `U2.connector20`（PB10）| J5-17 |
| `CS` | `LCD1.connector6`（pin 7）| `U2.connector24`（PB12）| J6-18 |
| `BLK` | `LCD1.connector7`（pin 8）| `U2.connector45`（PB9）| J5-3 |

★ 这 6 根信号脚 = WCH 官方 `SPI_LCD` 例程的 `LCD_DC=PB10, RST=PB11, CS=PB12,
  SCK=PB13, MOSI=PB15, LED=PB9` ✓（脚名/功能一一对上 ✓）。

用法：
  py -3.13 <库仓>/tools/bb_probe.py    pixel-display-breadboard.fzz \
      --nets=hardware/pixel/display-nets.py
  py -3.13 <库仓>/tools/bb_precheck.py pixel-display-breadboard.fzz
"""
EXPECT = {
    "GND":   {"LCD1.connector0", "U2.connector22"},
    "3V3":   {"LCD1.connector1", "U2.connector23"},
    "SCK":   {"LCD1.connector2", "U2.connector25"},
    "MOSI":  {"LCD1.connector3", "U2.connector27"},
    "RESET": {"LCD1.connector4", "U2.connector21"},
    "DC":    {"LCD1.connector5", "U2.connector20"},
    "CS":    {"LCD1.connector6", "U2.connector24"},
    "BLK":   {"LCD1.connector7", "U2.connector45"},
}

COLOR = {
    "3V3":   "#cc1414",
    "GND":   "#404040",
    "SCK":   "#418dd9",
    "MOSI":  "#25cc35",
    "RESET": "#ab58a2",
    "DC":    "#ef6100",
    "CS":    "#a37911",
    "BLK":   "#33ffc5",
}
