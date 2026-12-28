# -*- coding: utf-8 -*-
# ★ 节点板 **v200**（TSSOP20 `CH32V006F8P7` + LED2 1010）的网表快照（从 git 8b122be 出），
#   2026-12-28 加一处：PC1/PC2/PC3 并成 `DATA_IN`。 v201 用 `pixel_node_nets.py`。
r"""**节点板（8×8 用的那块 NFC 场强节点）原理图/PCB 的网表** —— 2026-12-26 v200 起

来源：台架网表 `pixel_bench_nets006.py`（`pixel-breadboard118.fzz`）按用户 2026-12-26 定的三处改动：

| 改动 | 台架（118） | **节点板 v200** |
|---|---|---|
| 4 颗分立 TVS | `D5..D8` = `PESD5V0S1BA` ×4（各自对地） | **`D5` = `TPD4E05U06DQAR`**（4 路共地阵列：CH1=5V、CH2=5V_IN、CH3=SWIO、CH4=SWIO_L；GND = connector2/7）|
| 理想二极管 | `U2` = `CH213D`（0.5 A） | **`U2` = `CH213E`**（1 A，SOT23-3 同脚：0=GND / 1=VO- / 2=VI+）|
| 谐振电容 | `C4` = 190 pF 转接板（10 个过孔，只用 1–10 / 2–9） | **`C4 ∥ C5`** 两颗并联电容（190 pF 是面包板上试出来的，PCB 要能配值）|

★ **台架专用件不进图**：`LINK1`(WCH-LinkE) / `LA0`(nanoDLA) 丢掉 ⇒ `SWIO_L` 只剩 `R7` 与 `D5.CH4` 两个成员。

用法（与 `pixel_bench_nets006.py` 同）：
  · py -3.13 <库仓>/tools/render_sch.py <fzz> <out.png> --pins-out=_work\_v200_pins.py
  · py -3.13 <库仓>/tools/sch_route.py  <画布.fzz> <尺子.svg> <出.fzz> --nets=pixel_node_nets.py ...
  · py -3.13 <库仓>/tools/check_netlist.py <fzz> --nets=pixel_node_nets.py
"""
# ── 网表（脚名按 .fzp 的连接器名 ✓，大小写不敏感 ✓；"#N" = 第 N 个脚）────────────
NETS = {
    "COIL_A":   [("L1", "inner"), ("D3", "AC1"), ("C4", "#2"), ("C5", "#2")],
    "COIL_B":   [("L1", "outer"), ("D3", "AC2"), ("C4", "#1"), ("C5", "#1")],
    "BR+":      [("D3", "C1"), ("D3", "C2"), ("R1", "#1"), ("R6", "#1"), ("D4", "2"),
                 ("D9", "K")],
    "RC":       [("R1", "#2"), ("C1", "#2"), ("D4", "1"), ("U1", "PD5"), ("U1", "PD6")],
    # NOTE: GND 的脚**顺序**是给布线器用的 —— 它建生成树时从第 1 只脚起步、每次挑最近的一对，
    # 所以把细间距 D5 的两个 GND 脚放最前（先占好它那两条 0.15 mm 单格出线道），后面再并大部队。
    "GND":      [("D5", "#3"), ("D5", "#8"), ("D3", "A1"), ("D3", "A2"), ("C1", "#1"),
                 ("U1", "VSS"), ("C2", "#1"), ("C3", "#1"), ("LED2", "GND"), ("J1", "#2"),
                 ("J2", "#2"), ("TP3", "PAD"), ("R6", "#2"), ("U2", "GND"),
                 ("SW1", "4"), ("D9", "A")],
    "5V":       [("U1", "VDD"), ("U1", "PD7"), ("C2", "#2"), ("C3", "#2"), ("LED2", "VDD"),
                 ("D4", "3"), ("R2", "#2"), ("U2", "VO-"), ("D5", "#1")],
    "5V_IN":    [("J1", "#1"), ("J2", "#1"), ("U2", "VI+"), ("D5", "#2")],
    # ★ 2026-12-28（用户定）：**PC1/PC2/PC3 并成一张网**（`DATA_IN`，仍经 R3）—— v200（TSSOP）是 connector10/11/12
    "DATA_IN":  [("U1", "PC1"), ("U1", "PC2"), ("U1", "PC3"), ("R3", "#1")],
    "DATA_IN_C": [("R3", "#2"), ("J1", "#3"), ("R2", "#1"), ("R7", "#2"), ("D5", "#5")],
    "DATA_OUT": [("U1", "PD2"), ("R4", "#1")],
    "DATA_OUT_C": [("R4", "#2"), ("J2", "#3"), ("R8", "#1")],
    "SWIO":     [("U1", "PD1"), ("SW1", "2"), ("TP1", "PAD"), ("D5", "#4")],
    "SWIO_FLASH": [("SW1", "3"), ("R7", "#1")],
    "TX_ALT":   [("SW1", "1"), ("R8", "#2")],
    "LED_DIN":  [("U1", "PC6"), ("R5", "#1"), ("TP2", "PAD")],
    "LED_DIN_L": [("R5", "#2"), ("LED2", "DI")],
}

# ── 期望（`check_netlist.py` 用 ✓ "位号.connectorN"）────────────────────────────
EXPECT = {
    "COIL_A":    {"L1.connector0", "D3.connector5", "C4.connector1", "C5.connector1"},
    "COIL_B":    {"L1.connector1", "D3.connector2", "C4.connector0", "C5.connector0"},
    "BR+":       {"D3.connector3", "D3.connector4", "R1.connector0", "R6.connector0",
                  "D4.connector1", "D9.connector0"},
    "RC":        {"R1.connector1", "C1.connector1", "D4.connector0", "U1.connector1",
                  "U1.connector2"},
    "GND":       {"D3.connector0", "D3.connector1", "C1.connector0", "U1.connector6",
                  "C2.connector0", "C3.connector0", "LED2.connector1", "J1.connector1",
                  "J2.connector1", "TP3.connector0", "R6.connector1", "U2.connector0",
                  "D5.connector2", "D5.connector7", "SW1.connector3",
                  "D9.connector1"},
    "5V":        {"U1.connector8", "U1.connector3", "C2.connector1", "C3.connector1",
                  "LED2.connector3", "D4.connector2", "R2.connector1", "U2.connector1",
                  "D5.connector0"},
    "5V_IN":     {"J1.connector0", "J2.connector0", "U2.connector2", "D5.connector1"},
    "DATA_IN":   {"U1.connector10", "U1.connector11", "U1.connector12", "R3.connector0"},
    "DATA_IN_C": {"R3.connector1", "J1.connector2", "R2.connector0", "R7.connector1",
                  "D5.connector4"},
    "DATA_OUT":  {"U1.connector18", "R4.connector0"},
    "DATA_OUT_C": {"R4.connector1", "J2.connector2", "R8.connector0"},
    "SWIO":      {"U1.connector17", "SW1.connector1", "TP1.connector0", "D5.connector3"},
    "SWIO_FLASH": {"SW1.connector2", "R7.connector0"},
    "TX_ALT":    {"SW1.connector0", "R8.connector1"},
    "LED_DIN":   {"U1.connector15", "R5.connector0", "TP2.connector0"},
    "LED_DIN_L": {"R5.connector1", "LED2.connector2"},
}

# ── 颜色（只能取 Fritzing 官方**原理图**那张表 ✓；白/黄不用 ✓）─────────────────
COLOR = {
    "5V":        "#cc1414",   # red
    "GND":       "#404040",   # black
    "5V_IN":     "#a37911",   # ochre（与 5V 的 red 区分 ✓）
    "BR+":       "#a37911",   # ochre
    "RC":        "#418dd9",   # blue
    "COIL_A":    "#ab58a2",   # purple
    "COIL_B":    "#ab58a2",   # purple
    "DATA_IN_C": "#25cc35",   # green
    "DATA_IN":   "#25cc35",
    "DATA_OUT":  "#25cc35",
    "DATA_OUT_C": "#25cc35",
    "SWIO":      "#8c3b00",   # brown
    "SWIO_FLASH": "#8c3b00",
    "TX_ALT":    "#ff7300",
    "LED_DIN":   "#ff7300",   # orange
    "LED_DIN_L": "#ff7300",
}

POWER = ("5V", "GND")

# ── 细间距扇出保留道（mm；只作布线期占位，不写进输出）──────────────────────────
# SWIO 的 U1.PD1 ↔ SW1 公共脚留一条短通道。
SEED_MM = {
    "SWIO": [
        ("copper0", 31.35, 14.55, 31.35, 18.00),
        ("copper1", 31.35, 18.00, 31.35, 18.45),
        ("copper0", 31.35, 18.45, 31.35, 19.35),
        ("copper0", 31.35, 19.35, 31.50, 19.35),
        # D5 右列第 4 只脚（SWIO）的出线道：向**右**（y=29.42 那排）
        ("copper0", 23.06, 29.42, 27.20, 29.42),
    ],
    # D5 右列其余脚：各占一条**同排**的水平出线道（0.5 mm 脚距 ⇒ 不能上下叠）
    # ★ 2026-12-28：`DATA_IN` 多两只脚后这一簇更难布（实测 `5V`/`5V_IN`/`GND` 三张网的
    #   D5 脚被前一张网绕死在口袋里）⇒ **五只脚各留一条同排道**（0.5 mm 一排，粗 0.2032 ✓）。
    "5V": [("copper0", 23.06, 27.92, 27.20, 27.92)],
    "5V_IN": [("copper0", 23.06, 28.42, 27.20, 28.42)],
    "GND": [("copper0", 23.06, 28.92, 27.20, 28.92)],
    # ★ 2026-12-28：`DATA_IN` 多了 PC2/PC3 两只脚后，`DATA_IN_C` 在 R3.左盘 (28.175,24.65)
    #   的出线道被挤没了（实测报「起点格空」）⇒ 给它留一条向南的道（下方 x≈28 一带是空的）。
    "DATA_IN_C": [("copper0", 23.06, 29.92, 27.20, 29.92),
                  ("copper0", 28.175, 24.90, 28.175, 26.30)],
    # ★ 2026-12-28：`PC1/PC2/PC3` = TSSOP 底边**相邻三只脚**（connector10/11/12，0.65 mm 脚距）
    #   ⇒ 脚下留一块小方框给它自己并起来（v201 同一处口径）。
    "DATA_IN": [("copper0", 26.50, 15.30, 28.45, 16.20)],
}
POWER_FIRST = ("GND", "5V")
