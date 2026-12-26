# -*- coding: utf-8 -*-
r"""台架图 120：给 `BR+` ↔ `GND` 加 **D9 = BZT52C5V6**（5.6 V 齐纳，库件）

用户 2026-12-26：BZT52C5V6（丝印 W9，SOD-123，5.6 V C 档 ±5%）到货；库件面包板视图按
`TVS-Ada2P` 的实物做法画成 **2 针 2.54 mm 排针载体**（两针正好 100 mil ⇒ 直接跨相邻两孔）
⇒ D9 不再有可弯脚长腿，要落在两个**相邻列**的孔上。

  · `connector0` = **K（阴极，色环端）** → **`BR+`**：`pin17H`（bus 17 F–J，经 `Wire90015715`
    桥到 bus 16 F–J；`R1.1` 在 `pin16H`）✓
  · `connector1` = **A（阳极）** → **`GND`**：`pin18H`（bus 18 F–J 原为空网；跳线
    `pin18G → pin20G` 把它接到 bus 20 F–J = GND ✓，同 D8 的做法：D8 第二脚在 col46 经跳线接地）

★ 为什么是 col 17–18 / row H：
  · `BR+` 只在 col 16/17/34 的 F–J 上；col 17 旁边唯一**空着**的 F–J 列是 **col 18**
    （col 16 旁边 col 15 = `COIL_A`；col 34 两侧是 `5V` / `5V_IN`）⇒ 只能跨 17↔18。
  · 同一行还要两个孔都空：
    - row I（y72）/ row F（y99）⇒ D9 本体压 `R1` / `D3` 的本体框 ✗；
    - row G（y90）⇒ `pin17G` 已是 `Wire90015715` 的端点 ✗；row J（y63）⇒ `pin17J` 已是
      BR+ 走线的端点 ✗；
    ⇒ **row H（y81）**：`pin17H` / `pin18H` 都空，本体框 (130.68,76.68)–(148.32,85.32)
    贴近 `R1` 下沿但不重叠（`bb_precheck` ⑨ ✓），也不盖任何用孔 ✓。
  · GND 跳线选 `pin18G → pin20G`（同一行 y=90，长 5.08 mm）：两端都空；中段只从
    `pin19G`（空孔）上方走过 ✓；`pin20G` 属 col 20 F–J = GND ✓。
   （上一版把 D9 放 `pin17H`/`pin17X`；现在针距固定 100 mil，必须改成相邻列。）

D9 本体：库件 `BZT52C5V6` 面包板视图 5.08×2.54 mm，两针锚点 (4.5,4.5)/(13.5,4.5)；
实例 `loc=(130.5, 76.5)`（无旋转）⇒ 两针正好落在 (135,81)=`pin17H` / (144,81)=`pin18H` ✓。

用法：
    py -X utf8 make_bench120.py [<in.fzz> [<out.fzz>]]
  默认 `<in>` = `pixel-breadboard119.fzz`、`<out>` = `pixel-breadboard120.fzz`。
闸门（改完必跑）：
    py -3.13 <库仓>\tools\bb_probe.py   pixel-breadboard120.fzz --nets=pixel_bench_nets006.py
    py -3.13 audit_layout.py           pixel-breadboard120.fzz --nets=pixel_bench_nets006.py
    py -3.13 <库仓>\tools\bb_precheck.py pixel-breadboard120.fzz --nets=pixel_bench_nets006.py
    py -3.13 <库仓>\tools\render_bb.py  pixel-breadboard120.fzz pixel-breadboard120_preview.png 1800
"""
import os
import sys
import zipfile
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, r"F:\git\fritzing-parts-langhua\tools")
import bb_compare as BC                                             # noqa: E402
import rework_u1_006 as RW                                          # noqa: E402

SRC = os.path.join(HERE, "pixel-breadboard119.fzz")
OUT = os.path.join(HERE, "pixel-breadboard120.fzz")
LIB_FZPZ = r"F:\git\fritzing-parts-langhua\fzpz"
PART = "BZT52C5V6"
MI_D9 = 90029003                    # 高于 119 图里最大 modelIndex（90029002）✓
BOARD_MI = "5785"

# 库件面包板 svg 的实测锚点（`bb_precheck.anchors()`，sketch 单位）
D9_ANCHOR = {"connector0": (4.5, 4.5),              # K（阴极）
             "connector1": (13.5, 4.5)}             # A（阳极）
D9_HOLE = {"connector0": "pin17H",                  # BR+（bus 17 F–J）
           "connector1": "pin18H"}                  # GND（bus 18 F–J + 跳线 pin18G→pin20G）
GND_JUMP = ("pin18G", "pin20G")                     # 把空的 bus 18 F–J 接到 bus 20 F–J（GND）✓
C_GND = "#404040"

D9_XML = '''        <instance moduleIdRef="BZT52C5V6" modelIndex="%d" path="C:/Users/huaru/Documents/Fritzing/parts/user/BZT52C5V6.fzp">
            <property name="family" value="diode"/>
            <property name="type" value="Zener"/>
            <property name="part number" value="BZT52C5V6"/>
            <property name="package" value="Zener on 2.54 mm 2-pad carrier"/>
            <property name="zener voltage" value="5.6V"/>
            <property name="tolerance" value="±5%%"/>
            <property name="power" value="500mW"/>
            <property name="marking" value="W9"/>
            <property name="silk" value="5V6"/>
            <title>D9</title>
            <views>
                <breadboardView layer="breadboard">
                    <geometry z="2.50520" x="%s" y="%s"/>
                    <connectors>
                        <connector connectorId="connector0" layer="breadboard">
                            <geometry x="0" y="0"/>
                            <connects/>
                        </connector>
                        <connector connectorId="connector1" layer="breadboard">
                            <geometry x="0" y="0"/>
                            <connects/>
                        </connector>
                    </connectors>
                </breadboardView>
            </views>
        </instance>
'''


def add_d9(d):
    """D9 是固定 100 mil 双针件：loc = 孔 − svg 锚点（两根针都核对）✓"""
    h0 = RW.hxy(D9_HOLE["connector0"])
    loc = (h0[0] - D9_ANCHOR["connector0"][0], h0[1] - D9_ANCHOR["connector0"][1])
    for cid, hole in D9_HOLE.items():
        hx, hy = RW.hxy(hole)
        ex = loc[0] + D9_ANCHOR[cid][0]
        ey = loc[1] + D9_ANCHOR[cid][1]
        if abs(hx - ex) > 1e-6 or abs(hy - ey) > 1e-6:
            raise SystemExit("✗ D9.%s 针位 (%.4f,%.4f) ≠ 孔 %s (%.4f,%.4f) ⇒ 不是 100 mil 相邻孔 ✗"
                             % (cid, ex, ey, hole, hx, hy))
    xml = D9_XML % (MI_D9, RW.fmt(loc[0]), RW.fmt(loc[1]))
    inst = ET.fromstring(xml)
    d.host.append(inst)
    for cid, hole in D9_HOLE.items():
        d._add(d.conn(inst, cid), hole, BOARD_MI, "breadboardbreadboard")
        d._add(d.hole_el(hole), cid, str(MI_D9), "breadboard")
        d.log.append("  D9.%s → 孔 %s（loc %s,%s + 锚点 %s,%s）"
                     % (cid, hole, RW.fmt(loc[0]), RW.fmt(loc[1]),
                        RW.fmt(D9_ANCHOR[cid][0]), RW.fmt(D9_ANCHOR[cid][1])))
    d.nxt = max(d.nxt, MI_D9 + 1)                # 新线别抢 D9 的 modelIndex ✓
    return inst


def save_with_part(d, out):
    body = ('<?xml version="1.0" encoding="utf-8"?>\n'
            + ET.tostring(d.root, encoding="unicode")).encode("utf-8")
    ET.fromstring(body)
    pz_path = os.path.join(LIB_FZPZ, PART + ".fzpz")
    new_fz = os.path.splitext(os.path.basename(out))[0] + ".fz"
    have = set()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
        for it in d.infos:
            fname = new_fz if it.filename == d.fzname else it.filename
            zi = zipfile.ZipInfo(fname, date_time=it.date_time)
            zi.compress_type = it.compress_type
            zi.external_attr = it.external_attr
            zo.writestr(zi, body if it.filename == d.fzname else d.blob[it.filename])
            have.add(fname)
        with zipfile.ZipFile(pz_path) as pz:
            for n in pz.namelist():
                if n not in have:
                    zo.writestr(n, pz.read(n))
                    have.add(n)


def main(argv):
    src = argv[0] if argv else SRC
    out = argv[1] if len(argv) > 1 else OUT
    RW.BOFF = BC.board_off(src)
    d = RW.Doc(src)
    n0 = len(d.host)

    add_d9(d)
    d.path([RW.hxy(GND_JUMP[0]), RW.hxy(GND_JUMP[1])], C_GND,
           ("hole", GND_JUMP[0]), ("hole", GND_JUMP[1]))

    print("\n".join(d.log))
    bad = d.qc()
    if bad:
        print("✗ 自检 %d 条不过 ⇒ **不写文件** ✗" % len(bad))
        for b in bad[:20]:
            print("   " + b)
        return 1
    print("✓ 自检过：悬空引用 0 ✓｜一孔一端点 ✓｜`<instance>` %d → %d" % (n0, len(d.host)))
    save_with_part(d, out)
    print("⇒ 写出 %s（内嵌 %s）" % (out, PART))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
