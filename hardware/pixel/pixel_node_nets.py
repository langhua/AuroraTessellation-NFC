# -*- coding: utf-8 -*-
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
    # ★ v201：`U1` 换 QFN20（`CH32V006F8U7`）⇒ 多出 `EPAD`（脚 0，内部 VSS）也要接 GND（用户 2026-09-26 定 ✓）
    "GND":      [("D5", "#3"), ("D5", "#8"), ("D3", "A1"), ("D3", "A2"), ("C1", "#1"),
                 ("U1", "VSS"), ("U1", "EPAD"),
                 # ★ 热过孔 9 只（`EPAD_VIA1..9`，在 `.fzp` 的 GND `<bus>` 里与 EPAD 同块铜）：
                 #   网表里列出来 ⇒ 布线器把它们当**本网**（不当障碍 ✓）、再按同 bus 折成 EPAD 一个节点 ✓
                 ("U1", "EPAD_VIA1"), ("U1", "EPAD_VIA2"), ("U1", "EPAD_VIA3"),
                 ("U1", "EPAD_VIA4"), ("U1", "EPAD_VIA5"), ("U1", "EPAD_VIA6"),
                 ("U1", "EPAD_VIA7"), ("U1", "EPAD_VIA8"), ("U1", "EPAD_VIA9"),
                 ("C2", "#1"), ("C3", "#1"), ("LED2", "GND"),
                 ("J1", "#2"), ("J2", "#2"), ("TP3", "PAD"), ("R6", "#2"), ("U2", "GND"),
                 ("SW1", "4"), ("D9", "A")],
    "5V":       [("U1", "VDD"), ("U1", "PD7"), ("C2", "#2"), ("C3", "#2"), ("LED2", "VDD"),
                 ("D4", "3"), ("R2", "#2"), ("U2", "VO-"), ("D5", "#1")],
    "5V_IN":    [("J1", "#1"), ("J2", "#1"), ("U2", "VI+"), ("D5", "#2")],
    # ★★ 2026-12-28（用户定 ✓）：把**相邻的 PC1/PC2/PC3 并成一张网**（`DATA_IN`，仍经 R3 串阻 ✓）——
    #   台架（面包板）上就是靠「把候选 RX 脚短接」治住浮空噪声骗 `pick_rx_pin()` 的（见
    #   `ch32v006-migration.md` §10.19）；PCB 上 PC1/PC2/PC3 三只脚本来就在一起（TSSOP 右列 10/11/12、
    #   QFN 底边 7/8/9），并到 `PC1` 那张网 ✓（`PC0/PC4/PC5` 仍空着 ✓）。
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
    # ★ v201（U1 = QFN20 `CH32V006F8U7`）：U1 的 connector 号与 TSSOP20 不同
    #   （PD7 3→0、VSS 6→3、VDD 8→5、PC1 10→7、PC6 15→12、PD1 17→14、PD2 18→15、
    #    PD5 1→18、PD6 2→19），并多出 EPAD = connector20（接 GND）
    "RC":        {"R1.connector1", "C1.connector1", "D4.connector0", "U1.connector18",
                  "U1.connector19"},
    "GND":       {"D3.connector0", "D3.connector1", "C1.connector0", "U1.connector3",
                  "U1.connector20",
                  "C2.connector0", "C3.connector0", "LED2.connector1", "J1.connector1",
                  "J2.connector1", "TP3.connector0", "R6.connector1", "U2.connector0",
                  "D5.connector2", "D5.connector7", "SW1.connector3",
                  "D9.connector1"},
    "5V":        {"U1.connector5", "U1.connector0", "C2.connector1", "C3.connector1",
                  "LED2.connector3", "D4.connector2", "R2.connector1", "U2.connector1",
                  "D5.connector0"},
    "5V_IN":     {"J1.connector0", "J2.connector0", "U2.connector2", "D5.connector1"},
    "DATA_IN":   {"U1.connector7", "U1.connector8", "U1.connector9", "R3.connector0"},
    "DATA_IN_C": {"R3.connector1", "J1.connector2", "R2.connector0", "R7.connector1",
                  "D5.connector4"},
    "DATA_OUT":  {"U1.connector15", "R4.connector0"},
    "DATA_OUT_C": {"R4.connector1", "J2.connector2", "R8.connector0"},
    "SWIO":      {"U1.connector14", "SW1.connector1", "TP1.connector0", "D5.connector3"},
    "SWIO_FLASH": {"SW1.connector2", "R7.connector0"},
    "TX_ALT":    {"SW1.connector0", "R8.connector1"},
    "LED_DIN":   {"U1.connector12", "R5.connector0", "TP2.connector0"},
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
    # ★ v201：`U1`（QFN20）左脚 `PC6` = `LED_DIN` 的出口道（往西 1.2 mm）——
    #   不占住它，`LED_DIN` 的起点格就会被别的网压死（实测 `--escape-cost` 那轮就是）
    "LED_DIN": [("copper0", 27.65, 11.625, 26.45, 11.625)],
    # ★ 2026-12-28：`DATA_IN` 多了 PC2/PC3 两只脚后，`SWIO`（左脚 PD1 @(27.975,10.825)）的
    #   起步格被挤没了（实测 `--tries=6` 六种次序全报「起点格空」）⇒ 同样给 SWIO 留一条出口道。
    "SWIO": [("copper0", 27.60, 10.825, 26.40, 10.825)],
    # ★ 2026-12-28：`D5`（TPD4E05U06，底边 rot270）右列 0.5 mm 脚距的**五只脚各留一条同排道** ——
    #   实测不加时 `5V`/`5V_IN`/`SWIO`/`DATA_IN_C` 会互相把对方的脚绕死在口袋里（15/16 卡这儿）。
    "5V": [("copper0", 23.06, 27.92, 27.20, 27.92)],
    "5V_IN": [("copper0", 23.06, 28.42, 27.20, 28.42)],
    "GND": [("copper0", 23.06, 28.92, 27.20, 28.92)],
}
SEED_MM["SWIO"] += [("copper0", 23.06, 29.42, 27.20, 29.42)]
SEED_MM["DATA_IN_C"] = [("copper0", 23.06, 29.92, 27.20, 29.92)]
# ★ 2026-12-28：`PC1/PC2/PC3` 就是 QFN20 底边的**相邻三只脚**（connector7/8/9，0.4 mm 脚距）
#   ⇒ 在脚下留一块小方框给 `DATA_IN` 自己把三只脚并起来（不用绕全板）。
SEED_MM["DATA_IN"] = [("copper0", 28.60, 13.60, 30.10, 14.50)]
# ★ 2026-12-28：`H1`（Ø2.2 安装孔 @(33,3)）按 **1.0 mm** 净距挡之后，右上角那块（`C2`↔`C3`）
#   的 `5V` 一直连不上（实测 15/16 就差这一段）⇒ 给它留一条「从 C2 左盘下去、y=6.6 横到底、
#   再上到 C3 下盘」的道（都在孔净距圈**外** ✓）。
SEED_MM["5V"] += [("copper0", 31.275, 5.60, 31.275, 6.60),
                  ("copper0", 31.275, 6.60, 34.50, 6.60),
                  ("copper0", 34.50, 6.60, 34.50, 8.10)]
POWER_FIRST = ("GND", "5V")
