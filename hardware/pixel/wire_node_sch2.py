# -*- coding: utf-8 -*-
r"""`pixel-node-sch-v200.fzz` —— 节点板原理图 **接线（v40 风格：母线 + 走线，不撒网标签）**

用户 2026-12-26 定：照 `pixel-schematic-v40.fzz` 的**风格** ——
  · **两条（三条）母线**横在顶上：`GND` / `5V_IN` / `5V`，各支路竖着接下来；
  · **接地用接地符号**（`GroundModuleID`）—— 本仓的接地符号不带连接器、靠 Fritzing 的
    "地脚名 ∈ {GND,VSS} 归一张网" 规则连（`sch_net.ground_links` ✓）；
  · **不撒网标签**（v40 只有 RC×2 一个网名；这里一个都不用 ✓ 全部照走线）；
  · **每个件带位号 + 值**（`titleGeometry` ✓ —— v40 也是这样）。

输入：`_work/_v200_canvas.fzz` ＋ `_work/_v200_pins.py`；输出：`pixel-node-sch-v200.fzz`。
接线表是**整根折线**（不手拆结点 ✓）—— `split_junctions()` 会把折线的每一段在
"别的段端点 / 本网脚位" 处自动断开（不然会撞 `跨网假接头` 那条闸门 ✗）。
"""
import importlib.util
import os
import sys
import zipfile
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
VER = sys.argv[1] if len(sys.argv) > 1 else "v201"
CANVAS = os.path.join(HERE, "_work", "_%s_canvas.fzz" % VER)
PINSF = os.path.join(HERE, "_work", "_%s_pins.py" % VER)
OUT = os.path.join(HERE, "pixel-node-sch-%s.fzz" % VER)
sys.path.insert(0, r"F:\git\fritzing-parts-langhua\tools")
import sch_net as SN            # 接地符号的几何（唯一实现 ✓）
import sch_textgap as TG        # 文字 ↔ 被绘制对象 净距（唯一实现 ✓ 2027-01-01 接入）

MI0 = 91100000

# ── 母线（横向）──────────────────────────────────────────────────────────────
# 三条母线的**上下顺序按"支路多的靠下"**排 ✓：5V 有 9 根支路 ⇒ 最靠下（贴着电路区）⇒ 一根都不跨母线 ✓；
# 5V_IN 只有 4 根 ⇒ 放中间（它只跨 5V 母线 2 处）；GND 在顶（惯例 ✓）。
# （原来的顺序 GND/5V/5V_IN ⇒ 9 根 5V 支路全在跨 5V_IN 母线 ⇒ 十字交叉 30；改完 23 ✓）
RAIL_GND = -128.0
RAIL_5IN = -100.0
RAIL_5V = -72.0

# ── 走线（net, 折线）───────────────────────────────────────────────────────
LINES_V201 = [
    # ── GND：顶母线 ＋ 左竖 ＋ 模拟段底母线 ──
    ("GND", [(32, RAIL_GND), (682, RAIL_GND)]),
    ("GND", [(32, RAIL_GND), (32, 330)]),
    ("GND", [(32, 330), (486.3, 330)]),
    ("GND", [(15.38, 62.18), (32, 62.18)]),                  # J1.2
    ("GND", [(700, 58.11), (682, 58.11), (682, RAIL_GND)]),  # J2.2
    ("GND", [(110.27, -24.07), (32, -24.07)]),               # U2.GND
    ("GND", [(192.20, 67.44), (192.20, 80)]),                # C3.2（GND）
    ("GND", [(237.2, 67.44), (237.2, 80), (32, 80)]),        # C2.-
    # ★ v201（U1 换 QFN20）：`VSS` 在左脚、`EPAD` 在顶边 ⇒ 两只先合到 x=352 的竖线，再走**底** GND 母线
    #   （走顶上那条会跨 5V/5V_IN 母线；x=384 绕开 D9 本体且离 D9.A 脚 11 单位 ✓）
    ("GND", [(365.40, 57.60), (354, 57.60), (354, 240), (384, 240), (384, 330)]),   # U1.VSS → 底 GND 母线
    ("GND", [(381.60, 5.40), (381.60, -4), (354, -4), (354, 57.60)]),                # U1.EPAD → U1.VSS
    ("GND", [(276.44, 266), (276.44, 330)]),                 # R6.2
    ("GND", [(300, 247.44), (300, 330)]),                    # C1.2
    ("GND", [(160, 192), (160, 206), (148, 206), (148, 330)]),   # D3.A1/A2
    ("GND", [(400.35, 306), (400.35, 330)]),                 # TP2（短桩，贴着底母线 ✓）
    # ── 5V：顶母线 ＋ 各支路 ──
    ("5V", [(96.44, RAIL_5V), (672, RAIL_5V)]),
    ("5V", [(110.27, -12.91), (100, -12.91), (100, RAIL_5V)]),      # U2.VO-（往右会穿 U2 本体 ✗）
    ("5V", [(192.20, 40.44), (192.20, RAIL_5V)]),                   # C3.1（5V）
    ("5V", [(237.2, 40.44), (237.2, RAIL_5V)]),                     # C2.+
    ("5V", [(96.44, 103.87), (96.44, RAIL_5V)]),                    # R2.2
    ("5V", [(269.24, 118.36), (269.24, RAIL_5V)]),                  # D4.3（5V）
    ("5V", [(365.40, 30.60), (346, 30.60), (346, RAIL_5V)]),        # U1.PD7（左脚）
    ("5V", [(390.60, 91.80), (390.60, 104), (338, 104), (338, RAIL_5V)]),   # U1.VDD（底边）
    ("5V", [(664, 82), (672, 82), (672, RAIL_5V)]),                 # LED2.VDD
    ("5V", [(560.45, -27.4), (560.45, RAIL_5V)]),                   # D5.CH1
    # ── 5V_IN：顶母线 ＋ 支路 ──
    ("5V_IN", [(28, RAIL_5IN), (690, RAIL_5IN)]),
    ("5V_IN", [(15.38, 71.18), (28, 71.18), (28, RAIL_5IN)]),       # J1.1
    ("5V_IN", [(700, 49.11), (690, 49.11), (690, RAIL_5IN)]),       # J2.1
    ("5V_IN", [(166.07, -18.49), (180, -18.49), (180, RAIL_5IN)]),  # U2.VI+
    ("5V_IN", [(560.45, -18.4), (552, -18.4), (552, RAIL_5IN)]),    # D5.CH2
    # ── 模拟前级 ──
    ("COIL_A", [(40.45, 190.44), (77.2, 190.44), (107.2, 190.44),
                (107.2, 170), (193, 170), (193, 180)]),
    ("COIL_B", [(40.45, 244.44), (77.2, 244.44), (107.2, 244.44),
                (193, 244.44), (193, 218)]),
    ("COIL_B", [(77.2, 217.44), (77.2, 244.44)]),
    ("COIL_B", [(107.2, 217.44), (107.2, 244.44)]),
    ("BR+", [(226, 192), (240.44, 192)]),                       # D3.C1 → R1.match
    ("BR+", [(226, 206), (226, 192)]),                          # D3.C2
    ("BR+", [(240.44, 139.96), (240.44, 266)]),                 # D4.2(BR+) → R1 → R6
    ("BR+", [(240.44, 180.00), (315.35, 180.00), (315.35, 257.56)]),   # D9.K
    ("GND", [(372.95, 257.56), (372.95, 330.00)]),                     # D9.A → GND 母线
    ("RC", [(276.44, 192), (300, 192)]),                       # R1.2（RC 脚）→ 主干
    ("RC", [(300, 192), (300, 220.44)]),                        # → C1.1
    # ★ v201：PD5/PD6 在 U1 **顶边**（相邻 9 单位）⇒ 只能从上往下接，两条分两层进
    ("RC", [(300, 192), (330, 192), (330, -22), (399.60, -22), (399.60, 5.40)]),   # → U1.PD5
    ("RC", [(330, -12), (390.60, -12), (390.60, 5.40)]),                           # → U1.PD6
    ("RC", [(298.04, 139.96), (330, 139.96)]),                  # D4.1(RC) → 主干
    # ── 右侧四颗串阻 ──
    ("DATA_OUT", [(426.60, 5.40), (426.60, -14), (530, -14), (530, 34), (540.44, 34)]),   # U1.PD2（顶边）
    ("DATA_OUT_C", [(576.44, 34), (600, 34), (600, 67.11), (700, 67.11)]),
    # 鐘开关 SW1：公共(2) -> PD1（SWIO）；1 -> R7 -> DATA_IN_C（出厂烧录）；3 -> R8 -> DATA_OUT_C（备用 TX）
    ("SWIO", [(451.80, 30.60), (516, 30.60)]),                 # U1.PD1（右边）
    ("SWIO", [(516, 30.60), (516, 210)]),
    ("SWIO_FLASH", [(525, 210), (525, 193.87)]),
    ("TX_ALT", [(507, 210), (507, 193.87)]),
    ("DATA_OUT_C", [(471, 193.87), (455, 193.87), (455, 240), (612, 240), (612, 67.11)]),
    ("DATA_IN_C", [(561, 193.87), (596, 193.87)]),
    ("DATA_IN_C", [(648.65, -0.4), (648.65, 20), (590, 20), (590, 180), (596, 180)]),
    ("GND", [(486.3, 232.5), (486.3, 330)]),
    # ★ v202：`TP3`（`SWIO`，出厂烧录）接在 SWIO 竖线 x=516 上（脚在 (545,50)）
    ("SWIO", [(516, 62), (545, 62)]),                           # → TP3
    # ★ v202：`TP4`（`DATA_IN` = PC1/PC2/PC3，三只脚一张网 ⇒ 只要 1 个盘）从横线 y=162 往下一小段
    ("DATA_IN", [(420, 150), (420, 162)]),                      # → TP4
    # ★ v202：`HS_U1`（散热盘底托，1 只脚 `EPAD_VIA1` = GND）短线落底母线（脚在 (430.35,306)）
    ("GND", [(430.35, 306), (430.35, 330)]),                     # → HS_U1
    ("SWIO", [(560.45, -0.4), (560.45, 14), (516, 14), (516, 30.6)]),   # D5.CH3 → 竖线
    ("LED_DIN", [(451.80, 48.60), (524, 48.60), (524, 82), (540.44, 82)]),   # U1.PC6（右边）
    ("LED_DIN", [(530, 82), (530, 95)]),                       # → TP1（挪到下面空旷处 ✓）
    ("LED_DIN_L", [(576.44, 82), (600, 82), (600, 93), (643, 93)]),
    ("DATA_IN", [(408.60, 91.80), (408.60, 162), (540.44, 162)]),
    ("DATA_IN_C", [(15.38, 53.18), (24, 53.18), (24, 352), (596, 352),
                   (596, 162), (576.44, 162)]),                 # 绕外围一圈（同 v40 那根青线）
    ("DATA_IN_C", [(60.44, 103.87), (24, 103.87)]),             # R2.1
]

LINES_V200 = [
    # ── GND：顶母线 ＋ 左竖 ＋ 模拟段底母线 ──
    ("GND", [(32, RAIL_GND), (682, RAIL_GND)]),
    ("GND", [(32, RAIL_GND), (32, 330)]),
    ("GND", [(32, 330), (486.3, 330)]),
    ("GND", [(15.38, 62.18), (32, 62.18)]),                  # J1.2
    ("GND", [(700, 58.11), (682, 58.11), (682, RAIL_GND)]),  # J2.2
    ("GND", [(110.27, -24.07), (32, -24.07)]),               # U2.GND
    ("GND", [(192.20, 67.44), (192.20, 80)]),                # C3.2（GND）
    ("GND", [(237.2, 67.44), (237.2, 80), (32, 80)]),        # C2.-
    ("GND", [(370, 114), (352, 114), (352, RAIL_GND)]),      # U1.VSS
    ("GND", [(276.44, 266), (276.44, 330)]),                 # R6.2
    ("GND", [(300, 247.44), (300, 330)]),                    # C1.2
    ("GND", [(160, 192), (160, 206), (148, 206), (148, 330)]),   # D3.A1/A2
    ("GND", [(400.35, 306), (400.35, 330)]),                 # TP3（短桩，贴着底母线 ✓）
    # ── 5V：顶母线 ＋ 各支路 ──
    ("5V", [(96.44, RAIL_5V), (672, RAIL_5V)]),
    ("5V", [(110.27, -12.91), (100, -12.91), (100, RAIL_5V)]),      # U2.VO-（往右会穿 U2 本体 ✗）
    ("5V", [(192.20, 40.44), (192.20, RAIL_5V)]),                   # C3.1（5V）
    ("5V", [(237.2, 40.44), (237.2, RAIL_5V)]),                     # C2.+
    ("5V", [(96.44, 103.87), (96.44, RAIL_5V)]),                    # R2.2
    ("5V", [(269.24, 118.36), (269.24, RAIL_5V)]),                  # D4.3（5V）
    ("5V", [(370, 66), (360, 66), (360, RAIL_5V)]),                 # U1.PD7
    ("5V", [(370, 146), (344, 146), (344, RAIL_5V)]),               # U1.VDD
    ("5V", [(664, 82), (672, 82), (672, RAIL_5V)]),                 # LED2.VDD
    ("5V", [(560.45, -27.4), (560.45, RAIL_5V)]),                   # D5.CH1
    # ── 5V_IN：顶母线 ＋ 支路 ──
    ("5V_IN", [(28, RAIL_5IN), (690, RAIL_5IN)]),
    ("5V_IN", [(15.38, 71.18), (28, 71.18), (28, RAIL_5IN)]),       # J1.1
    ("5V_IN", [(700, 49.11), (690, 49.11), (690, RAIL_5IN)]),       # J2.1
    ("5V_IN", [(166.07, -18.49), (180, -18.49), (180, RAIL_5IN)]),  # U2.VI+
    ("5V_IN", [(560.45, -18.4), (552, -18.4), (552, RAIL_5IN)]),    # D5.CH2
    # ── 模拟前级 ──
    ("COIL_A", [(40.45, 190.44), (77.2, 190.44), (107.2, 190.44),
                (107.2, 170), (193, 170), (193, 180)]),
    ("COIL_B", [(40.45, 244.44), (77.2, 244.44), (107.2, 244.44),
                (193, 244.44), (193, 218)]),
    ("COIL_B", [(77.2, 217.44), (77.2, 244.44)]),
    ("COIL_B", [(107.2, 217.44), (107.2, 244.44)]),
    ("BR+", [(226, 192), (240.44, 192)]),                       # D3.C1 → R1.match
    ("BR+", [(226, 206), (226, 192)]),                          # D3.C2
    ("BR+", [(240.44, 139.96), (240.44, 266)]),                 # D4.2(BR+) → R1 → R6
    ("BR+", [(240.44, 180.00), (315.35, 180.00), (315.35, 257.56)]),   # D9.K
    ("GND", [(372.95, 257.56), (372.95, 330.00)]),                     # D9.A → GND 母线
    ("RC", [(276.44, 192), (300, 192)]),                       # R1.2（RC 脚）→ 主干
    ("RC", [(300, 192), (300, 220.44)]),                        # → C1.1
    ("RC", [(300, 192), (330, 192), (330, 34), (370, 34)]),     # → U1.PD5
    ("RC", [(330, 50), (370, 50)]),                             # → U1.PD6
    ("RC", [(298.04, 139.96), (330, 139.96)]),                  # D4.1(RC) → 主干
    # ── 右侧四颗串阻 ──
    ("DATA_OUT", [(502, 34), (540.44, 34)]),
    ("DATA_OUT_C", [(576.44, 34), (600, 34), (600, 67.11), (700, 67.11)]),
    # 鐘开关 SW1：公共(2) -> PD1（SWIO）；1 -> R7 -> DATA_IN_C（出厂烧录）；3 -> R8 -> DATA_OUT_C（备用 TX）
    ("SWIO", [(502, 50), (520, 50)]),
    ("SWIO", [(516, 50), (516, 210)]),
    ("SWIO_FLASH", [(525, 210), (525, 193.87)]),
    ("TX_ALT", [(507, 210), (507, 193.87)]),
    ("DATA_OUT_C", [(471, 193.87), (455, 193.87), (455, 240), (612, 240), (612, 67.11)]),
    ("DATA_IN_C", [(561, 193.87), (596, 193.87)]),
    ("DATA_IN_C", [(648.65, -0.4), (648.65, 20), (590, 20), (590, 180), (596, 180)]),
    ("GND", [(486.3, 232.5), (486.3, 330)]),
    ("SWIO", [(560.45, -0.4), (560.45, 14), (520, 14), (520, 50)]),   # D5.CH3 → TP1 那根
    ("LED_DIN", [(502, 82), (540.44, 82)]),
    ("LED_DIN", [(530, 82), (530, 95)]),                       # → TP2（挪到下面空旷处 ✓）
    ("LED_DIN_L", [(576.44, 82), (600, 82), (600, 93), (643, 93)]),
    ("DATA_IN", [(502, 162), (540.44, 162)]),
    ("DATA_IN_C", [(15.38, 53.18), (24, 53.18), (24, 352), (596, 352),
                   (596, 162), (576.44, 162)]),                 # 绕外围一圈（同 v40 那根青线）
    ("DATA_IN_C", [(60.44, 103.87), (24, 103.87)]),             # R2.1
]

# ── 2026-12-28 用户要求（v200/v201 都改）：**PC1/PC2/PC3 并在一起** ⇒ 三脚全并到 `DATA_IN`
#   （面包板依据见 ch32v006-migration.md §10.19）。PC1 本就在 DATA_IN 里（经 R3 串阻）；
#   PC2 / PC3 原先悬空，这里各补一根线并到 DATA_IN。
LINES = LINES_V200 if VER == "v200" else LINES_V201
if VER == "v200":
    # TSSOP：connector11=PC2 @(502,146)、connector12=PC3 @(502,130)、DATA_IN 横线 y=162（(502)…(540.44)）
    # ⚠ 竖线不能落在 x=502…516 之间：离 pin 列要 ≥7.2、离 SWIO 竖线 x=516 也要 ≥7.2（14 < 14.4 无解）
    #   ⇒ 从脚先右出、越过 SWIO 竖线（十字交叉）再下折回 DATA_IN 横线。
    LINES += [
        ("DATA_IN", [(502, 130), (524, 130), (524, 162)]),
        ("DATA_IN", [(502, 146), (530, 146), (530, 162)]),
    ]
else:
    # QFN：connector8=PC2 @(417.60,91.80)、connector9=PC3 @(426.60,91.80)、DATA_IN 竖线 x=408.60（91.80…162）
    LINES += [
        ("DATA_IN", [(417.60, 91.80), (417.60, 120), (408.60, 120)]),
        ("DATA_IN", [(426.60, 91.80), (426.60, 130), (408.60, 130)]),
    ]

# ★★ v202（2027-01-01 用户：「电阻应该顺时针旋转 90°，这样线条看起来简单，简单即是美」）：
#   `R6` 转成竖的（`make_node_sch.ROT90CW`）⇒ 它 **2 脚**从 `(276.44,266)` 挪到 `(240.44,302)`
#   ⇒ 那条 GND 线跟着换成竖直的：`BR+ → R6.1 → R6.2 → 底边 GND 母线` 变成**一整条直线** ✓。
#   （只改 v202：v200/v201 的交付件里 `R6` 还是横的，线也不动。）
if VER == "v202":
    LINES = [(n, p) for (n, p) in LINES
             if not (n == "GND" and p == [(276.44, 266), (276.44, 330)])]
    LINES.append(("GND", [(240.44, 302), (240.44, 330)]))
    # ★★ 2027-01-01 晚（用户：「C4、C5 应该跟 L1 垂直居中对齐」）⇒ 两只电容各**下移 13.5**，
    #   脚位从 190.44 / 217.44 变成 **203.94 / 230.94**：
    #   · `COIL_A`（`L1.c0` + 两只电容的**上**脚 + `D3.connector5`）：从 `L1.c0` 先往东到 x=50、
    #     下到 203.94、再沿电容上沿往东到 `C5.1`，然后照旧上到 y=170 去 D3；
    #   · `COIL_B` 的底母线（y=244.44）**不动**，只把两只电容那两根小竖线的起点改到 230.94。
    LINES = [(n, p) for (n, p) in LINES if n not in ("COIL_A", "COIL_B")]
    LINES += [
        ("COIL_A", [(40.45, 190.44), (50, 190.44), (50, 203.94),
                    (107.2, 203.94), (107.2, 170), (193, 170), (193, 180)]),
        ("COIL_B", [(40.45, 244.44), (77.2, 244.44), (107.2, 244.44),
                    (193, 244.44), (193, 218)]),
        ("COIL_B", [(77.2, 230.94), (77.2, 244.44)]),
        ("COIL_B", [(107.2, 230.94), (107.2, 244.44)]),
    ]

# ── 接地符号（脚落点；一根短引线 + 一个符号）────────────────────────────────
GROUNDS = [
    ((620, RAIL_GND), None),            # 顶母线上挂一个
    # ★★ 2027-01-01 晚（用户：Fritzing 报「16 中的 15 网络布线完成 — 1 个接插件仍然需要布线」）：
    #   原来符号的脚**直接压在 `LED2.GND` 脚上、一根线都不画**（只写 `<connect>`）⇒ 我们的
    #   `check_netlist` 认它（靠 `sch_net.ground_links` 的「脚名归地」），**Fritzing 不认** ✗
    #   （`docs/schem-drawing-rules.md` B3.1.2 第 3 条：「符号是元件 ⇒ **必须有引线接上**」）
    #   ⇒ 改成**符号往下挪一格、接一根竖线**（同 `D5` 那两个的做法）。
    ((664, 124), [(664, 110), (664, 124)]),        # LED2.GND（脚名 GND ⇒ 归地 ✓）
    ((548, -9.4), [(560.45, -9.4), (548, -9.4)]),     # D5.GND 脚 3
    ((662, -18.4), [(648.65, -18.4), (662, -18.4)]),  # D5.GND 脚 8
]

TITLE_KEY = ["", "mn", "mpn", "part number", "voltage", "capacitance", "resistance", "tolerance"]

LBL_SHIFT = {}   # 位号块微调（挪开压线的，按需要填 "C1": (dx, dy)）
if VER == "v202":
    # ★ R6 转 90° 后位号块默认落在**本体正上方**（`box[1] − 12 − 6·行数`）⇒ 正好压在那根竖直的 `BR+` 线上
    #   ⇒ 挪到**本体右侧**（x = 盒右缘 +2、y 对齐本体中心 − 半块高）。
    LBL_SHIFT["R6"] = (9.2, 39.0)

# 位号块放**本体下方**的件（右侧四颗串阻的上面是 D5 本体/走线 ⇒ 上面放不下 ✗）
LBL_BELOW = ()   # （试过把右侧串阻的位号放到本体下方 ✗ 反而压到下面的线 ⇒ 留空 ✓）


def title_keys(ref):
    """位号行显示哪些属性（★ 面包板件里 R 也被写过 capacitance/voltage 的脏字段 ⇒ 必须按类挑 ✗ 全显示就成垃圾 ✓）"""
    if ref.startswith("R"):
        return ["", "tolerance", "resistance"]
    if ref.startswith("C5") or ref.startswith("C4"):
        return ["", "capacitance"]
    if ref.startswith("C"):
        return ["", "voltage", "capacitance"]
    if ref.startswith("TP"):
        return [""]
    return ["", "part number"]


def _box_gap(a, b):
    """两个外接框的净距（相交 = 0）"""
    dx = max(b[0] - a[2], a[0] - b[2], 0.0)
    dy = max(b[1] - a[3], a[1] - b[3], 0.0)
    return (dx * dx + dy * dy) ** 0.5


def _cand_near(ob, w, h):
    """位号块在**自己本体四周**的候选位（左上角）—— 按「离本体多远」**从小到大**排 ✓

    ★ 为什么要有这个 ✗：`sch_textgap.repair()` 的排序键是「**离原位多远**」✓（它假定原位最好），
      而原位（本体正上方）在拥挤处**本身就压线** ⇒ 它会把文字**越推越远**（实测 `SW1` 推到 27 单位、
      `R4` 27 单位外 ✗）⇒ 用户 2027-01-01：「**文字应该离自己的元件尽可能地近**」✓。
    """
    x0, y0, x1, y1 = ob
    out = []
    xs, x = [], x0 - w
    while x <= x1 + 1e-9:
        xs.append(x)
        x += max(1.0, w / 4.0)
    ys, y = [], y0 - h
    while y <= y1 + 1e-9:
        ys.append(y)
        y += max(1.0, h / 4.0)
    for g in (1.2, 1.8, 2.4, 3.0, 3.6, 4.2, 5.0, 6.0, 7.0, 8.0, 9.0,
              10.5, 12.0, 14.0, 16.0, 18.0, 21.0, 24.0, 28.0):
        for x in xs:
            out.append((x, y0 - h - g))        # 本体上方
            out.append((x, y1 + g))           # 本体下方
        for y in ys:
            out.append((x0 - w - g, y))       # 本体左方
            out.append((x1 + g, y))           # 本体右方
    out.sort(key=lambda c: _box_gap((c[0], c[1], c[0] + w, c[1] + h), ob))
    return out


def _aligned_cand(ob, w, h, gs=(1.2, 1.8, 2.4, 3.0, 3.6, 4.2, 5.0, 6.0, 7.0, 8.0, 9.0, 10.5, 12.0)):
    """**对齐**的候选位（用户 2027-01-01：「文字应居中对齐或左对齐自己的元件」）——
    上/下：**居中**（先）或**左缘对齐**；左/右：**居中**或**上缘对齐**"""
    x0, y0, x1, y1 = ob
    cx = (x0 + x1) / 2.0 - w / 2.0
    cy = (y0 + y1) / 2.0 - h / 2.0
    out = []
    for g in gs:
        out += [(cx, y0 - h - g), (x0, y0 - h - g),      # 上方：居中 / 左对齐
                (cx, y1 + g), (x0, y1 + g),              # 下方：居中 / 左对齐
                (x0 - w - g, cy), (x0 - w - g, y0),      # 左方：居中 / 顶对齐
                (x1 + g, cy), (x1 + g, y0)]              # 右方：居中 / 顶对齐
    return out


def _is_aligned(box, ob, tol=0.8):
    """这个位号块是否**贴着本体对齐**（上/下 ⇒ 居中或左缘；左/右 ⇒ 居中或顶缘）"""
    above = box[3] <= ob[1] + tol
    below = box[1] >= ob[3] - tol
    if above or below:
        return (abs((box[0] + box[2]) / 2.0 - (ob[0] + ob[2]) / 2.0) <= tol
                or abs(box[0] - ob[0]) <= tol)
    return (abs((box[1] + box[3]) / 2.0 - (ob[1] + ob[3]) / 2.0) <= tol
            or abs(box[1] - ob[1]) <= tol)


def _set_label(el, t, box, fs, root):
    """把位号块挪到 `box` 的左上角（同时更新 `xOffset/yOffset` ✓ 与 `t["box"]` ✓）"""
    el.set("x", "%.4f" % box[0])
    el.set("y", "%.4f" % (box[1] - 0.25 * fs))
    me = TG.instances(root).get(str(t["mi"]))
    loc = me["loc"] if me else (0.0, 0.0)
    el.set("xOffset", "%.4f" % (box[0] - loc[0]))
    el.set("yOffset", "%.4f" % (box[1] - 0.25 * fs - loc[1]))
    t["box"] = box


def _pull_closer(root, texts, objs, gap_u, pairs, rounds=4, align_max=6.0):
    """把每个位号块**拉回自己元件旁边**（判据仍是 `sch_textgap` 那一份 ✓）——
    优先级：**对齐**（居中 / 左对齐，且离本体 ≤ `align_max`）> **离本体更近**；
    两个都要求**零违例** ✓。
    ★ 为什么「对齐」要带**距离上限** ✗：实测 `R4`（周围全是线）附近没有干净的对齐位
      ⇒ 不加限制会把它推到 **27 单位**外只为"对齐"✗ —— 那又变回「离元件太远」✗。"""
    moved = 0
    for _ in range(rounds):
        changed = False
        mine = [q for q in texts if q["kind"] == "位号块"]
        mine.sort(key=lambda q: -_box_gap(q["box"], TG.owner_box(q, objs) or q["box"]))
        for t in mine:
            ob = TG.owner_box(t, objs)
            if ob is None:
                continue
            el = t["el"]
            fs = float(el.get("fontSize") or 5.0)
            w = t["box"][2] - t["box"][0]
            h = t["box"][3] - t["box"][1]
            cur_gap = _box_gap(t["box"], ob)
            cur_score = (0 if (_is_aligned(t["box"], ob) and cur_gap <= align_max) else 1,
                         cur_gap)
            best, bs = None, cur_score
            for cand in _aligned_cand(ob, w, h) + _cand_near(ob, w, h):
                box = (cand[0], cand[1], cand[0] + w, cand[1] + h)
                g = _box_gap(box, ob)
                sc = (0 if (_is_aligned(box, ob) and g <= align_max) else 1, g)
                if sc >= bs:
                    continue
                if TG.bad_for_box(root, box, t, texts, objs, gap_u, pairs):
                    continue
                best, bs = box, sc
                if sc[0] == 0:
                    break                       # 找到「对齐又干净」的了（候选按距离升序）
            if best is None:
                continue
            _set_label(el, t, best, fs, root)
            moved += 1
            changed = True
        if not changed:
            break
    return moved


def load_mod(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def split_junctions(segs, cuts):
    """把每段在「别的段端点 / 本网脚位」处断开 ⇒ 结点都是真端点（不然撞假接头闸门）"""
    out = []
    for (a, b) in segs:
        (x0, y0), (x1, y1) = a, b
        horiz = abs(y0 - y1) < 1e-6
        pts = [a, b]
        for (cx, cy) in cuts:
            if (abs(cx - x0) < 1e-6 and abs(cy - y0) < 1e-6) or \
               (abs(cx - x1) < 1e-6 and abs(cy - y1) < 1e-6):
                continue
            if horiz and abs(cy - y0) < 1e-6 and min(x0, x1) < cx < max(x0, x1):
                pts.append((cx, cy))
            elif (not horiz) and abs(cx - x0) < 1e-6 and min(y0, y1) < cy < max(y0, y1):
                pts.append((cx, cy))
        pts.sort(key=lambda p: (p[0] - x0) ** 2 + (p[1] - y0) ** 2)
        for p, q in zip(pts, pts[1:]):
            out.append((p, q))
    return out


def main():
    pins = load_mod(PINSF, "p_v200").PINS
    boxes = load_mod(PINSF, "p_v200").BOX
    NETS_F = "pixel_node_nets_v200.py" if VER == "v200" else "pixel_node_nets.py"
    nn = load_mod(os.path.join(HERE, NETS_F), "nn")

    z = zipfile.ZipFile(CANVAS)
    fzname = [n for n in z.namelist() if n.endswith(".fz")][0]
    root = ET.fromstring(z.read(fzname))
    insts = root.find("instances")

    parts = {}
    for it in insts:
        t = it.find("title").text.strip()
        mi = it.get("modelIndex")
        sv = it.find("views").find("schematicView")
        g = sv.find("geometry")
        parts[t] = (mi, float(g.get("x")), float(g.get("y")), sv)

    # ── 位号 + 值（`titleGeometry`，照 v40 的形状 ✓）─────────────────────────
    for t, (mi, px, py, sv) in parts.items():
        box = boxes.get(mi)
        if not box:
            continue
        keys = title_keys(t)
        shx, shy = LBL_SHIFT.get(t, (0.0, 0.0))
        dy = (box[3] + 4.0 if t in LBL_BELOW else box[1] - 12.0 - 6.0 * len(keys)) + shy
        gx, gy = px + box[0] + shx, py + dy
        tg = ET.SubElement(sv, "titleGeometry", {
            "visible": "true", "x": "%.3f" % gx, "y": "%.3f" % gy, "z": "6.5",
            "xOffset": "%.3f" % box[0], "yOffset": "%.3f" % dy,
            "textColor": "#000000", "fontSize": "5"})
        for k in keys:
            ET.SubElement(tg, "displayKey", {"key": k})

    buckets = {}

    def reg(pt, kw):
        buckets.setdefault((round(pt[0], 2), round(pt[1], 2)), []).append(kw)

    # ① 脚
    pin_pts = {}
    for t, (mi, px, py, sv) in parts.items():
        p = pins.get(mi)
        if not p:
            continue
        cn = ET.SubElement(sv, "connectors")
        for cid, off in p.items():
            if cid == "__title__":
                continue
            pt = (px + off[0], py + off[1])
            c = ET.SubElement(cn, "connector", {"connectorId": cid, "layer": "schematic"})
            ET.SubElement(c, "geometry", {"x": "0", "y": "0"})
            cs = ET.SubElement(c, "connects")
            reg(pt, {"kind": "part", "title": t, "mi": mi, "cid": cid, "connects": cs})
            pin_pts[(t, cid)] = pt

    mi_next = [MI0]

    def new_mi():
        mi_next[0] += 1
        return str(mi_next[0])

    def emit(net, a, b):
        mi = new_mi()
        dx, dy = b[0] - a[0], b[1] - a[1]
        inst = ET.SubElement(insts, "instance", {
            "moduleIdRef": "WireModuleID", "modelIndex": mi,
            "path": ":/resources/parts/core/wire.fzp"})
        ET.SubElement(inst, "title").text = "Wire" + mi
        vw = ET.SubElement(inst, "views")
        sv = ET.SubElement(vw, "schematicView", {"layer": "schematicTrace"})
        ET.SubElement(sv, "geometry", {
            "z": "2.5", "x": "%.3f" % a[0], "y": "%.3f" % a[1],
            "x1": "0", "y1": "0", "x2": "%.3f" % dx, "y2": "%.3f" % dy,
            "wireFlags": "128"})
        ET.SubElement(sv, "wireExtras", {
            "mils": "9.7222", "color": nn.COLOR.get(net, "#404040"),
            "opacity": "1", "banded": "0"})
        cn = ET.SubElement(sv, "connectors")
        for i, pt in enumerate((a, b)):
            cid = "connector%d" % i
            c = ET.SubElement(cn, "connector", {"connectorId": cid,
                                                "layer": "schematicTrace"})
            ET.SubElement(c, "geometry", {"x": "0", "y": "0"})
            cs = ET.SubElement(c, "connects")
            reg(pt, {"kind": "wire", "mi": mi, "cid": cid, "connects": cs})

    # ★ 端点吸附到**精确脚位**（我一直写 40.44，实际 PINS 是 40.4377 ⇒ 会多出 0.002 的碎线 ✗）
    allpins = list(pin_pts.values()) + [g[0] for g in GROUNDS]

    def snap(pt):
        for q in allpins:
            if abs(q[0] - pt[0]) < 0.06 and abs(q[1] - pt[1]) < 0.06:
                return (round(q[0], 2), round(q[1], 2))
        return (round(pt[0], 2), round(pt[1], 2))

    for k, segs in enumerate(LINES):
        LINES[k] = (segs[0], [snap(p) for p in segs[1]])

    # ② 每张网的段（先按网汇总，再切开）
    by_net = {}
    for net, pts in LINES:
        for a, b in zip(pts, pts[1:]):
            by_net.setdefault(net, []).append(((round(a[0], 2), round(a[1], 2)),
                                               (round(b[0], 2), round(b[1], 2))))
    for net, segs in by_net.items():
        cuts = set()
        for (a, b) in segs:
            cuts.add(a)
            cuts.add(b)
        if net == "GND":
            for gpt, _stub in GROUNDS:
                cuts.add((round(gpt[0], 2), round(gpt[1], 2)))
        for (t, cid), pt in pin_pts.items():
            if pt and net in [n for n, s in nn.EXPECT.items() if (t + "." + cid) in s]:
                cuts.add((round(pt[0], 2), round(pt[1], 2)))
        nseg = 0
        for a, b in split_junctions(segs, cuts):
            if abs(a[0] - b[0]) < 1e-6 and abs(a[1] - b[1]) < 1e-6:
                continue
            emit(net, a, b)
            nseg += 1
        print("  %-11s %d 段" % (net, nseg))

    # ③ 接地符号（脚落在 pt；**也登记成端点** —— 不然撞 (B)「线画在脚上却没声明」）
    for i, (pt, stub) in enumerate(GROUNDS):
        if stub:
            emit("GND", stub[0], stub[1])
        gx, gy = SN.ground_geom(pt)
        mi = new_mi()
        inst = ET.SubElement(insts, "instance", {
            "moduleIdRef": "GroundModuleID", "modelIndex": mi,
            "path": ":/resources/parts/core/ground.fzp"})
        ET.SubElement(inst, "property", {"name": "voltage", "value": "0"})
        ET.SubElement(inst, "title").text = "Ground%d" % (i + 1)
        vw = ET.SubElement(inst, "views")
        sv = ET.SubElement(vw, "schematicView", {"layer": "schematic"})
        ET.SubElement(sv, "geometry", {"z": "3.0", "x": "%.3f" % gx, "y": "%.3f" % gy})
        cn = ET.SubElement(sv, "connectors")
        c = ET.SubElement(cn, "connector", {"connectorId": "connector0",
                                            "layer": "schematic"})
        ET.SubElement(c, "geometry", {"x": "0", "y": "0"})
        cs = ET.SubElement(c, "connects")
        reg(pt, {"kind": "part", "title": "Ground%d" % (i + 1), "mi": mi,
                 "cid": "connector0", "connects": cs})

    # ④ 点上两两互连
    for key, items in buckets.items():
        if len(items) < 2:
            continue
        for a in items:
            for b in items:
                if a is b:
                    continue
                layer = "schematic" if b["kind"] == "part" else "schematicTrace"
                ET.SubElement(a["connects"], "connect",
                              {"connectorId": b["cid"], "modelIndex": b["mi"], "layer": layer})

    # ⑤ ★★ 文字 ↔ 被绘制对象 净距（2027-01-01 用户：「文字尽量不跟线和元件重叠」）
    #   判据／自动修 = **共享实现** `sch_textgap`（与生成器闸门 / 渲染器**同一份**）——
    #   只挪**位号块**（纯文字，不碰任何几何）；优先级 = 不压任何东西 > 少移动。
    if VER == "v202":
        packed = {n: z.read(n).decode("utf-8", "replace")
                  for n in z.namelist() if n.endswith(".svg")}
        gap_u = TG.DEFAULT_MM / TG.MM
        texts, objs = TG.items(root, packed)
        pairs = TG.declared_pairs(root)
        n_before = len(TG.violations(root, texts, objs, gap_u, pairs))
        left, moves = TG.repair(root, texts, objs, gap_u, pairs)
        print("  文字净距：%d 对 → **%d 对**（挪位号块 %d 个）"
              % (n_before, left, len(moves)))
        for nm, old, new in moves:
            print("     %-7s (%7.1f,%7.1f) → (%7.1f,%7.1f)" % (nm, old[0], old[1], new[0], new[1]))
        # ★★ 再把每个位号块**拉回自己元件旁边**（用户 2027-01-01：「文字应该离自己的元件尽可能地近」）
        #   ——`repair()` 的排序键是「离原位多远」⇒ 拥挤处会越推越远（`SW1`/`R4` 被推到 27 单位外 ✗）；
        #   这里用**同一把判据**、只认「更近本体且零违例」的候选位。
        n_pull = _pull_closer(root, texts, objs, gap_u, pairs)
        left = len(TG.violations(root, texts, objs, gap_u, pairs))
        far = []
        for q in texts:
            if q["kind"] != "位号块":
                continue
            ob = TG.owner_box(q, objs)
            if ob:
                far.append((_box_gap(q["box"], ob), q["name"].split("+")[0]))
        far.sort(reverse=True)
        print("  再拉近：%d 个位号块；净距仍 **%d 对** ✓｜离自己本体最远 5 个：%s"
              % (n_pull, left, "、".join("%s %.1f" % (nm, g) for g, nm in far[:5])))

    ET.indent(root, space="    ")
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as zo:
        zo.writestr("pixel-node-sch-%s.fz" % VER,
                    '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode"))
        for n in z.namelist():
            if n.endswith(".fz"):
                continue
            zo.writestr(n, z.read(n))
    print("写出 %s" % OUT)


if __name__ == "__main__":
    main()
