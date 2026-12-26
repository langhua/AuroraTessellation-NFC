# -*- coding: utf-8 -*-
r"""台架图 121：在 120 上把 **INA226（R100）** 串进整板 5V 进线，做台架电流表

用户 2026-12-27：在 pixel 面包板里加上 INA226 板的使用；像 `LA0`（nanoDLA）/`LINK1` 一样当
**台架仪表**示意（模块摆在面包板右侧飞线，不插孔）。测点用户选 **整板供电**：

  · 原 `5V_IN`（J1/J2 → U2.CH213.VI+）从 U2 前断开，拆成两段：
      - `5V_IN`   = J1.1 + J2.1 + INA1.IN+（外部 5V 进线侧）
      - `5V_IN_B` = INA1.IN− + INA1.VBS + U2.VI+ + D6.1（进 CH213 的板侧）
  · 板侧仍走 col60 F–J：`pin60F`=`U2.VI+`、`pin60H`=`D6.1`，空出的 `pin60J`/`pin60I`
    分别接 INA1.IN− / INA1.VBS；`pin60G` 留空；
  · 删掉原来最后一段 `Wire90021820`（`pin60I → 504.02,72.04`），把 5V 进线从
    `Wire90021824.connector0`（504.02,72.04）接到 INA1.IN+；
  · INA1.GND → `pin59G`（col59 F–J = GND）；VCC/SDA/SCL/ALE 不接（仪表，外部主机供电/读取，像 LA0）；
  · 模块旋转 −90° 摆在面包板右侧（本体不盖孔、不压件），4 根飞线落地。

用法：
    py -X utf8 make_bench121.py [<in.fzz> [<out.fzz>]]
  默认 `<in>` = `pixel-breadboard120.fzz`、`<out>` = `pixel-breadboard121.fzz`。
闸门（改完必跑）：
    py -3.13 <库仓>\tools\bb_probe.py   pixel-breadboard121.fzz --nets=pixel_bench_nets006.py
    py -3.13 audit_layout.py           pixel-breadboard121.fzz --nets=pixel_bench_nets006.py
    py -3.13 <库仓>\tools\bb_precheck.py pixel-breadboard121.fzz --nets=pixel_bench_nets006.py
    py -3.13 <库仓>\tools\render_bb.py  pixel-breadboard121.fzz pixel-breadboard121_preview.png 1800
"""
import os
import sys
import zipfile
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, r"F:\git\fritzing-parts-langhua\tools")
import bb_compare as BC                                             # noqa: E402
import part_box as PB                                               # noqa: E402
import rework_u1_006 as RW                                          # noqa: E402

SRC = os.path.join(HERE, "pixel-breadboard120.fzz")
OUT = os.path.join(HERE, "pixel-breadboard121.fzz")
LIB = r"F:\git\fritzing-parts-langhua"
PART = "INA226-R100"
MI_INA1 = 90029050          # 120 已有 Wire90029004（D9 GND 跳线）⇒ 留足空号；新线从 90029051 起
BOARD_MI = "5785"

# 4 根飞线：线色沿用 5V_IN 的品红；GND 用黑
C_5VIN = "#fa50e6"
C_GND = "#404040"

# 模块本体左边离板边留 ~3.35 单位（板右边 = 562.65，孔最后一列 col63 = 549）
INA_BODY_LEFT = 566.0

INA_XML = '''        <instance moduleIdRef="INA226-R100" modelIndex="%d" path="C:/Users/huaru/Documents/Fritzing/parts/user/INA226-R100.fzp">
            <property name="family" value="current sensor"/>
            <property name="part number" value="INA226-R100"/>
            <property name="shunt" value="0.1Ω (R100)"/>
            <title>INA1</title>
            <views>
                <breadboardView layer="breadboard">
                    <geometry z="2.50500" x="0" y="0">
                        <transform m11="0.000000" m12="1.000000" m13="0.000000" m21="-1.000000" m22="0.000000" m23="0.000000" m31="%s" m32="%s" m33="1.000000"/>
                    </geometry>
                    <connectors>
%s
                    </connectors>
                </breadboardView>
            </views>
        </instance>
'''


def part_local_pins(part_id):
    svg = os.path.join(LIB, "svg", part_id, "svg.breadboard.%s_breadboard.svg" % part_id)
    root = ET.parse(svg).getroot()
    pts, bad = PB.pin_points(root)
    if bad:
        raise SystemExit("✗ %s pin_points 失败: %s" % (part_id, bad))
    k, (ox, oy) = PB.svg_k(root)
    out = {}
    for c, p in pts.items():
        cid = "connector" + c.split("connector")[-1].replace("pin", "").replace("pad", "")
        out[cid] = ((p[0] - ox) * k, (p[1] - oy) * k)
    return out, PB.body_box(svg)


def add_ina1(d):
    local, box = part_local_pins(PART)
    m11, m12, m21, m22 = 0.0, 1.0, -1.0, 0.0
    m31 = INA_BODY_LEFT + box[3]          # x' = -y + m31 ⇒ 本体左边 = m31 - y1
    m32 = 90.0 - local["connector6"][0]   # pin6(GND) 的 y' 对齐 row G=90 ✓（pin1..7 → 45/54/63/72/81/90/99）
    conns = []
    for i in range(8):
        conns.append('                        <connector connectorId="connector%d" layer="breadboard">\n'
                     '                            <geometry x="0" y="0"/>\n'
                     '                            <connects/>\n'
                     '                        </connector>' % i)
    xml = INA_XML % (MI_INA1, RW.fmt(m31), RW.fmt(m32), "\n".join(conns))
    inst = ET.fromstring(xml)
    d.host.append(inst)
    abs_pins = {}
    for cid, (px, py) in local.items():
        abs_pins[cid] = (m11 * px + m21 * py + m31, m12 * px + m22 * py + m32)
    d.log.append("  ＋INA1（%s，-90°）pin 列 x=%.3f，y=%s" % (
        PART, abs_pins["connector0"][0], "/".join("%.2f" % abs_pins["connector%d" % i][1] for i in range(8))))
    d.nxt = max(d.nxt, MI_INA1 + 1)
    return inst, abs_pins


def path_any(d, pts, color, a, b):
    """折线：两端各可接 pin / hole / existing wire。
    a/b = ('pin', title, cid) / ('hole', hole) / ('wire', title, cid)
    """
    mis = list(range(d.nxt, d.nxt + len(pts) - 1))
    d.nxt += len(mis)

    def end_connect(spec):
        if spec[0] == "hole":
            return ('<connect connectorId="%s" modelIndex="%s" layer="breadboardbreadboard"/>'
                    % (spec[1], BOARD_MI))
        if spec[0] == "pin":
            e = d.inst(spec[1])
            return ('<connect connectorId="%s" modelIndex="%s" layer="breadboard"/>'
                    % (spec[2], e.get("modelIndex")))
        if spec[0] == "wire":
            e = d.inst(spec[1])
            return ('<connect connectorId="%s" modelIndex="%s" layer="breadboardWire"/>'
                    % (spec[2], e.get("modelIndex")))
        raise ValueError(spec)

    blk = []
    for i in range(len(pts) - 1):
        if i == 0:
            c0 = end_connect(a)
        else:
            c0 = ('<connect connectorId="connector1" modelIndex="%d" layer="breadboardWire"/>' % mis[i - 1])
        if i == len(pts) - 2:
            c1 = end_connect(b)
        else:
            c1 = ('<connect connectorId="connector0" modelIndex="%d" layer="breadboardWire"/>' % mis[i + 1])
        dx = pts[i + 1][0] - pts[i][0]
        dy = pts[i + 1][1] - pts[i][1]
        blk.append("        " + RW.TMPL % (mis[i], "Wire%d" % mis[i], 3.5049 - i * 1e-5,
                                           RW.fmt(pts[i][0]), RW.fmt(pts[i][1]), RW.fmt(dx), RW.fmt(dy),
                                           color, c0, c1))
    d.host.extend(ET.fromstring("<w>%s</w>" % "".join(blk)))

    def attach(spec, conn_id, wire_mi):
        if spec[0] == "hole":
            d._add(d.hole_el(spec[1]), conn_id, wire_mi, "breadboardWire")
        elif spec[0] == "pin":
            e = d.inst(spec[1])
            d._add(d.conn(e, spec[2]), conn_id, wire_mi, "breadboardWire")
        elif spec[0] == "wire":
            e = d.inst(spec[1])
            d.detach(e, spec[2])
            d._add(d.conn(e, spec[2]), conn_id, wire_mi, "breadboardWire")

    attach(a, "connector0", mis[0])
    attach(b, "connector1", mis[-1])
    d.log.append("  ＋折线 Wire%d…Wire%d（%d 段，%s）%s → %s"
                 % (mis[0], mis[-1], len(mis), color, a, b))
    return mis


def prune_dangling(d, dropped_mis):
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
    pz_path = os.path.join(LIB, "fzpz", PART + ".fzpz")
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

    # ── ① 删掉进线最后一段（pin60I → 504.02,72.04），腾出 pin60I 给 INA1.VBS ──
    drop_title = "Wire90021820"
    dropped = {d.inst(drop_title).get("modelIndex")}
    w_keep = d.inst("Wire90021824")
    keep_p0 = (float(d.geo(w_keep).get("x")), float(d.geo(w_keep).get("y")))
    d.drop(drop_title)
    prune_dangling(d, dropped)

    # ── ② 摆 INA1（-90°，板右外）─────────────────────────────────────────
    _, pins = add_ina1(d)

    # ── ③ 4 根飞线 ───────────────────────────────────────────────────────
    # 5V_IN 进线：Wire90021824.connector0 (504.02,72.04) → 绕上方 → INA1.IN+
    path_any(d, [keep_p0, (490.0, keep_p0[1]), (490.0, 20.0), (564.0, 20.0),
                 (564.0, pins["connector0"][1]), pins["connector0"]],
             C_5VIN, ("wire", "Wire90021824", "connector0"), ("pin", "INA1", "connector0"))
    # 板侧 IN− → pin60J（col60 F–J = U2.VI+ / D6.1）
    path_any(d, [pins["connector1"], (552.0, pins["connector1"][1]),
                 (552.0, pins["connector2"][1]), (522.0, pins["connector2"][1]),
                 RW.hxy("pin60J")],
             C_5VIN, ("pin", "INA1", "connector1"), ("hole", "pin60J"))
    # 板侧 VBS → pin60I（同一 col60 F–J 总线上，另一空孔 ✓）
    path_any(d, [pins["connector2"], (560.0, pins["connector2"][1]),
                 (560.0, pins["connector4"][1]), (522.0, pins["connector4"][1])],
             C_5VIN, ("pin", "INA1", "connector2"), ("hole", "pin60I"))
    # 仪表地 → pin59G（col59 F–J = GND）
    path_any(d, [pins["connector6"], RW.hxy("pin59G")],
             C_GND, ("pin", "INA1", "connector6"), ("hole", "pin59G"))

    print("\n".join(d.log))
    bad = d.qc()
    if bad:
        print("✗ 自检 %d 条不过 ⇒ 不写文件 ✗" % len(bad))
        for b in bad[:20]:
            print("   " + b)
        return 1
    print("✓ 自检过：悬空引用 0 ✓｜一孔一端点 ✓｜<instance> %d → %d" % (n0, len(d.host)))
    save_with_part(d, out)
    print("⇒ 写出 %s（内嵌 %s）" % (out, PART))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
