# -*- coding: utf-8 -*-
r"""把 **`C4`（并联谐振电容 250 pF）画在 `SOT23-10` 转接板上**，再由两根短线接到线圈焊盘

用法: py -3.13 -u add_c4.py <in.fzz> <out.fzz>     （`in.fzz` = **还没加 C4** 的台架图 ✓）

**为什么改成这样** ✓（2026-12-09 用户定 ✓）：`0603` 直接悬在两根线上太脆 ✗ —— 改用转接板当**载体**：
`0603` 焊在板上 `1` / `10` 两个 SMD 焊盘之间（同一排、隔着芯片本体，中心距 ≈1.9 mm ✓），
再从 `1` / `10` 两个过孔各引一根短线焊到线圈的两个焊盘 ✓（板子用双面胶粘在线圈板上 ✓）。

```
        线圈板（绿色 PCB）
   (63, 99) ●──── L1.0 = pin6F = COIL_A（内圈焊盘）
              ╎  ← Wire90018131（棕 #8c3b00）
     ┌────────● pin1                 ┐
     │  ▮▮  ▮ C4 ▮  ▮▮     ● pin10   │  ← SOT23-10 转接板（9.5×12.7 mm）
     │  1 2 3 4 5        10 9 8 7 6  │     脚序照实物丝印 ✓
     └────────● pin5                 ┘
              ╎  ← Wire90018132（品红 #fa50e6）
   (63,126) ●──── L1.1 = pin6E = COIL_B（外圈焊盘）
```

电气链 ✓：`C4.0 — 转接板 pin1 — Wire90018131 — L1.0`（`COIL_A`）
            `C4.1 — 转接板 pin10 — Wire90018132 — L1.1`（`COIL_B`）
⇒ `bb_probe` 的 `COIL_A` / `COIL_B` 各 **3 只**（`L1` + `D3` + `C4`）✓

★ 落点全部用**闸门自己的实现**算（`bb_precheck.anchors`，= Fritzing `calcTerminalPoint` 口径 ✓）
  —— ✗ 别手算 svg 偏移 ✗（svg 单位 0.001 in 与 sketch 单位 1/90 in 差 0.09 倍，手算必错 ✗）。
★ 转接板只是**载体**：另外 8 只脚**悬空是设计如此** ✓（`bb_precheck` 会列在
  "悬空 N 只（网表里没有它 ⇒ 设计如此 ✓ 不算错）"里 ✓）。
"""
import re
import sys
import zipfile

sys.path.insert(0, r"F:\git\fritzing-parts-langhua\tools")
import bb_precheck as BPC                                          # noqa: E402
import part_box as pbox                                            # noqa: E402

ADAPTER_MODULE = "SOT23-10-Adapter"
ADAPTER_FZP = "C:/Users/huaru/Documents/Fritzing/parts/user/SOT23-10-Adapter.fzp"
ADAPTER_MI, ADAPTER_TITLE = 90018140, "A1"

C4_MODULE = "C0603_9f24e6d13a8b57c0e92d4f6a1b3c8e70_1-CapacitorModuleID"
C4_FZP = ("C:/Users/huaru/Documents/Fritzing/parts/user/"
          "C0603_9f24e6d13a8b57c0e92d4f6a1b3c8e70_1-CapacitorModuleID.fzp")
C4_MI, C4_TITLE, C4_VALUE = 90018130, "C4", "250 pF"

W_A_MI, W_B_MI = 90018131, 90018132
L1_MI = 86333565

ADAPTER_LOC = (22.5, 58.5)            # 转接板左上角（sketch 单位）—— 落在线圈板上 ✓
#   ★ 取 (22.5, 58.5) ⇒ 左列 5 个过孔正好落在 `col2` 的 `pin2J`…`pin2E` 上 ✓、右列在 `col5` ✓
ADAPTER_K = 0.09                      # svg 单位(0.001 in) → sketch 单位(1/90 in) ✓
# `gen_part.py` 里的 SMD 焊盘坐标（svg 单位）—— 用来算 `C4` 该落在哪 ✓
PAD_X = {"L": 141.0, "R": 259.0}
PAD_Y = [175.2, 212.6, 250.0, 287.4, 324.8]
USE = {"pin5": ("connector4", "L", 4), "pin6": ("connector5", "R", 4)}   # 用**最下一排**那对 ✓
COIL0, COIL1 = (63.0, 99.0), (63.0, 126.0)
C_A, C_B = "#8c3b00", "#fa50e6"       # 官方配色：COIL_A 棕、COIL_B 品红 ✓


def num(v):
    return ("%.6f" % v).rstrip("0").rstrip(".")


def main(argv):
    src, out = argv[0], argv[1]
    z = zipfile.ZipFile(src)
    items = [(i, z.read(i.filename)) for i in z.infolist()]
    name = [n for n in z.namelist() if n.endswith(".fz")][0]
    text = z.read(name).decode("utf-8")

    for t in (C4_TITLE, ADAPTER_TITLE):
        if "<title>%s</title>" % t in text:
            raise SystemExit("图里已经有 %s 了（输入应该是**还没加 C4** 的图 ✓）" % t)

    a_anc = BPC.anchors(pbox.localize_fzp(ADAPTER_FZP))
    c_anc = BPC.anchors(pbox.localize_fzp(C4_FZP))
    if len(a_anc) != 10 or len(c_anc) != 2:
        raise SystemExit("锚点数不对（转接板=%d、C4=%d）✗" % (len(a_anc), len(c_anc)))

    ax, ay = ADAPTER_LOC
    hole = {k: (ax + v[0], ay + v[1]) for k, v in a_anc.items()}
    used = [(USE["pin5"], W_A_MI), (USE["pin6"], W_B_MI)]
    h1, h10 = hole[used[0][0][0]], hole[used[1][0][0]]

    # C4 落在 pin5/pin6 的两个 SMD 焊盘之间（自身脚距 8.1 单位 ⇒ 居中放 ✓）
    def pad_world(side, idx):
        return (ax + PAD_X[side] * ADAPTER_K, ay + PAD_Y[idx] * ADAPTER_K)

    p_left, p_right = pad_world(USE["pin5"][1], USE["pin5"][2]), pad_world(USE["pin6"][1], USE["pin6"][2])
    mid_x = (p_left[0] + p_right[0]) / 2.0
    pad_y = p_left[1]
    half = (c_anc["connector1"][0] - c_anc["connector0"][0]) / 2.0
    c_loc = (mid_x - half - c_anc["connector0"][0], pad_y - c_anc["connector0"][1])

    # ① 转接板：10 只脚 = 10 个过孔；只有 `pin2` / `pin9` 有连接 ✓
    cons = []
    for i in range(10):
        cid = "connector%d" % i
        links = ""
        if cid == USE["pin5"][0]:
            links = ('<connect connectorId="connector0" modelIndex="%d" layer="breadboard"/>'
                     '<connect connectorId="connector0" modelIndex="%d" layer="breadboardWire"/>'
                     % (C4_MI, W_A_MI))
        elif cid == USE["pin6"][0]:
            links = ('<connect connectorId="connector1" modelIndex="%d" layer="breadboard"/>'
                     '<connect connectorId="connector0" modelIndex="%d" layer="breadboardWire"/>'
                     % (C4_MI, W_B_MI))
        cons.append(
            '                        <connector connectorId="%s" layer="breadboard">\n'
            '                            <geometry x="%s" y="%s"/>\n'
            '                            <connects>%s</connects>\n'
            '                        </connector>\n'
            % (cid, num(a_anc[cid][0]), num(a_anc[cid][1]), links))
    adapter = (
        '        <instance moduleIdRef="%s" modelIndex="%d" path="%s">\n'
        '            <property name="family" value="breakout board"/>\n'
        '            <property name="part number" value="SOT23-10-Adapter"/>\n'
        '            <title>%s</title>\n'
        '            <views>\n'
        '                <breadboardView layer="breadboard">\n'
        '                    <geometry z="2.54" x="%s" y="%s"/>\n'
        '                    <connectors>\n'
        '%s'
        '                    </connectors>\n'
        '                </breadboardView>\n'
        '            </views>\n'
        '        </instance>\n'
        % (ADAPTER_MODULE, ADAPTER_MI, ADAPTER_FZP, ADAPTER_TITLE,
           num(ax), num(ay), "".join(cons)))

    # ② C4：焊在转接板的两个 SMD 焊盘之间 ⇒ 直接 `<connect>`，不画线 ✓
    c_cons = []
    for cid, target in (("connector0", USE["pin5"][0]), ("connector1", USE["pin6"][0])):
        c_cons.append(
            '                        <connector connectorId="%s" layer="breadboard">\n'
            '                            <geometry x="%s" y="%s"/>\n'
            '                            <connects>\n'
            '                                <connect connectorId="%s" '
            'modelIndex="%d" layer="breadboard"/>\n'
            '                            </connects>\n'
            '                        </connector>\n'
            % (cid, num(c_anc[cid][0]), num(c_anc[cid][1]), target, ADAPTER_MI))
    c4 = (
        '        <instance moduleIdRef="%s" modelIndex="%d" path="%s">\n'
        '            <property name="family" value="Capacitor"/>\n'
        '            <property name="capacitance" value="%s"/>\n'
        '            <property name="package" value="0603"/>\n'
        '            <title>%s</title>\n'
        '            <views>\n'
        '                <breadboardView layer="breadboard">\n'
        '                    <geometry z="2.56" x="%s" y="%s"/>\n'
        '                    <connectors>\n'
        '%s'
        '                    </connectors>\n'
        '                </breadboardView>\n'
        '            </views>\n'
        '        </instance>\n'
        % (C4_MODULE, C4_MI, C4_FZP, C4_VALUE, C4_TITLE,
           num(c_loc[0]), num(c_loc[1]), "".join(c_cons)))

    # ③ 两根短线：转接板 pin1 / pin10 → 线圈的两个焊盘
    def wire(mi, adapter_cid, a, b, color):
        return (
            '        <instance moduleIdRef="WireModuleID" modelIndex="%d" '
            'path=":/resources/parts/core/wire.fzp">\n'
            '            <title>Wire%d</title>\n'
            '            <views>\n'
            '                <breadboardView layer="breadboardWire">\n'
            '                    <geometry z="3.6" x="%s" y="%s" x1="0" y1="0" '
            'x2="%s" y2="%s" wireFlags="64"/>\n'
            '                    <wireExtras mils="22.2222" color="%s" opacity="1" banded="0"/>\n'
            '                    <connectors>\n'
            '                        <connector connectorId="connector0" layer="breadboardWire">\n'
            '                            <geometry x="0" y="0"/>\n'
            '                            <connects>\n'
            '                                <connect connectorId="%s" '
            'modelIndex="%d" layer="breadboard"/>\n'
            '                            </connects>\n'
            '                        </connector>\n'
            '                        <connector connectorId="connector1" layer="breadboardWire">\n'
            '                            <geometry x="0" y="0"/>\n'
            '                            <connects>\n'
            '                                <connect connectorId="connector%d" '
            'modelIndex="%d" layer="breadboard"/>\n'
            '                            </connects>\n'
            '                        </connector>\n'
            '                    </connectors>\n'
            '                </breadboardView>\n'
            '            </views>\n'
            '        </instance>\n'
            % (mi, mi, num(a[0]), num(a[1]), num(b[0] - a[0]), num(b[1] - a[1]), color,
               adapter_cid, ADAPTER_MI, {W_A_MI: 0, W_B_MI: 1}[mi], L1_MI))

    # ④ `L1` 反向登记这两根线（`connectorId` 写**导线那一端** = connector1 ✓）
    l1 = [m.group(0) for m in re.finditer(r"[ \t]*<instance\b.*?</instance>", text, re.S)
          if "<title>L1</title>" in m.group(0)][0]
    nl1 = l1
    for cid, wire_mi in (("connector0", W_A_MI), ("connector1", W_B_MI)):
        anchor = '<connector connectorId="%s" layer="breadboard">' % cid
        i = nl1.index(anchor)
        j = nl1.index("</connects>", i)
        add = ('\n                                <connect connectorId="connector1" '
               'modelIndex="%d" layer="breadboardWire"/>' % wire_mi)
        nl1 = nl1[:j] + add + nl1[j:]
    text = text.replace(l1, nl1, 1)

    j = text.rindex("</instances>")
    text = (text[:j] + adapter + c4
            + wire(W_A_MI, USE["pin5"][0], h1, COIL0, C_A)
            + wire(W_B_MI, USE["pin6"][0], h10, COIL1, C_B)
            + text[j:])

    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
        for info, data in items:
            if info.filename == name:
                data = text.encode("utf-8")
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.compress_type = info.compress_type
            zi.external_attr = info.external_attr
            zo.writestr(zi, data)

    print("%s（%s）loc=(%s, %s)，焊在 pin5/pin6 焊盘之间（y=%.2f）"
          % (C4_TITLE, C4_VALUE, num(c_loc[0]), num(c_loc[1]), pad_y))
    print("%s（SOT23-10 转接板）loc=(%s, %s)｜pin5=(%.2f, %.2f)、pin6=(%.2f, %.2f)"
          % (ADAPTER_TITLE, num(ax), num(ay), h1[0], h1[1], h10[0], h10[1]))
    print("Wire%d：pin5 → L1.0 (63, 99)｜Wire%d：pin6 → L1.1 (63, 126)"
          % (W_A_MI, W_B_MI))
    print("⇒ 写出 %s" % out)
    return 0


sys.exit(main(sys.argv[1:]))
