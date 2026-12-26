# -*- coding: utf-8 -*-
r"""台架图 119：跟着节点板 v200 同步 —— **加 `SW1`（SK-12D02VG3，飞线）＋ `R8`（100 Ω），删 `LINK1`**

用户 2026-12-26 定的口径（与 `pixel-node-sch-v200.fzz` 同一套）：
  · 台架烧录不再带 `LINK1`（WCH-LinkE-V）—— 改走「LinkE → SH1.0 适配线 → 插 `J1`」，和节点板一致；
  · `SW1` = **AKEYS SK-12D02VG3**（1P2T 卧式 3 脚 ＋ 2 固定脚，脚距 2.0 mm ⇒ **插不上面包板**）
    ⇒ 当**飞线件**摆在板外空白处，3 根「杜邦线」落孔、2 只固定脚各一根到 GND 的 **X 轨**；
      · `SW1.2`（公共）→ bus **28 A–E**（`pin28A`）＝ `SWIO`（`U1.PD1` / `D7`）
      · `SW1.3`（出厂烧录）→ bus **42 A–E**（`pin42A`）＝ `SWIO_FLASH`（`R7.0`）
      · `SW1.1`（链路信号线）→ bus **45 A–E**（`pin45B`）＝ `TX_ALT`（`R8.0`）
      · `SW1.4` / `SW1.5`（固定脚）→ `pin41X` / `pin34X`（X 轨 = GND，经 `Wire90016053` 链回 `bus38`）
  · `R8` = 100 Ω 0603（弯脚件，照 `R7` 竖放跨中缝）：`connector0` = `pin45D`（`TX_ALT`）、
    `connector1` = `pin45F`（bus 45 F–J）⇒ 一根跳线 `pin45G → pin37E` 把它接到 **`DATA_OUT_C`**（bus 37 A–E）
  · `R7.1`（`pin42F`，bus 42 F–J）＋ `D8.0`（`pin47I`，bus 47 F–J）**并进 `DATA_IN_C`**：
    跳线 `pin42I → pin31I`（`SWIO_L` 网消失；bus 42 F–J 与 47 F–J 原来的桥 `Wire90016361` 留着）
  · **拆掉的线**（都是 LINK1 / 旧 SWIO 链的）：
      - `Wire90016372`：LINK1 的 5V0（`pin45Y → pin44J`）
      - 旧 `SWIO → R7.0` 链 `Wire90016360 / 90021743 / 90021742 / 90016362`（`pin28A → pin42B`）
      ⚠ `Wire90016351`（`pin46Z ↔ pin46J`）**留着** —— 它现在给 `D8.1`（`pin46I`）接地 ✓

用法：
    py -X utf8 make_bench119.py [<in.fzz> [<out.fzz>]]
  默认 `<in>` = `pixel-breadboard118.fzz`、`<out>` = `pixel-breadboard119.fzz`。
闸门（改完必跑）：
    py -3.13 <库仓>\tools\bb_probe.py   pixel-breadboard119.fzz --nets=pixel_bench_nets006.py
    py -3.13 audit_layout.py           pixel-breadboard119.fzz --nets=pixel_bench_nets006.py
    py -3.13 <库仓>\tools\bb_precheck.py pixel-breadboard119.fzz --nets=pixel_bench_nets006.py
    py -3.13 <库仓>\tools\render_bb.py  pixel-breadboard119.fzz pixel-breadboard119_preview.png 1800
"""
import copy
import os
import sys
import zipfile
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, r"F:\git\fritzing-parts-langhua\tools")
import bb_compare as BC                                             # noqa: E402
import rework_u1_006 as RW                                          # noqa: E402

SRC = os.path.join(HERE, "pixel-breadboard118.fzz")
OUT = os.path.join(HERE, "pixel-breadboard119.fzz")
LIB_FZPZ = r"F:\git\fritzing-parts-langhua\fzpz"
PART = "SK-12D02VG3"

MI_SW1 = 90029001                   # 远高于旧图最大 modelIndex（90021993），别和 d.nxt 抢号 ✓
MI_R8 = 90029002
BOARD_MI = "5785"

SW1_X, SW1_Y = 300.0, 215.0         # 摆在板子下沿之外（板体到 y=207）✓
R8_COL = 45
R8_M31 = 355.459 + (R8_COL - 42) * 9.0    # 照 R7 的竖放矩阵（col42 → col45）：腿落 pin45D / pin45F

# SK-12D02VG3 面包板 svg 的脚位（`bb_precheck.anchors()` 实测，sketch 单位）
_SW_AX = {"connector0": 9.921259842519685,    # pin 1 = 信号线
          "connector1": 17.007874015748033,   # pin 2 = 公共
          "connector2": 24.09448818897638,    # pin 3 = 出厂烧录
          "connector3": 31.535433070866148,   # pin 4 = 固定脚
          "connector4": 2.4803149606299213}   # pin 5 = 固定脚
_SW_AY = 9.566929133858268


def sw_pin(cid):
    return (SW1_X + _SW_AX[cid], SW1_Y + _SW_AY)


C_SWIO = "#418dd9"                  # 蓝（原 SWIO 链的颜色）
C_FLASH = "#8c3b00"                 # 棕
C_TX = "#a37911"                    # 赭（DATA_OUT_C 那一族）
C_DOUT = "#a37911"
C_DLC = "#999999"                   # 灰（DATA_IN_C）
C_GND = "#404040"                   # 黑

SW1_XML = '''        <instance moduleIdRef="SK-12D02VG3" modelIndex="%d" path="C:/Users/huaru/Documents/Fritzing/parts/user/SK-12D02VG3.fzp">
            <property name="package" value="DIP3+2PIN (8.6 x 4.4 x 4.7 mm)"/>
            <property name="part number" value="SK-12D02VG3"/>
            <title>SW1</title>
            <views>
                <breadboardView layer="breadboard">
                    <geometry z="2.50500" x="%s" y="%s"/>
                    <connectors>
                        <connector connectorId="connector0" layer="breadboard">
                            <geometry x="0" y="0"/>
                            <connects/>
                        </connector>
                        <connector connectorId="connector1" layer="breadboard">
                            <geometry x="0" y="0"/>
                            <connects/>
                        </connector>
                        <connector connectorId="connector2" layer="breadboard">
                            <geometry x="0" y="0"/>
                            <connects/>
                        </connector>
                        <connector connectorId="connector3" layer="breadboard">
                            <geometry x="0" y="0"/>
                            <connects/>
                        </connector>
                        <connector connectorId="connector4" layer="breadboard">
                            <geometry x="0" y="0"/>
                            <connects/>
                        </connector>
                    </connectors>
                </breadboardView>
            </views>
        </instance>
''' % (MI_SW1, RW.fmt(SW1_X), RW.fmt(SW1_Y))


def add_sw1(d):
    d.host.append(ET.fromstring(SW1_XML))
    return d.inst("SW1")


def add_r8(d):
    """照 `R7` 克隆一只 0603（竖放跨中缝），改 modelIndex / 阻值 / 平移列，再接两条腿。"""
    r8 = copy.deepcopy(d.inst("R7"))
    r8.set("modelIndex", str(MI_R8))
    r8.find("title").text = "R8"
    for p in r8.findall("property"):
        if p.get("name") == "resistance":
            p.set("value", "100")
    g = r8.find("views/breadboardView/geometry")
    g.find("transform").set("m31", RW.fmt(R8_M31))
    for c in r8.find("views/breadboardView/connectors"):
        cs = c.find("connects")
        for k in list(cs):
            cs.remove(k)
    d.host.append(r8)
    attach_pin_hole(d, r8, "connector0", "pin45D")
    attach_pin_hole(d, r8, "connector1", "pin45F")
    return r8


def attach_pin_hole(d, inst_el, cid, hole):
    """（用于直接插孔的件：R8）件脚 ↔ 孔，双向记账。"""
    mi = inst_el.get("modelIndex")
    d._add(d.conn(inst_el, cid), hole, BOARD_MI, "breadboardbreadboard")
    d._add(d.hole_el(hole), cid, mi, "breadboard")
    d.log.append("  %s.%s → 孔 %s" % (inst_el.findtext("title"), cid, hole))


def path_from_pin(d, pts, color, pin_title, pin_cid, hole):
    """折线：一端接**悬空件的脚**（`layer="breadboard"`），另一端落孔（`Doc.path` 的 pin 版）。"""
    mis = list(range(d.nxt, d.nxt + len(pts) - 1))
    d.nxt += len(mis)
    pe = d.inst(pin_title)
    pmi = pe.get("modelIndex")
    blk = []
    for i in range(len(pts) - 1):
        if i == 0:
            c0 = ('<connect connectorId="%s" modelIndex="%s" layer="breadboard"/>' % (pin_cid, pmi))
        else:
            c0 = '<connect connectorId="connector1" modelIndex="%d" layer="breadboardWire"/>' % mis[i - 1]
        if i == len(pts) - 2:
            c1 = ('<connect connectorId="%s" modelIndex="%s" layer="breadboardbreadboard"/>'
                  % (hole, BOARD_MI))
        else:
            c1 = '<connect connectorId="connector0" modelIndex="%d" layer="breadboardWire"/>' % mis[i + 1]
        dx = pts[i + 1][0] - pts[i][0]
        dy = pts[i + 1][1] - pts[i][1]
        blk.append("        " + RW.TMPL % (mis[i], "Wire%d" % mis[i], 3.5049 - i * 1e-5,
                                           RW.fmt(pts[i][0]), RW.fmt(pts[i][1]), RW.fmt(dx), RW.fmt(dy),
                                           color, c0, c1))
    d.host.extend(ET.fromstring("<w>%s</w>" % "".join(blk)))
    d._add(d.conn(pe, pin_cid), "connector0", mis[0], "breadboardWire")
    d._add(d.hole_el(hole), "connector1", mis[-1], "breadboardWire")
    d.log.append("  ＋折线 Wire%d…Wire%d（%d 段，%s）%s.%s → %s"
                 % (mis[0], mis[-1], len(mis), color, pin_title, pin_cid, hole))
    return mis


def prune_dangling(d, dropped_mis):
    """删掉指向已删实例的 `<connect>`（所有视图）—— 否则 `bb_precheck` ⑧ 会抓「板件孔声明=各件孔连接」对不上。

    ★ 只清 `modelIndex` 已经不在图里的条目（就是本脚本删掉的那几只 `LINK1` / 旧 SWIO 链线）；
      别的（包括手改稿留下的 schematic 层旧账）**一条不碰**。
    """
    exist = {e.get("modelIndex") for e in d.host}
    n = 0
    for e in d.host:
        vw = e.find("views")
        if vw is None:
            continue
        for v in vw:
            for c in v.iter("connector"):
                cs = c.find("connects")
                for k in (list(cs) if cs is not None else []):
                    if k.get("modelIndex") in dropped_mis and k.get("modelIndex") not in exist:
                        cs.remove(k)
                        n += 1
    if n:
        d.log.append("  ✂ 清掉指向已删实例的悬空 connect %d 条" % n)


def save_with_part(d, out):
    body = ('<?xml version="1.0" encoding="utf-8"?>\n'
            + ET.tostring(d.root, encoding="unicode")).encode("utf-8")
    ET.fromstring(body)
    pz_path = os.path.join(LIB_FZPZ, PART + ".fzpz")
    new_fz = os.path.splitext(os.path.basename(out))[0] + ".fz"   # 内部 .fz 跟输出名走 ✓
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

    # ── ① 删：LINK1 ＋ 它的 5V0 线 ＋ 旧 SWIO→R7.0 链 ──────────────────────
    drop_titles = ("LINK1", "Wire90016372",
                   "Wire90016360", "Wire90021743", "Wire90021742", "Wire90016362")
    dropped_mis = {d.inst(t).get("modelIndex") for t in drop_titles}
    for t in drop_titles:
        d.drop(t)
    prune_dangling(d, dropped_mis)

    # ── ② 加 SW1（飞线件）＋ R8（0603 竖放）──────────────────────────────
    add_sw1(d)
    add_r8(d)

    # ── ③ SW1 的 5 根飞线（3 信号 + 2 固定脚→GND 轨）───────────────────────
    #   SW1.2 公共 → SWIO（bus 28A–E）
    path_from_pin(d, [sw_pin("connector1"), (sw_pin("connector1")[0], 211.0),
                      (229.5, 211.0), (229.5, 162.0), RW.hxy("pin28A")],
                  C_SWIO, "SW1", "connector1", "pin28A")
    #   SW1.3 出厂烧录 → SWIO_FLASH（bus 42A–E，同 R7.0）
    path_from_pin(d, [sw_pin("connector2"), (sw_pin("connector2")[0], 213.0),
                      (355.5, 213.0), (355.5, 162.0), RW.hxy("pin42A")],
                  C_FLASH, "SW1", "connector2", "pin42A")
    #   SW1.1 链路信号线 → TX_ALT（bus 45A–E，同 R8.0）
    path_from_pin(d, [sw_pin("connector0"), (sw_pin("connector0")[0], 209.5),
                      (391.5, 209.5), (391.5, 153.0), RW.hxy("pin45B")],
                  C_TX, "SW1", "connector0", "pin45B")
    #   SW1.4 / SW1.5 固定脚 → X 轨（GND）
    path_from_pin(d, [sw_pin("connector3"), RW.hxy("pin41X")],
                  C_GND, "SW1", "connector3", "pin41X")
    path_from_pin(d, [sw_pin("connector4"), RW.hxy("pin34X")],
                  C_GND, "SW1", "connector4", "pin34X")

    # ── ④ 两根跳线（同列 bus 另一孔 → 目标网）───────────────────────────────
    #   R8.1（bus45 F–J）→ DATA_OUT_C（bus37 A–E），落 pin37E
    d.path([RW.hxy("pin45G"), (387.0, 85.0), (353.0, 85.0), (353.0, 131.5),
            (319.5, 131.5), (319.5, 126.0), RW.hxy("pin37E")],
           C_DOUT, ("hole", "pin45G"), ("hole", "pin37E"))
    #   R7.1 + D8.0（bus42 F–J ↔ bus47 F–J 已由 Wire90016361 桥着）→ DATA_IN_C（bus31 F–J），落 pin31I
    d.path([RW.hxy("pin42I"), (360.0, 76.5), (265.5, 76.5), (265.5, 72.0), RW.hxy("pin31I")],
           C_DLC, ("hole", "pin42I"), ("hole", "pin31I"))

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
