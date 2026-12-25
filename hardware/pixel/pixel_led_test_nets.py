# -*- coding: utf-8 -*-
r"""**1010 灯珠电流测试台架**（面包板图 `pixel-led-test-breadboard.fzz`）的项目数据

★ 2026-12-25 用户：「4 个 003 转接板，可以用来测试 LED 电流」＋「请把测试 LED 电流画成面包板」
  ⇒ 用**一块剩下的 `CH32V003F4U6` 转接板**（节点换 006 之后剩的 4 块之一）烧
  `led-test-003.hex`（白→红→绿→蓝 各 2 s 满亮循环），一颗 `1010` 灯 ＋ 一个**电流口**。

| 位号 | 件 | 说明 |
|---|---|---|
| `U1` | `CH32V003F4U6`（20 脚转接板）| 烧 **`led-test-003.hex`**（`build.bat led-test`）|
| `LED1` | `WS2812B-1010` | `DI ← U1.PC6`；`VDD` 只从 **J2** 取电（＝ 量电流的那条路）；`GND → Z 轨` |
| `USB1` | **`TypeC-4P-Adapter`**（库件 ✓，Type-C 母座转接板，丝印 `VCC D- D+ GND`）| **5 V 供电**：`VCC`→Y 轨、`GND`→Z 轨；`D-`/`D+` 空着。**烧完拔 LinkE 就靠它供电** ✓ |
| `J2` | `PinHeader-1x2` | **电流口**：`#1` = LED 的 VDD、`#2` = 5V 轨。插跳线=正常；**拔跳线 ⇒ 万用表 mA 档跨两脚**（量**灯自己**的电流，不含 MCU 的 ~2–3 mA）；或跨 **1 Ω**：`1 mV = 1 mA` |
| `LINK1` | `WCH-LinkE-V`（竖插）| 烧录：`DIO → U1.PD1`(SWIO)、`GND → Z 轨`、`5V0 → Y 轨`（USB 直通 5 V）|

⚠ **5 V 只能一个来源**：`USB1`（Type-C）和 `LINK1.5V0`（WCH-LinkE 的 USB）都并到 Y 轨 ⇒
**接线时只能插一个**（烧录用 LinkE；烧完拔掉 LinkE、插 Type-C 供电）。两个 5 V 源不能并联 ✗。

用法:
  py -3.13 <库仓>/tools/bb_probe.py    pixel-led-test-breadboard.fzz --nets=hardware/pixel/pixel_led_test_nets.py
  py -3.13 <库仓>/tools/bb_precheck.py pixel-led-test-breadboard.fzz --nets=hardware/pixel/pixel_led_test_nets.py
"""

# ── 网表（脚名按 .fzp 的连接器名 ✓；`#N` = 第 N 个脚）──────────────────────────────
NETS = {
    # 5V 轨：U1.VDD ＋ USB1.VCC（Type-C 4P 转接板的 VCC）＋ J2.#2（电流口的 5V 侧）＋ LINK1.5V0
    "5V":       [("U1", "VDD"), ("USB1", "VCC"), ("J2", "#2"), ("LINK1", "5V0")],
    "GND":      [("U1", "VSS"), ("LED1", "GND"), ("USB1", "GND"), ("LINK1", "GND")],
    "LED_DIN":  [("U1", "PC6"), ("LED1", "DI")],
    # ★ 灯珠的 VDD **只从 J2 取电** ⇒ 拔掉跳线串电流表，量到的就是灯自己的电流 ✓
    "LED_VDD":  [("LED1", "VDD"), ("J2", "#1")],
    "SWIO":     [("U1", "PD1"), ("LINK1", "DIO")],
}

EXPECT = {
    # U1 = CH32V003F4U6（20 脚）：VDD=5 ｜ VSS=3 ｜ PC6=12 ｜ PD1=14
    "5V":      {"U1.connector5", "USB1.connector0", "J2.connector1", "LINK1.connector9"},
    "GND":     {"U1.connector3", "LED1.connector1", "USB1.connector3", "LINK1.connector7"},
    # USB1 = `TypeC-4P-Adapter`（库件；丝印 `VCC D- D+ GND` ⇒ connector0=VCC、1=D-、2=D+、3=GND）
    #   D-/D+（connector1/2）**空着** ✓
    # LED1 = WS2812B_1010_1：connector0=DO（**空着** ✓）、1=GND、2=DI、3=VDD
    "LED_DIN": {"U1.connector12", "LED1.connector2"},
    "LED_VDD": {"LED1.connector3", "J2.connector0"},
    "SWIO":    {"U1.connector14", "LINK1.connector6"},
}

# 导线颜色（值只能取 Fritzing 官方配色表 ✓；与 pixel 板同一套语言）
COLOR = {"GND": "#404040", "5V": "#cc1414", "LED_DIN": "#25cc35",
         "LED_VDD": "#ef6100", "SWIO": "#ab58a2"}

POWER = ("5V", "GND")
