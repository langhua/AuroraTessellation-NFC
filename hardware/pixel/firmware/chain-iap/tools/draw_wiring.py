#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""draw_wiring.py —— 生成「链上 IAP 台架（2 颗 CH32V003）」的面包板接线图。

    python tools/draw_wiring.py          # 写 ../wiring.svg + ../wiring.png

★ 这是**手画的接线示意图**（不是 Fritzing 草图 ✗）：只画这一件事要用的东西 ——
  两颗 `CH32V003F4U6`（QFN20 转接板）＋ 100 Ω ＋ 10 kΩ ＋ 1 颗 WS2812B ＋ 跳线。
  孔位口径照台架 115 的 SYB-118：列 1..32、行 A..J（J..F 上半个 / E..A 下半个）、
  上轨 **Z = GND、Y = +5V**、下轨 **X = GND、W = +5V**。

★★ 两处硬约束（踩过才知道 ✓）：
  1. **转接板会盖住它下面的孔**（板子跨行 G..C）⇒ 能插线的只有露出来的孔：
     上半条只剩 **行 J / 行 I**，下半条只剩 **行 A** —— 跳线端点只能落在这几行 ✓
  2. 一个「5 孔条」只能属于一条网 ⇒ 脚本里 `check_nets()` 当场验，撞网就报错 ✓

★ 两条长跳线（DATA / LED）走「折线」：拐点全在**行间、列间、板下那条空缝**里
  （见 `ELBOWS`）⇒ 不压孔、不压元件、不压文字 ✓
"""
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT_SVG = HERE.parent / "wiring.svg"
OUT_PNG = HERE.parent / "wiring.png"

COLS = 32
X0, DX = 205.0, 37.0
ROWH = {"Z": 168.0, "Y": 196.0, "J": 250.0, "I": 274.0, "H": 298.0, "G": 322.0,
        "F": 346.0, "E": 400.0, "D": 424.0, "C": 448.0, "B": 472.0, "A": 496.0,
        "X": 548.0, "W": 576.0}

FONT = "DroidSans, Arial, Helvetica, sans-serif"
C_5V, C_GND, C_DATA, C_LED, C_TEST = "#d62828", "#2b2b2b", "#ef6100", "#7c3aed", "#9333ea"
C_BOARD, C_ADAPTER, C_ADAPTER_EDGE = "#e9e9e5", "#00aa44", "#00772f"
C_HOLE, C_HOLE_EDGE = "#cfcfca", "#b0b0aa"


def hx(c):
    return X0 + (c - 1) * DX


def hy(r):
    return ROWH[r]


def P(c, r):
    return (hx(c), hy(r))


# ───────────────────── 布置（网表与图共用这一处） ─────────────────────
A_COL0, B_COL0 = 2, 17


def a_pin(p):
    """pin 1..10 → 行 G（1 在右）；pin 11..20 → 行 C（11 在左）—— 与台架 115 的 U1 同朝向"""
    return (A_COL0 + 10 - p, "G") if p <= 10 else (A_COL0 + p - 11, "C")


def b_pin(p):
    return (B_COL0 + 10 - p, "G") if p <= 10 else (B_COL0 + p - 11, "C")


# 只用**露出来**的孔：上半条 J/I、下半条 A ✓（LED 板在 row G，它上面露 J/I、下面露 E..A）
R100 = ((7, "A"), (12, "A"))      # 100 Ω：左腿在 A.PD2 那一列(7,A)，右腿 (12,A) = DATA_B
R10K = ((12, "E"), (16, "E"))     # 10 kΩ：左腿 (12,E)=与 R100 右脚同列；右腿 (16,E) = 5V 侧
LED_DIN, LED_VDD, LED_GND, LED_DOUT = (29, "G"), (30, "G"), (31, "G"), (32, "G")

# 跳线：(起, 止, 颜色, 鼓包 px, 说明)；"EPAD_A"/"EPAD_B" = 板上的焊盘（不在孔里）
JUMPERS = [
    ((6, "I"),  (6, "Y"),  C_5V,   0, "主控 VDD → 5V 轨"),
    ((21, "I"), (21, "Y"), C_5V,   0, "节点 VDD → 5V 轨"),
    ((8, "I"),  (8, "Z"),  C_GND, 26, "主控 VSS → GND 轨"),
    ((23, "I"), (23, "Z"), C_GND, 26, "节点 VSS → GND 轨"),
    ("EPAD_A",  (8, "J"),  C_GND, 22, "主控 EPAD → GND"),
    ("EPAD_B",  (23, "J"), C_GND, 22, "节点 EPAD → GND"),
    ((30, "I"), (30, "Y"), C_5V,   0, "LED VDD → 5V 轨"),
    ((31, "I"), (31, "Z"), C_GND, 26, "LED GND → GND 轨"),
    ((16, "C"), (16, "Y"), C_5V,   0, "10 kΩ 上拉 → 5V 轨"),
]

# 走「拐弯」的跳线（折线，躲开电阻/板子）：(起孔, 止孔, 中间拐点, 颜色, 网)
# 拐点都刻意走在**行间/列间的空缝**里 ⇒ 不压孔、不压元件
ELBOWS = [
    # DATA_B：从 (12,C) 沿 A 板右边的空缝（x=600）上到 J/I 行之间，再横着送进 B.PC1(pin8) 那条
    ((12, "C"), (19, "J"),
     [(600.0, hy("C")), (600.0, 262.0), (hx(19), 262.0), (hx(19), hy("J"))], C_DATA, "DATA_B"),
    # LED：从 (19,A) 下到 A/X 之间那条空缝（y=522），沿 27/28 列之间往上，落到 LED.DIN 那条（29,I）
    ((19, "A"), (29, "I"),
     [(hx(19), 522.0), (hx(27) + 18, 522.0), (hx(27) + 18, 262.0),
      (hx(29), 262.0), (hx(29), hy("I"))], C_LED, "LED_DIN"),
]

# 同一个 5 孔条内的直连（本来就连着，不用跳线）—— 只画细线示意
DIRECT = [((7, "C"), (7, "A"), C_DATA), ((12, "A"), (12, "E"), C_DATA)]

TEST_HOLES = [(6, "A", "SWIO_A"), (21, "A", "SWIO_B"), (22, "A", "RELAY")]


# ───────────────────────── 网表自检 ─────────────────────────
def strip_of(hole):
    c, r = hole
    if r in "ZYXW":
        return ("rail", r)
    return (c, "U" if r in "FGHIJ" else "L")


def check_nets():
    net_of = {}

    def put(hole, net, what):
        if isinstance(hole, str):
            return
        s = strip_of(hole)
        old = net_of.get(s)
        if old is not None and old != net:
            raise SystemExit("网表冲突: strip %s 属于 %s 又属于 %s（%s）"
                             % (s, old, net, what))
        net_of[s] = net

    def link(h1, h2, net):
        put(h1, net, "jumper")
        put(h2, net, "jumper")

    by_color = {C_5V: "5V", C_GND: "GND"}
    put(a_pin(6), "5V", "A.VDD")
    put(b_pin(6), "5V", "B.VDD")
    put(R10K[1], "5V", "R10k.2")
    put(LED_VDD, "5V", "LED.VDD")
    put(a_pin(4), "GND", "A.VSS")
    put(b_pin(4), "GND", "B.VSS")
    put(LED_GND, "GND", "LED.GND")
    for h1, h2, colr, _b, _w in JUMPERS:
        if colr in by_color:
            link(h1, h2, by_color[colr])
    put(a_pin(16), "DATA_A", "A.PD2")
    put(R100[0], "DATA_A", "R100.1")
    put(R100[1], "DATA_B", "R100.2")
    put(R10K[0], "DATA_B", "R10k.1")
    put(b_pin(8), "DATA_B", "B.PC1")
    put(b_pin(13), "LED_DIN", "B.PC6")
    put(LED_DIN, "LED_DIN", "LED.DIN")
    for h1, h2, _w, _c, net in ELBOWS:
        link(h1, h2, net)
    put(a_pin(15), "SWIO_A", "A.PD1")
    put(b_pin(15), "SWIO_B", "B.PD1")
    put(b_pin(16), "RELAY", "B.PD2")
    for c, r, _n in TEST_HOLES:
        put((c, r), {"SWIO_A": "SWIO_A", "SWIO_B": "SWIO_B", "RELAY": "RELAY"}[_n], "test")

    want = [("A.pin6 VDD", a_pin(6), "5V"), ("A.pin4 VSS", a_pin(4), "GND"),
            ("A.pin15 PD1", a_pin(15), "SWIO_A"), ("A.pin16 PD2", a_pin(16), "DATA_A"),
            ("B.pin6 VDD", b_pin(6), "5V"), ("B.pin8 PC1", b_pin(8), "DATA_B"),
            ("B.pin4 VSS", b_pin(4), "GND"), ("B.pin13 PC6", b_pin(13), "LED_DIN"),
            ("B.pin15 PD1", b_pin(15), "SWIO_B"), ("B.pin16 PD2", b_pin(16), "RELAY"),
            ("R100.1", R100[0], "DATA_A"), ("R100.2", R100[1], "DATA_B"),
            ("R10k.1", R10K[0], "DATA_B"), ("R10k.2", R10K[1], "5V"),
            ("LED.DIN", LED_DIN, "LED_DIN"), ("LED.VDD", LED_VDD, "5V"),
            ("LED.GND", LED_GND, "GND"), ("LED.DOUT", LED_DOUT, "（空）"),
            ("测试孔 SWIO_A", (6, "A"), "SWIO_A"), ("测试孔 SWIO_B", (21, "A"), "SWIO_B"),
            ("测试孔 RELAY", (22, "A"), "RELAY")]
    for name, hole, exp in want:
        got = net_of.get(strip_of(hole), "（空）")
        if got != exp:
            raise SystemExit("网表对不上: %s @%s 在 %s（应为 %s）" % (name, hole, got, exp))
    print("netlist OK: %d 个 5 孔条 / 网 = %s"
          % (len(net_of), ", ".join(sorted(set(net_of.values())))))


# ───────────────────────── 画图小工具 ─────────────────────────
def eff(v):
    return int(v) if float(v).is_integer() else round(float(v), 1)


def circle(x, y, r, fill="none", stroke="none", sw=0.0, dash=None):
    d = ' stroke-dasharray="%s"' % dash if dash else ""
    return ('<circle cx="%s" cy="%s" r="%g" fill="%s" stroke="%s" stroke-width="%g"%s/>'
            % (eff(x), eff(y), r, fill, stroke, sw, d))


def line(x1, y1, x2, y2, stroke, sw=2.0, dash=None):
    d = ' stroke-dasharray="%s"' % dash if dash else ""
    return ('<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="%s" stroke-width="%g" '
            'stroke-linecap="round"%s/>'
            % (eff(x1), eff(y1), eff(x2), eff(y2), stroke, sw, d))


def text(x, y, s, size=13, fill="#111", anchor="middle", weight="normal"):
    return ('<text x="%s" y="%s" font-family="%s" font-size="%g" fill="%s" text-anchor="%s" '
            'font-weight="%s">%s</text>' % (eff(x), eff(y), FONT, size, fill, anchor, weight, s))


def jumper(p, q, color, bulge, sw=5.0):
    (x1, y1), (x2, y2) = p, q
    dx, dy = x2 - x1, y2 - y1
    if abs(dx) < 0.5 or bulge == 0:
        d = "M %.1f %.1f L %.1f %.1f" % (x1, y1, x2, y2)
    else:
        mx, my = (x1 + x2) / 2.0, (y1 + y2) / 2.0
        L = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / L, dx / L
        if ny > 0:
            nx, ny = -nx, -ny
        d = "M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (
            x1, y1, mx + nx * bulge, my + ny * bulge, x2, y2)
    return ('<path d="%s" fill="none" stroke="%s" stroke-width="%g" stroke-linecap="round" '
            'opacity="0.93"/>' % (d, color, sw))


# ───────────────────────── 主图 ─────────────────────────
def build_svg():
    W, H = 1620, 1000
    o = ['<?xml version="1.0" encoding="UTF-8"?>',
         '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">'
         % (W, H, W, H),
         '<rect x="0" y="0" width="%d" height="%d" fill="#ffffff"/>' % (W, H)]

    o.append(text(30, 44, "链上 IAP 台架接线图 —— 2 颗 CH32V003（hardware/pixel/firmware/chain-iap）",
                  24, "#111", "start", "bold"))
    o.append(text(30, 72,
                  "主控 A 发镜像 → 节点 B 收帧 → 写自己的 Flash → 跳过去跑新固件　｜　"
                  "判据（看节点那颗 5050）：暗蓝 → 蓝 → 绿闪 ×10 → 橙 → 亮绿",
                  15, "#444", "start"))

    bx0, by0 = hx(1) - 50, hy("Z") - 34
    bx1, by1 = hx(COLS) + 50, hy("W") + 32
    o.append('<rect x="%s" y="%s" width="%s" height="%s" rx="10" ry="10" fill="%s" '
             'stroke="#c9c9c3" stroke-width="2"/>'
             % (eff(bx0), eff(by0), eff(bx1 - bx0), eff(by1 - by0), C_BOARD))
    o.append('<rect x="%s" y="%s" width="%s" height="8" fill="#dededa"/>'
             % (eff(hx(1) - 30), eff((hy("F") + hy("E")) / 2 - 4), eff(hx(COLS) - hx(1) + 60)))

    for row, color, name in (("Z", C_GND, "GND"), ("Y", C_5V, "+5V"),
                             ("X", C_GND, "GND"), ("W", C_5V, "+5V")):
        o.append(line(hx(1) - 26, hy(row), hx(COLS) + 26, hy(row), color, 3.0))
        o.append(text(bx1 + 10, hy(row) + 5, name, 13, color, "start", "bold"))
    for c in range(1, COLS + 1):
        for row in ROWH:
            o.append(circle(hx(c), hy(row), 6.2, C_HOLE, C_HOLE_EDGE, 1.2))
    for c in range(1, COLS + 1):
        o.append(text(hx(c), by0 - 8, str(c), 12, "#666"))
        o.append(text(hx(c), by1 + 20, str(c), 12, "#666"))
    for row in ROWH:
        o.append(text(bx0 - 20, hy(row) + 4.5, row, 12, "#666"))

    # ── QFN20 转接板（跨行 G..C，会盖住下面的孔）──
    def adapter(col0, title, names):
        x0, x1 = hx(col0) - 18, hx(col0 + 9) + 18
        y0, y1 = hy("G") - 30, hy("C") + 30
        o.append('<rect x="%s" y="%s" width="%s" height="%s" rx="8" ry="8" fill="%s" '
                 'stroke="%s" stroke-width="3" opacity="0.96"/>'
                 % (eff(x0), eff(y0), eff(x1 - x0), eff(y1 - y0), C_ADAPTER, C_ADAPTER_EDGE))
        o.append(text((x0 + x1) / 2, hy("G") + 52, title, 14, "#e8fff0", "middle", "bold"))
        for p in range(1, 21):
            c, r = (col0 + 10 - p, "G") if p <= 10 else (col0 + p - 11, "C")
            o.append(circle(hx(c), hy(r), 6.6, "#f7bf13", "#8a6d00", 1.6))
            ty = hy(r) - 12 if r == "G" else hy(r) + 20
            o.append(text(hx(c), ty, str(p), 12, "#ffffff", "middle", "bold"))
            nm = names.get(p)
            if nm:
                ny = hy(r) + 21 if r == "G" else hy(r) - 12
                o.append(text(hx(c), ny, nm, 11, "#d8ffe2", "middle", "bold"))
        o.append(circle(hx(col0 + 9) - 15, hy("G") - 15, 3.2, "#ffffff", "#0b5c2e", 1.0))

    adapter(A_COL0, "主控 A · CH32V003F4U6（QFN20 转接板）",
            {6: "VDD", 4: "VSS", 15: "PD1", 16: "PD2"})
    adapter(B_COL0, "节点 B · CH32V003F4U6（QFN20 转接板）",
            {6: "VDD", 4: "VSS", 8: "PC1", 13: "PC6", 15: "PD1", 16: "PD2"})

    # EPAD 焊盘（转接板左上角那块裸焊盘，板上丝印 0）
    epad_pts = {"EPAD_A": (hx(A_COL0) - 26, hy("G") - 20),
                "EPAD_B": (hx(B_COL0) - 26, hy("G") - 20)}
    for key, pad in epad_pts.items():
        o.append(circle(pad[0], pad[1], 7.0, "#bdbdbd", "#6b6b6b", 1.6))
        o.append(text(pad[0], pad[1] - 12, "EPAD", 11, "#3a3a3a", "middle", "bold"))

    # ── 电阻 ──
    def resistor(legs, bands, label, ly):
        (x1, y1), (x2, y2) = P(*legs[0]), P(*legs[1])
        o.append(line(x1, y1, x2, y2, "#9a9a9a", 3.0))
        bx, bw, bh = min(x1, x2) + 24, abs(x2 - x1) - 48, 26
        o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%g" rx="7" ry="7" '
                 'fill="#e6d6a8" stroke="#8f7f4c" stroke-width="1.5"/>'
                 % (bx, y1 - bh / 2, bw, bh))
        for i, col in enumerate(bands):
            cx = bx + bw * (0.18 + 0.17 * i)
            o.append('<rect x="%.1f" y="%.1f" width="9" height="%g" fill="%s"/>'
                     % (cx - 4.5, y1 - bh / 2 + 1.5, bh - 3, col))
        o.append(text((x1 + x2) / 2, ly, label, 13, "#7a4a00", "middle", "bold"))

    resistor(R100, ("#6b3f14", "#000000", "#6b3f14", "#c9a227"), "100 Ω（DATA 串阻）",
             hy("A") + 32)
    resistor(R10K, ("#6b3f14", "#000000", "#e07b00", "#c9a227"), "10 kΩ（上拉）",
             hy("E") - 26)

    # ── WS2812B 模块（行 G 那 4 个孔：29 DIN / 30 VDD / 31 GND / 32 DOUT）──
    lx0, lx1 = hx(29) - 16, hx(32) + 16
    ly0, ly1 = hy("G") - 34, hy("G") + 44
    o.append('<rect x="%s" y="%s" width="%s" height="%s" rx="8" ry="8" fill="%s" stroke="%s" '
             'stroke-width="3" opacity="0.96"/>'
             % (eff(lx0), eff(ly0), eff(lx1 - lx0), eff(ly1 - ly0), C_ADAPTER, C_ADAPTER_EDGE))
    o.append(text((lx0 + lx1) / 2, ly0 + 20, "WS2812B", 14, "#e8fff0", "middle", "bold"))
    for hole, lab in ((LED_DIN, "DIN"), (LED_VDD, "VDD"), (LED_GND, "GND"), (LED_DOUT, "DOUT")):
        px, py = P(*hole)
        o.append(circle(px, py, 6.6, "#f7bf13", "#8a6d00", 1.6))
        o.append(text(px, py + 22, lab, 11, "#d8ffe2", "middle", "bold"))

    # 测试孔（紫虚线环）
    for c, r, _nm in TEST_HOLES:
        o.append(circle(hx(c), hy(r), 11.0, "none", C_TEST, 2.0, dash="3 3"))

    # 同一 5 孔条内的直连（细线示意）
    for h1, h2, colr in DIRECT:
        o.append(jumper(P(*h1), P(*h2), colr, 0, sw=2.5))

    # 跳线
    def pt(h):
        return epad_pts[h] if isinstance(h, str) else P(*h)

    for h1, h2, colr, bulge, _why in JUMPERS:
        p, q = pt(h1), pt(h2)
        o.append(jumper(p, q, colr, bulge))
        for t in (p, q):
            o.append(circle(t[0], t[1], 3.4, colr, "none"))

    # 拐弯跳线（折线，圆角）
    for h1, h2, way, colr, _net in ELBOWS:
        pts = [P(*h1)] + list(way) + [P(*h2)]
        d = "M %.1f %.1f " % pts[0] + " ".join("L %.1f %.1f" % p for p in pts[1:])
        o.append('<path d="%s" fill="none" stroke="%s" stroke-width="5" '
                 'stroke-linecap="round" stroke-linejoin="round" opacity="0.93"/>' % (d, colr))
        for t in (pts[0], pts[-1]):
            o.append(circle(t[0], t[1], 3.4, colr, "none"))

    # ── 图例 ──
    gy = by1 + 46
    o.append(line(bx0, gy - 18, bx1, gy - 18, "#ddd", 1.5))

    def swatch(x, y, colr, label):
        o.append(line(x, y - 4, x + 28, y - 4, colr, 5.0))
        o.append(text(x + 36, y, label, 13, "#222", "start"))

    o.append(text(bx0, gy, "导线颜色 = 网表（同一条 5 孔条本来就连着，所以有些点不用跳线）",
                  15, "#111", "start", "bold"))
    swatch(bx0, gy + 24, C_5V, "红 = 5V（Y 轨）：A.VDD(pin6) ｜ B.VDD(pin6) ｜ R10k 右腿 ｜ LED.VDD")
    swatch(bx0, gy + 48, C_GND, "黑 = GND（Z 轨）：A.VSS(pin4)+EPAD ｜ B.VSS(pin4)+EPAD ｜ LED.GND")
    swatch(bx0, gy + 72, C_DATA,
           "橙 = DATA：A.PD2(pin16)  ── R100 100 Ω ──  B.PC1(pin8)；10 kΩ 挂在 B 这一侧到 5V")
    swatch(bx0, gy + 96, C_LED,
           "紫 = LED：B.PC6(pin13) 那一条 → 跳线 (19,A)→(29,I) 绕到 LED.DIN（DOUT 悬空）")
    o.append(circle(bx0 + 14, gy + 122, 9, "none", C_TEST, 2.0, dash="3 3"))
    o.append(text(bx0 + 36, gy + 126,
                  "紫虚线圈 = 测试孔（不接导线，留给鳄鱼夹/探针）：(6,A) SWIO_A ｜ (21,A) SWIO_B"
                  " ｜ (22,A) RELAY（逻辑分析仪 CH1）", 13, "#222", "start"))
    o.append(line(bx0 + 4, gy + 150, bx0 + 36, gy + 150, C_DATA, 2.5))
    o.append(text(bx0 + 44, gy + 154,
                  "细线 = 同一个 5 孔条（已经在内部连通，不用插跳线）", 13, "#222", "start"))

    # ── 怎么插 ──
    sy = gy + 190
    o.append(text(bx0, sy, "怎么插（6 步；孔位写法 = (列,行)，例如 (8,J) = 第 8 列 J 行）",
                  15, "#111", "start", "bold"))
    rows = [
        "① 主控 A：pin6→5V（跳线 (6,I)→(6,Y)）· pin4→GND（(8,I)→(8,Z)）· EPAD→GND（插 (8,J)）"
        "· pin15 那一条留 SWIO_A 测试孔 (6,A)",
        "② 节点 B：pin6→5V（(21,I)→(21,Y)）· pin4→GND（(23,I)→(23,Z)）· EPAD→GND（插 (23,J)）"
        "· pin15 留 SWIO_B (21,A) · pin16 留 RELAY (22,A)",
        "③ R100（100 Ω）：左腿插 (7,A)（= A.PD2 那一列）· 右腿插 (12,A)",
        "④ R10k（10 kΩ）：左腿插 (12,E)（= 与 R100 右腿同一列）· 右腿插 (16,E)；"
        "再从同列的 (16,C) 跳一根线到 5V 轨 (16,Y)",
        "⑤ 跳线 (12,C)→(19,J) = DATA 送进 B.PC1 · 跳线 (19,A)→(29,I)：先下到 A/X 那条空缝、"
        "沿 27 列往上、落到 LED.DIN",
        "⑥ 烧录：WCH-LinkE 的 DIO 一次只夹一颗（(6,A) 或 (21,A)）＋ GND 夹 Z 轨；"
        "LinkE 的 5V0 不接（台架上已有 5 V）",
    ]
    for i, s in enumerate(rows):
        o.append(text(bx0, sy + 26 + 24 * i, s, 13.5, "#222", "start"))

    o.append('</svg>')
    return "\n".join(o) + "\n"


def main():
    check_nets()
    svg = build_svg()
    OUT_SVG.write_text(svg, encoding="utf-8", newline="\n")
    print("wrote", OUT_SVG)
    try:
        import cairosvg
        cairosvg.svg2png(url=str(OUT_SVG), write_to=str(OUT_PNG), output_width=1620,
                         background_color="white")
        print("wrote", OUT_PNG)
    except Exception as exc:                                # noqa: BLE001
        print("（没渲染 png：%s）" % exc)


if __name__ == "__main__":
    main()
