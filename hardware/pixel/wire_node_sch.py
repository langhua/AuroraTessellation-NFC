# -*- coding: utf-8 -*-
r"""`pixel-node-sch-v200.fzz` —— 节点板原理图 **接线**（第二手）

输入：`_work/_v200_canvas.fzz`（`make_node_sch.py` 摆好的 24 件）＋ `_work/_v200_pins.py`
（`render_sch.py --pins-out` 给的脚位/本体框 ✓）
输出：`pixel-node-sch-v200.fzz`

做法（人画原理图那一套，不跑自动布线）：
  · **短接的照画线**：模拟前级（`L1`∥`C4`/`C5` → `D3` → `R1` → `C1` → `RC`）、`LED`、`SWIO`、`DATA_IN`/`DATA_OUT`；
  · **长距离的用网标签**（`NetLabelModuleID`）：`5V` / `GND` / `5V_IN` / `BR+` / `RC` / `DATA_IN_C` /
    `DATA_OUT_C` / `SWIO` / `SWIO_L` —— 每个脚一小段引线 + 同名标签（同名即同网 ✓）；
  · **接地**也用 `GND` 网标签（本仓的接地符号不带连接器，只是装饰 ✓ 见 v111 的 Ground1/Ground2）。

闸门：`render_sch.py`（(A)/(B)/(C) + 交叉/穿体/擦身）＋ `check_netlist.py --nets=pixel_node_nets.py`。
"""
import importlib.util
import os
import sys
import zipfile
import xml.etree.ElementTree as ET

sys.path.insert(0, r"F:\git\fritzing-parts-langhua\tools")
import sch_net as SN            # 网标签的**几何反解**（唯一实现 ✓）


HERE = os.path.dirname(os.path.abspath(__file__))
CANVAS = os.path.join(HERE, "_work", "_v200_canvas.fzz")
PINSF = os.path.join(HERE, "_work", "_v200_pins.py")
OUT = os.path.join(HERE, "pixel-node-sch-v200.fzz")

MI0 = 91100000

# ── 线（net, 折线端点表）──────────────────────────────────────────────────────
LINES = [
    # 线圈 ∥ 两只电容 → 整流（往上绕过 D3 本体 ✓）
    ("COIL_A", [(40.45, 190.44), (77.2, 190.44)]),
    ("COIL_A", [(77.2, 190.44), (107.2, 190.44)]),
    ("COIL_A", [(107.2, 190.44), (107.2, 170)]),
    ("COIL_A", [(107.2, 170), (193, 170)]),
    ("COIL_A", [(193, 170), (193, 180)]),
    ("COIL_B", [(40.45, 244.44), (77.2, 244.44)]),
    ("COIL_B", [(77.2, 244.44), (107.2, 244.44)]),
    ("COIL_B", [(107.2, 244.44), (193, 244.44)]),
    ("COIL_B", [(193, 244.44), (193, 218)]),
    ("COIL_B", [(77.2, 217.44), (77.2, 244.44)]),
    ("COIL_B", [(107.2, 217.44), (107.2, 244.44)]),
    # 整流输出 BR+：D3.C1/C2 → R1.1
    ("BR+", [(226, 192), (240.44, 192)]),
    ("BR+", [(226, 206), (226, 192)]),
    # RC：R1.2 → 主干（x=300）→ PD5 / PD6，向下接 C1.1（结点都断开 ✓）
    ("RC", [(276.44, 192), (300, 192)]),
    ("RC", [(300, 192), (300, 50)]),
    ("RC", [(300, 50), (300, 34)]),
    ("RC", [(300, 34), (370, 34)]),
    ("RC", [(300, 50), (370, 50)]),
    ("RC", [(300, 192), (300, 220.44)]),
    # LED：PC6 → R5 → LED2.DI，TP2 挂在中间
    ("LED_DIN", [(502, 82), (520, 82)]),
    ("LED_DIN", [(520, 82), (540.44, 82)]),
    ("LED_DIN", [(520, 82), (520, 98)]),
    ("LED_DIN_L", [(576.44, 82), (643, 82)]),
    # DATA_OUT / SWIO / DATA_IN：MCU → 串阻（右端见面标签）
    ("DATA_OUT", [(502, 34), (540.44, 34)]),
    ("SWIO", [(502, 50), (520, 50)]),
    ("SWIO", [(520, 50), (540.44, 50)]),
    ("SWIO", [(520, 50), (520, 62)]),
    ("SWIO", [(520, 62), (520, 70)]),
    ("DATA_IN", [(502, 162), (540.44, 162)]),
    # 整流地：D3.A1/A2
    ("GND", [(160, 192), (160, 206)]),
]

# ── 引线 + 网标签（net, 折线, 标签方向）───────────────────────────────────────
LABELS = [
    # 5V
    ("5V", [(370, 146), (352, 146)], "left"),        # U1.VDD
    ("5V", [(370, 66), (352, 66)], "left"),          # U1.PD7（RST 钉高）
    ("5V", [(60.27, 57.09), (40, 57.09)], "left"),   # U2.VO-
    ("5V", [(194.45, 40.44), (194.45, 22), (210, 22)], "right"),   # C3.+
    ("5V", [(237.2, 40.44), (237.2, 22), (252, 22)], "right"),     # C2.1
    ("5V", [(186.44, 103.87), (200, 103.87)], "right"),            # R2 上拉（5V 侧）
    ("5V", [(89.15, 159.16), (89.15, 172), (75, 172)], "left"),    # D4 阴极
    ("5V", [(560.45, 242.6), (545, 242.6)], "left"),               # D5.CH1
    ("5V", [(664, 71), (664, 58), (680, 58)], "right"),            # LED2.VDD
    # 5V_IN
    ("5V_IN", [(15.38, -8.82), (35, -8.82)], "right"),             # J1.1
    ("5V_IN", [(700.0, -30.89), (685, -30.89)], "left"),                           # J2.1
    ("5V_IN", [(116.07, 51.51), (132, 51.51)], "right"),                           # U2.VI+
    ("5V_IN", [(560.45, 251.6), (505, 251.6)], "left"),          # D5.CH2
    # GND
    ("GND", [(160, 206), (146, 206)], "left"),                     # D3.A2（接 A1 后引出）
    ("GND", [(60.27, 45.93), (40, 45.93)], "left"),                # U2.GND
    ("GND", [(194.45, 67.44), (194.45, 82), (180, 82)], "left"),   # C3.-
    ("GND", [(237.2, 67.44), (237.2, 82), (252, 82)], "right"),    # C2.2
    ("GND", [(276.44, 266), (290, 266)], "right"),                 # R6.2
    ("GND", [(300, 247.44), (300, 260), (315, 260)], "right"),     # C1.2
    ("GND", [(370, 114), (352, 114)], "left"),                     # U1.VSS
    ("GND", [(664, 99), (664, 110), (678, 110)], "right"),         # LED2.GND
    ("GND", [(15.38, -17.82), (75, -17.82)], "right"),           # J1.2
    ("GND", [(700.0, -21.89), (630, -21.89)], "left"),          # J2.2
    ("GND", [(380, 256), (380, 268), (395, 268)], "right"),        # TP3
    ("GND", [(560.45, 260.6), (545, 260.6)], "left"),           # D5.GND(脚3)
    ("GND", [(648.65, 251.6), (662, 251.6)], "right"),             # D5.GND(脚8)
    # BR+ / RC（D4 三个脚 + R6 用标签）
    ("BR+", [(117.95, 137.56), (132, 137.56)], "right"),
    ("BR+", [(240.44, 266), (226, 266)], "left"),
    ("RC", [(60.35, 137.56), (46, 137.56)], "left"),
    # ★ 拆段处两边都要有同名标签（判定器按「同名即同网」并 ✓ 只挂一边 ⇒ 那一半接不回来 ✗）
    ("BR+", [(240.44, 192), (240.44, 176), (256, 176)], "right"),   # R1.1 侧
    ("RC", [(300, 34), (300, 20), (316, 20)], "right"),             # RC 主干侧
    ("SWIO", [(520, 62), (536, 62)], "right"),                    # 从竖线上引出（U1.PD1/R7/TP1 侧）
    # 串阻右端（去连接器 / 下游）
    ("DATA_IN_C", [(576.44, 162), (592, 162)], "right"),           # R3.2
    ("DATA_IN_C", [(15.38, -26.82), (110, -26.82)], "right"),    # J1.3
    ("DATA_IN_C", [(150.44, 103.87), (136, 103.87)], "left"),      # R2.1
    ("DATA_OUT_C", [(576.44, 34), (592, 34)], "right"),            # R4.2
    ("DATA_OUT_C", [(700.0, -12.89), (685, -12.89)], "left"),    # J2.3
    ("SWIO_L", [(576.44, 50), (592, 50)], "right"),                # R7.2
    ("SWIO_L", [(648.65, 269.6), (662, 269.6)], "right"),          # D5.CH4
    ("SWIO", [(560.45, 269.6), (505, 269.6)], "left"),           # D5.CH3
]


def _load_pins():
    spec = importlib.util.spec_from_file_location("p_v200", PINSF)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.PINS


def _net_color(net):
    spec = importlib.util.spec_from_file_location("nn", os.path.join(HERE, "pixel_node_nets.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.COLOR.get(net, "#404040")


def main():
    pins = _load_pins()
    color = _net_color("__none__") if False else None

    spec = importlib.util.spec_from_file_location("nn", os.path.join(HERE, "pixel_node_nets.py"))
    nn = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(nn)

    z = zipfile.ZipFile(CANVAS)
    fzname = [n for n in z.namelist() if n.endswith(".fz")][0]
    root = ET.fromstring(z.read(fzname))
    insts = root.find("instances")

    # 零件：title → (mi, x, y, schematicView)
    parts = {}
    for it in insts:
        t = it.find("title").text.strip()
        mi = it.get("modelIndex")
        sv = it.find("views").find("schematicView")
        g = sv.find("geometry")
        parts[t] = (mi, float(g.get("x")), float(g.get("y")), sv)

    buckets = {}          # (x,y) → [ {kind, mi, cid, connects: Element} ]

    def reg(pt, kw):
        key = (round(pt[0], 2), round(pt[1], 2))
        buckets.setdefault(key, []).append(kw)

    # ① 零件各脚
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

    mi_next = [MI0]

    def new_mi():
        mi_next[0] += 1
        return str(mi_next[0])

    # ② 导线
    for net, pts in LINES:
        for a, b in zip(pts, pts[1:]):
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

    # ③ 网标签
    for i, (net, pts, direc) in enumerate(LABELS):
        # 引线
        for a, b in zip(pts, pts[1:]):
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
            for k, pt in enumerate((a, b)):
                cid = "connector%d" % k
                c = ET.SubElement(cn, "connector", {"connectorId": cid,
                                                    "layer": "schematicTrace"})
                ET.SubElement(c, "geometry", {"x": "0", "y": "0"})
                cs = ET.SubElement(c, "connects")
                reg(pt, {"kind": "wire", "mi": mi, "cid": cid, "connects": cs})
        # 标签本体：`direction` 是 Fritzing 的口径（= 脚在哪边 ✓）⇒ 与我的 direc 相反
        fz_dir = "left" if direc == "right" else "right"
        go_left = (fz_dir == "left")
        gx, gy = SN.label_geom(pts[-1], net, None, go_left)
        mi = new_mi()
        inst = ET.SubElement(insts, "instance", {
            "moduleIdRef": "NetLabelModuleID", "modelIndex": mi,
            "path": ":/resources/parts/core/netlabel.fzp"})
        ET.SubElement(inst, "property", {"name": "label", "value": net})
        ET.SubElement(inst, "property", {"name": "direction", "value": fz_dir})
        ET.SubElement(inst, "title").text = net
        vw = ET.SubElement(inst, "views")
        sv = ET.SubElement(vw, "schematicView", {"layer": "schematic"})
        ET.SubElement(sv, "geometry", {"z": "2.5", "x": "%.3f" % gx,
                                       "y": "%.3f" % gy})
        cn = ET.SubElement(sv, "connectors")
        c = ET.SubElement(cn, "connector", {"connectorId": "connector0",
                                            "layer": "schematic"})
        ET.SubElement(c, "geometry", {"x": "0", "y": "0"})
        cs = ET.SubElement(c, "connects")
        reg(pts[-1], {"kind": "label", "mi": mi, "cid": "connector0", "connects": cs})

    # ④ 每个点上两两互连
    nlink = 0
    for key, items in buckets.items():
        if len(items) < 2:
            continue
        for a in items:
            for b in items:
                if a is b:
                    continue
                layer = "schematic" if b["kind"] in ("part", "label") else "schematicTrace"
                ET.SubElement(a["connects"], "connect",
                              {"connectorId": b["cid"], "modelIndex": b["mi"], "layer": layer})
                nlink += 1
    print("导线段 %d ｜ 标签 %d ｜ 连接 %d ｜ 结点 %d 个（其中 ≥2 端 %d 个）"
          % (sum(len(p) - 1 for _, p in LINES) + sum(len(p) - 1 for _, p, _ in LABELS),
             len(LABELS), nlink, len(buckets),
             sum(1 for v in buckets.values() if len(v) > 1)))

    ET.indent(root, space="    ")
    out_fz = "pixel-node-sch-v200.fz"
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as zo:
        zo.writestr(out_fz, '<?xml version="1.0" encoding="UTF-8"?>\n'
                    + ET.tostring(root, encoding="unicode"))
        for n in z.namelist():
            if n.endswith(".fz"):
                continue
            zo.writestr(n, z.read(n))
    print("写出 %s" % OUT)


if __name__ == "__main__":
    main()
