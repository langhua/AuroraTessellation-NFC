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
    ("GND", [(400.35, 306), (400.35, 330)]),                 # TP3（短桩，贴着底母线 ✓）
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
    ("SWIO", [(545, 14), (545, 26)]),                           # → TP1
    ("SWIO", [(560.45, -0.4), (560.45, 14), (516, 14), (516, 30.6)]),   # D5.CH3 → 竖线
    ("LED_DIN", [(451.80, 48.60), (524, 48.60), (524, 82), (540.44, 82)]),   # U1.PC6（右边）
    ("LED_DIN", [(530, 82), (530, 95)]),                       # → TP2（挪到下面空旷处 ✓）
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
    ("SWIO", [(545, 14), (545, 26)]),                           # → TP1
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

# ── 接地符号（脚落点；一根短引线 + 一个符号）────────────────────────────────
GROUNDS = [
    ((620, RAIL_GND), None),            # 顶母线上挂一个
    ((664, 110), None),                 # LED2.GND（脚名 GND ⇒ 归地 ✓）
    ((548, -9.4), [(560.45, -9.4), (548, -9.4)]),     # D5.GND 脚 3
    ((662, -18.4), [(648.65, -18.4), (662, -18.4)]),  # D5.GND 脚 8
]

TITLE_KEY = ["", "mn", "mpn", "part number", "voltage", "capacitance", "resistance", "tolerance"]

LBL_SHIFT = {}   # 位号块微调（挪开压线的，按需要填 "C1": (dx, dy)）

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
