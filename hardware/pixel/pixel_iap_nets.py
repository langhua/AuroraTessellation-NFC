# -*- coding: utf-8 -*-
r"""台架 **116**（「链上 IAP」台架）的项目数据 —— `bb_probe` / `bb_precheck` 的判据

★ 为什么另开一份（✗ 不复用 `pixel_nets.py` / `pixel_bench_nets.py`）：
  116 是**另一件台架** —— 只有 2 颗 `CH32V003F4U6`（QFN20 转接板）＋ `R100`（100 Ω）＋
  `R10k`（10 kΩ）＋ 1 颗 `WS2812B-1010`，与 pixel 板（`U1`/线圈/TVS…）**没有一颗件同名同脚** ✓。
  位号约定（见 `build_bench116.py`）：
    · `U2` = **主控 A**（发镜像的那颗，col 2..11）
    · `U1` = **节点 B**（被写的那颗，col 17..26）
    · `R100` = 100 Ω（主控 `PD2` 串到 `DATA_B`）｜`R10k` = 10 kΩ（`DATA_B` 上拉到 5V）
    · `LED1` = `WS2812B-1010`（`DI` 接节点 `PC6` ✓）

用法：
  py -3.13 <库仓>/tools/bb_probe.py     pixel-breadboard116.fzz --nets=hardware/pixel/pixel_iap_nets.py
  py -3.13 <库仓>/tools/bb_precheck.py  pixel-breadboard116.fzz --nets=hardware/pixel/pixel_iap_nets.py
"""

# ── 网表（脚名按 .fzp 的连接器名 ✓；`#N` = 第 N 个脚 ✓）────────────────────────
#   链上 IAP 这条链的电气全貌（`firmware/chain-iap/README.md` §2 ✓）：
#     U2.PD2 ── R100 ── DATA_B ── U1.PC1（节点收）＋ R10k 上拉到 5V
#     U1.PC6 ── LED_DIN ── LED1.DI（节点刷出来的灯色 = 判据）
NETS = {
    # ★ 这张图的 5 V **就由 `LINK1`（WCH-LinkE）的 `5V0` 供**（USB 直通 ≤500 mA ✓）：插电脑即上电 ✓
    #   ⚠ 另外接了外部 5 V（或 ESP32-S3 供 5 V）⇒ 要把 `5V0` 那根拔掉（两个 5 V 源不能并联 ✗）
    "5V":       [("U2", "VDD"), ("U1", "VDD"), ("R10k", "#2"), ("LED1", "VDD"), ("LINK1", "5V0")],
    "GND":      [("U2", "VSS"), ("U1", "VSS"), ("LED1", "GND"), ("LINK1", "GND")],
    "DATA_A":   [("U2", "PD2"), ("R100", "#1")],
    "DATA_B":   [("R100", "#2"), ("R10k", "#1"), ("U1", "PC1")],
    "LED_DIN":  [("U1", "PC6"), ("LED1", "DI")],
    # `SWIO_B` = 节点 `PD1` 那条，**图上 LinkE 的 DIO 就接在这里** ✓（烧完要改成 `SWIO_A` ✓）
    "SWIO_B":   [("U1", "PD1"), ("LINK1", "DIO")],
    # ★ 这两张是**单脚**网（留给夹子/探针的空孔 ✓ 图上没有跳线 ✓）：
    #   `SWIO_A` = 主控 `PD1`（pin15）那条 —— 烧主控时把 DIO 改插到它的 `(6,B)` ✓
    #   `RELAY`  = 节点 `PD2` 那条（逻辑分析仪 CH1 ✓）
    "SWIO_A":   [("U2", "PD1")],
    "RELAY":    [("U1", "PD2")],
}

EXPECT = {
    "5V":      {"U2.connector5", "U1.connector5", "R10k.connector1", "LED1.connector3",
                "LINK1.connector9"},
    "GND":     {"U2.connector3", "U1.connector3", "LED1.connector1", "LINK1.connector7"},
    "DATA_A":  {"U2.connector15", "R100.connector0"},
    "DATA_B":  {"R100.connector1", "R10k.connector0", "U1.connector7"},
    "LED_DIN": {"U1.connector12", "LED1.connector2"},
    "SWIO_B":  {"U1.connector14", "LINK1.connector6"},
    "SWIO_A":  {"U2.connector14"},
    "RELAY":   {"U1.connector15"},
}

# ── 导线颜色（值只能取 Fritzing 官方配色表 ✓ —— 与 pixel 板同一套语言 ✓）───────────
#   ★ 只列**真有跳线**的网 ✓（`DATA_A` 没有跳线：U2.PD2 与 `R100` 左脚本来就在同一颗 5 孔条里 ✓）
#   ★ 这份表也是 `build_bench116.py` 画线取色的**唯一出处** ✓（图例 `bb_legend3` 同源 ✓）
COLOR = {"GND": "#404040", "5V": "#cc1414", "DATA_B": "#418dd9", "LED_DIN": "#25cc35",
         # ★ LinkE 的 DIO → 节点 `PD1`（SWIO）那根弯线：用没被占过的紫 `#ab58a2` ✓
         "SWIO_B": "#ab58a2"}

POWER = ("5V", "GND")
