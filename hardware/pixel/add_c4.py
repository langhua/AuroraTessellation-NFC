# -*- coding: utf-8 -*-
r"""把 **`C4`（并联谐振电容，Phase B）**画进台架图 —— 焊在**线圈板自己的两个焊盘**之间

用法: py -3.13 -u add_c4.py <in.fzz> <out.fzz>

**为什么这样画** ✓（2026-12-09 ✓）：`C4` 实物是**直接焊在 `L1` 的两个通孔焊盘上**（引线最短 ✓），
不是插面包板 ✗ —— 因为 `COIL_A` 那条 `bus6F-J`（`pin6F`…`pin6J`）**整条都在线圈板底下**，
板外没有空孔可插 ✓（`COIL_B` 的 `bus6A-E` 倒是有空孔，但两端总得有一端在板下 ⇒ 不如直接焊 ✓）。

⇒ 图上就按"焊上去"画：

```
                     ┌─ 线圈板（绿色 PCB）──────────┐
   (63, 99)  ●───────┤  pin6F = COIL_A（内圈焊盘） │
              ╎      │                              │
   (63,108)  ●      │   ┌── C4 ──┐   ← 0603 本体   │
              ╎      │   └────────┘      ＋两根短线 │
   (63,117)  ●      │                              │
              ╎      │                              │
   (63,126)  ●───────┤  pin6E = COIL_B（外圈焊盘） │
                     └──────────────────────────────┘
```

- 两根线：`C4.0 → L1.0`（`COIL_A`，棕 `#8c3b00`）、`C4.1 → L1.1`（`COIL_B`，品红 `#fa50e6`）✓
- `C4` 本体放在**线圈板右半边**（旋转 90°，两只脚朝左、朝下），引线朝左伸到 `(63,108)`/`(63,117)`
  —— 那两个点在**中缝里**（`y = 108…117` 没有孔 ✓），所以不会假装占了孔 ✓

★ 落点用**闸门自己的实现**算（`bb_precheck.leg_tips` ＋ `part_box.apply`，与 `bb_precheck` ⑦ 同口径 ✓）
  —— ✗ 别手算 svg 偏移 ✗。`⑦` 判的是"导线端点 vs 该脚的**接触点**"，而 `C0603` 的接触点是
  `fzp` 里的**引线末端**（`leg_tips`），不是盘心 ⇒ 位置必须按 `leg_tips` 反解，否则差 7.5 mm ✗。
"""
import re
import sys
import zipfile

sys.path.insert(0, r"F:\git\fritzing-parts-langhua\tools")
import bb_precheck as BPC                                          # noqa: E402
import part_box as pbox                                            # noqa: E402

C4_MI = 90018130
W_A_MI, W_B_MI = 90018131, 90018132
TITLE = "C4"
VALUE = "250 pF"                     # Phase B 目标值（`L ≈ 0.53 µH`，见 `bench-instruments.md` §B2b）

MODULE = "C0603_9f24e6d13a8b57c0e92d4f6a1b3c8e70_1-CapacitorModuleID"
FZP = ("C:/Users/huaru/Documents/Fritzing/parts/user/"
       "C0603_9f24e6d13a8b57c0e92d4f6a1b3c8e70_1-CapacitorModuleID.fzp")

L1_MI = 86333565                      # `L1`（线圈）
PAD0 = (63.0, 108.0)                  # `C4.connector0` 的引线末端落在哪（中缝里，无孔 ✓）
PAD1 = (63.0, 117.0)                  # `C4.connector1`
COIL0 = (63.0, 99.0)                  # `L1.connector0` = `pin6F` = COIL_A
COIL1 = (63.0, 126.0)                 # `L1.connector1` = `pin6E` = COIL_B
C_A, C_B = "#8c3b00", "#fa50e6"       # 官方配色：COIL_A 棕、COIL_B 品红 ✓
M = (0.0, 1.0, -1.0, 0.0)             # 90° 旋转：(x, y) → (−y, x) ⇒ 两只脚竖排 ✓


def num(v):
    return ("%.6f" % v).rstrip("0").rstrip(".")


def rot(p):
    return (M[0] * p[0] + M[2] * p[1], M[1] * p[0] + M[3] * p[1])


def main(argv):
    src, out = argv[0], argv[1]
    z = zipfile.ZipFile(src)
    items = [(i, z.read(i.filename)) for i in z.infolist()]
    name = [n for n in z.namelist() if n.endswith(".fz")][0]
    text = z.read(name).decode("utf-8")

    if "<title>%s</title>" % TITLE in text:
        raise SystemExit("图里已经有 %s 了（改过了？）" % TITLE)

    tips = BPC.leg_tips(pbox.localize_fzp(FZP))
    anch = BPC.anchors(pbox.localize_fzp(FZP))
    if not tips or not anch:
        raise SystemExit("拿不到 C0603 的引线末端/盘心 ✗")
    # 用 connector0 的引线末端反解 loc ⇒ 再算出 connector1 实际落在哪 ✓
    loc = (PAD0[0] - rot(tips["connector0"])[0], PAD0[1] - rot(tips["connector0"])[1])
    p0 = (loc[0] + rot(tips["connector0"])[0], loc[1] + rot(tips["connector0"])[1])
    p1 = (loc[0] + rot(tips["connector1"])[0], loc[1] + rot(tips["connector1"])[1])

    # ① C4 本体（旋转 90°；引线 = `leg_tips − 盘心`，图上就看得出"从本体伸到接线点"）
    cons = []
    for cid, wire_mi in (("connector0", W_A_MI), ("connector1", W_B_MI)):
        tip = tips[cid]
        anc = anch[cid]
        # ★ 盘心写**真盘心**、引线画到"接线点"（`leg_tips`）⇒ 图上那条腿才连得上导线 ✓
        #   （⑦ 判的是 `loc + M·leg_tip`，所以引线末端必须正好落在导线起点上 ✓）
        cons.append(
            '                        <connector connectorId="%s" layer="breadboard">\n'
            '                            <geometry x="%s" y="%s"/>\n'
            '                            <leg>\n'
            '                                <point x="0" y="0"/>\n'
            '                                <bezier/>\n'
            '                                <point x="%s" y="%s"/>\n'
            '                                <bezier/>\n'
            '                            </leg>\n'
            '                            <connects>\n'
            '                                <connect connectorId="connector0" '
            'modelIndex="%d" layer="breadboardWire"/>\n'
            '                            </connects>\n'
            '                        </connector>\n'
            % (cid, num(anc[0]), num(anc[1]), num(tip[0] - anc[0]), num(tip[1] - anc[1]), wire_mi))
    c4 = (
        '        <instance moduleIdRef="%s" modelIndex="%d" path="%s">\n'
        '            <property name="family" value="Capacitor"/>\n'
        '            <property name="capacitance" value="%s"/>\n'
        '            <property name="package" value="0603"/>\n'
        '            <title>%s</title>\n'
        '            <views>\n'
        '                <breadboardView layer="breadboard">\n'
        '                    <geometry z="2.56" x="%s" y="%s">\n'
        '                        <transform m11="0" m12="1" m13="0" m21="-1" m22="0" m23="0" '
        'm31="0" m32="0" m33="1"/>\n'
        '                    </geometry>\n'
        '                    <connectors>\n'
        '%s'
        '                    </connectors>\n'
        '                </breadboardView>\n'
        '            </views>\n'
        '        </instance>\n'
        % (MODULE, C4_MI, FZP, VALUE, TITLE, num(loc[0]), num(loc[1]), "".join(cons)))

    # ② 两根连线（`C4` ↔ `L1` 的焊盘）
    def wire(mi, c4_cid, l1_cid, a, b, color):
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
            '                                <connect connectorId="%s" '
            'modelIndex="%d" layer="breadboard"/>\n'
            '                            </connects>\n'
            '                        </connector>\n'
            '                    </connectors>\n'
            '                </breadboardView>\n'
            '            </views>\n'
            '        </instance>\n'
            % (mi, mi, num(a[0]), num(a[1]), num(b[0] - a[0]), num(b[1] - a[1]), color,
               c4_cid, C4_MI, l1_cid, L1_MI))

    # ③ `L1` 的两只脚要**反向登记**这两根线（Fritzing 两边都记 ✓）
    #    这里写的 `connectorId` 是**导线那一端**的 id ⇒ 两根线的 `L1` 侧都是 `connector1` ✓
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

    # ④ 插到 `</instances>` 前
    j = text.rindex("</instances>")
    text = (text[:j] + c4
            + wire(W_A_MI, "connector0", "connector0", p0, COIL0, C_A)
            + wire(W_B_MI, "connector1", "connector1", p1, COIL1, C_B)
            + text[j:])

    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
        for info, data in items:
            if info.filename == name:
                data = text.encode("utf-8")
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.compress_type = info.compress_type
            zi.external_attr = info.external_attr
            zo.writestr(zi, data)

    print("%s（%s）：本体 loc = (%s, %s)，旋转 90°" % (TITLE, VALUE, num(loc[0]), num(loc[1])))
    print("   引线末端 = (%s, %s) / (%s, %s)  ← ⑦ 就在这两点查" % (num(p0[0]), num(p0[1]), num(p1[0]), num(p1[1])))
    print("   Wire%d：→ L1 焊盘 (%s, %s)（COIL_A）" % (W_A_MI, num(COIL0[0]), num(COIL0[1])))
    print("   Wire%d：→ L1 焊盘 (%s, %s)（COIL_B）" % (W_B_MI, num(COIL1[0]), num(COIL1[1])))
    print("⇒ 写出 %s" % out)
    return 0


sys.exit(main(sys.argv[1:]))
