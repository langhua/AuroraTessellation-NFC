# -*- coding: utf-8 -*-
r"""台架图 120：给 `BR+` ↔ `GND` 加 **D9 = BZT52C5V6**（5.6 V 齐纳，SOD-123，库件）

用户 2026-12-26：BZT52C5V6（丝印 W9，SOD-123，5.6 V C 档 ±5%）到货。
装法（与 2026-12-23 说好的「∏ 形焊两根针/短硬线」一致）：把 SOD-123 焊到两根针上，
腿上掰到两个面包板孔里 ——

  · `connector0` = **K（阴极，色环端）** → **`BR+`**：`pin17H`（bus 17 F–J，经 `Wire90015715`
    桥到 bus 16 F–J；`R1.1` 在 `pin16H`）✓
  · `connector1` = **A（阳极）** → **`GND`**：`pin17X`（X 轨 = GND，经 `Wire90016053` 链回 bus38）✓

★ 为什么不用 `pin16I`（bus 16 F–J，紧挨 `R1.1` 的 `pin16H`）：
  `audit_layout` ④「用孔落在别的件本体框里」—— `R1`（0603 横放）本体框是
  (116.02, 67.7)–(153.87, 76.2)，`pin16I`=(126,72)、`pin17I`=(135,72) **都框在里面** ⇒ 会多一条 ④ ✗。
  `pin17H`=(135,81) / `pin17X`=(135,189) 都空、都没被遮挡，也不用跨任何本体 ✓。

D9 本体（SOD-123 焊到两根针上，保持库件 12×4 mm 的 1:1 画法）：摆在中间槽 y≈120、col 17–18
（x 147.25–156.75），两条腿直接伸到上/下两个孔：
  · 腿1 (147.25,120) → `(135,81)` = `pin17H`
  · 腿2 (156.75,120) → `(135,189)` = `pin17X`
  · 本体框（`part_box.body_box`，含焊盘圆）x 143.99–160.01、y 117.17–122.84 ⇒ 不压任何用孔／别的本体 ✓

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

# 库件面包板 svg 的实测锚点（`bb_precheck.anchors()` / `leg_tips()`，sketch 单位）
D9_LOC = (130.7401575, 112.9133858)                 # 本体 (147.25–156.75, 117.17–122.84)
D9_GEOM = {"connector0": (16.511811, 7.086614),     # K：腿根 (147.252, 120.000)
           "connector1": (26.007874, 7.086614)}     # A：腿根 (156.748, 120.000)
D9_HOLE = {"connector0": "pin17H",                  # BR+（bus 17 F–J）
           "connector1": "pin17X"}                  # GND（X 轨）

D9_XML = '''        <instance moduleIdRef="BZT52C5V6" modelIndex="%d" path="C:/Users/huaru/Documents/Fritzing/parts/user/BZT52C5V6.fzp">
            <property name="family" value="diode"/>
            <property name="type" value="Zener"/>
            <property name="part number" value="BZT52C5V6"/>
            <property name="package" value="SOD-123"/>
            <property name="zener voltage" value="5.6V"/>
            <property name="tolerance" value="±5%%"/>
            <property name="power" value="500mW"/>
            <property name="marking" value="W9"/>
            <title>D9</title>
            <views>
                <breadboardView layer="breadboard">
                    <geometry z="2.50520" x="%s" y="%s"/>
                    <connectors>
                        <connector connectorId="connector0" layer="breadboard">
                            <geometry x="%s" y="%s"/>
                            <leg><point x="0" y="0"/><bezier/><point x="%s" y="%s"/><bezier/></leg>
                            <connects/>
                        </connector>
                        <connector connectorId="connector1" layer="breadboard">
                            <geometry x="%s" y="%s"/>
                            <leg><point x="0" y="0"/><bezier/><point x="%s" y="%s"/><bezier/></leg>
                            <connects/>
                        </connector>
                    </connectors>
                </breadboardView>
            </views>
        </instance>
'''


def add_d9(d):
    """D9 插 `pin17H`（K=BR+）/ `pin17X`（A=GND）—— 腿末点按「孔 − 腿根」算 ✓"""
    val = {}
    for cid, hole in D9_HOLE.items():
        hx, hy = RW.hxy(hole)
        sx = D9_LOC[0] + D9_GEOM[cid][0]
        sy = D9_LOC[1] + D9_GEOM[cid][1]
        val[cid] = (hx - sx, hy - sy)
    xml = D9_XML % (
        MI_D9, RW.fmt(D9_LOC[0]), RW.fmt(D9_LOC[1]),
        RW.fmt(D9_GEOM["connector0"][0]), RW.fmt(D9_GEOM["connector0"][1]),
        RW.fmt(val["connector0"][0]), RW.fmt(val["connector0"][1]),
        RW.fmt(D9_GEOM["connector1"][0]), RW.fmt(D9_GEOM["connector1"][1]),
        RW.fmt(val["connector1"][0]), RW.fmt(val["connector1"][1]))
    inst = ET.fromstring(xml)
    d.host.append(inst)
    for cid, hole in D9_HOLE.items():
        d._add(d.conn(inst, cid), hole, BOARD_MI, "breadboardbreadboard")
        d._add(d.hole_el(hole), cid, str(MI_D9), "breadboard")
        d.log.append("  D9.%s → 孔 %s（腿末点 %s,%s）"
                     % (cid, hole, RW.fmt(val[cid][0]), RW.fmt(val[cid][1])))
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
