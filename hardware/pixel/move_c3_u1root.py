# -*- coding: utf-8 -*-
r"""台架 121：把 `C3`（10 µF 电解）改到 U1 的 **pin9/pin7 脚根**（2026-12-31）

为什么不是"直接插进去"（穷举过，`audit_layout` / `bb_precheck` 全红）：
  · `C3` 是 core `capacitor_electrolytic_medium`，**脚距 2.54 mm**、本体 63×28 单位；
  · U1 的 pin9（VDD）= `col22` F–J、pin7（VSS）= `col24` F–J ⇒ 两条 5 孔条**相隔 5.08 mm**；
  · 中间又被 `C2`（`pin22I`/`pin24I`）和 U1 转接板本体（x 166.5…256.5 / y 85.5…148.5）占着
    ⇒ 全图没有任何"两脚落在 22/24 孔条"的合法摆位（连带 1 根跳线的也没有）。

所以照 `C2` 的做法（它就是**橡皮筋引线** `<leg>` 掰到 22I/24I 的 ✓）：
  · `C3` 本体摆 **U1 上方空位**（x 226.0…254.35 / y −1…61.9，镜像：5V 脚在左）；
  · 两只脚用 `<leg>` 的末点**掰到** `pin22F`（5V）/ `pin24F`（GND）—— 实物就是「把电解电容两条
    长腿掰开 5.08 mm 插进 22F / 24F」。
  · 为什么是 **F 行**不是 H 行：H 行（`pin22H`/`pin24H`）被 `Wire90021869` 横穿（遮挡 78% ⇒
    `audit_layout ②` 直接红）；F 行两个孔干净 ✓。
  · 网表不变：`C3.connector1` = 5V、`C3.connector0` = GND（`pixel_bench_nets006.py` 不用改）。

用法： py -X utf8 move_c3_u1root.py <in.fzz> <out.fzz>
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, r"F:\git\fritzing-parts-langhua\tools")
import bb_compare as BC                                             # noqa: E402
import part_box as PB                                               # noqa: E402
import rework_u1_006 as RW                                          # noqa: E402

C3_LOC = (254.35, -1.0)          # 本体左上（镜像后）：x 226.0…254.35 / y −1…61.9
PINS = (("connector0", "pin24H", "GND"),      # C3.connector0 → GND（col24 F–J）
        ("connector1", "pin22H", "5V"))       # C3.connector1 → 5V （col22 F–J）

# 让路：`Wire90021869` 原来沿 **H 行** 从 pin19H(153,81) 直拉 pin28H(234,81)，正好从 22H/24H
# 上面压过去（遮挡 78% ⇒ audit ② 红）⇒ 上下绕到 y=76.5（H=81 / I=72 的中线，离两排孔各 4.5
# 单位 > HOLE_R+WIRE_H≈2.2 ✓）
BEND_Y = 76.5
BEND_WIRE = "Wire90021869"
BEND_COLOR = "#ef6100"
BEND_ENDS = ("pin19H", "pin28H")


def main(argv):
    src, out = argv[0], argv[1]
    RW.BOFF = BC.board_off(src)
    d = RW.Doc(src)

    c3 = d.inst("C3")
    mi = c3.get("modelIndex")
    g = d.bv(c3).find("geometry")
    g.set("x", RW.fmt(C3_LOC[0]))
    g.set("y", RW.fmt(C3_LOC[1]))
    tf = g.find("transform")
    if tf is None:
        tf = RW.ET.SubElement(g, "transform")
    for k, v in (("m11", "-1"), ("m12", "0"), ("m13", "0"),
                 ("m21", "0"), ("m22", "1"), ("m23", "0"),
                 ("m31", "0"), ("m32", "0"), ("m33", "1")):
        tf.set(k, v)
    base = PB.tf_of(g)

    # 先把那根横穿 H 行的线绕开（C3 的腿要落 22H/24H）
    a = RW.hxy(BEND_ENDS[0])
    b = RW.hxy(BEND_ENDS[1])
    d.drop(BEND_WIRE)
    d.path([a, (a[0], BEND_Y), (b[0], BEND_Y), b], BEND_COLOR,
           ("hole", BEND_ENDS[0]), ("hole", BEND_ENDS[1]))

    for cid, hole, net in PINS:
        c = d.conn(c3, cid)
        cg, lg = c.find("geometry"), c.find("leg")
        hx, hy = RW.hxy(hole)
        # 腿末点（局部）= A⁻¹(孔 − loc) − 脚的局部坐标；本件 A = 镜像 ⇒ A⁻¹ = A ✓
        lx, ly = PB.apply(base, hx - C3_LOC[0], hy - C3_LOC[1])
        lx -= float(cg.get("x"))
        ly -= float(cg.get("y"))
        pts = lg.findall("point")
        pts[0].set("x", "0")
        pts[0].set("y", "0")
        pts[-1].set("x", "%.4f" % lx)
        pts[-1].set("y", "%.4f" % ly)
        # connects（双向）：摘旧孔 → 接新孔
        cs = d.connects(c)
        for k in list(cs):
            if (k.get("layer") or "") == "breadboardbreadboard":
                old = k.get("connectorId")
                pe = d.hole.get(old)
                if pe is not None:
                    d._del(pe, cid, mi)
                    pcs = pe.find("connects")
                    if pcs is None or not len(list(pcs)):
                        d.bbcons.remove(pe)
                        d.hole.pop(old, None)
                cs.remove(k)
        d._add(c, hole, "5785", "breadboardbreadboard")
        d._add(d.hole_el(hole), cid, mi, "breadboard")
        d.log.append("  C3.%s (%s) 腿 → %s (local %+.4f, %+.4f)" % (cid, net, hole, lx, ly))

    print("\n".join(d.log))
    bad = d.qc()
    if bad:
        print("✗ 自检 %d 条不过 ⇒ 不写文件 ✗" % len(bad))
        for b in bad[:20]:
            print("   " + b)
        return 1
    d.save(out)
    print("⇒ 写出 %s" % out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
