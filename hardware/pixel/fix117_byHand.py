# -*- coding: utf-8 -*-
r"""把手改稿 `pixel-breadboard117_byHand.fzz` 的 4 处收拾干净（2026-12-22 用户改的那版）

用户手改的内容**都保留** ✓（LA0 探头重画、SWIO 拉直、`Wire90015730` 直连 `pin30A→pin32A`、
DATA_OUT 改走板外 `y=261`…）—— 只改这 4 处：

| # | 症状 | 改法 |
|---|---|---|
| ① | `R3.connector0` 落 `pin22A` ⇒ **DATA_IN 断成两片**（`U1.PC1` = `pin21C` 那条 bus 在 col21）| 腿回 `pin21A` |
| ② | RC 左路走 **row I（y=72）** ⇒ 压住 `pin27I`（DATA_IN_C 链线的孔）78% | 回 `y=83.5` 走廊，落 `pin28H` |
| ③ | DATA_OUT 竖线（x=243，`y=261→pin29A`）**穿过 `R5` 本体**（x 242…280 / y 175.7…184.2）| 竖段挪到 x=238，到 `y=170` 再斜进 `pin29A` |
| ④ | DATA_IN_C 连线竖段贴在 **x=162.08 = col20 那一列孔**上（`pin20B…pin20H` 全被压）| 回 `x=157`（col19/20 中间）＋ `y=157.5` |

用法：
    py -X utf8 fix117_byHand.py <byHand.fzz> <out.fzz>
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, r"F:\git\fritzing-parts-langhua\tools")

import bb_compare as BC                                             # noqa: E402
import rework_u1_006 as R                                           # noqa: E402

C_RC = "#ef6100"
C_DATA_OUT = "#33ffc5"
C_DLC = "#999999"


def main(argv):
    src, out = argv[0], argv[1]
    R.BOFF = BC.board_off(src)
    d = R.Doc(src)
    n0 = len(d.host)

    # ── ① R3.1 回 pin21A（`U1.PC1` = pin21C，col21 下半那条 bus）────────
    d.leg("R3", "connector0", "pin21A")

    # ── ② RC 左路：row I（压 pin27I）→ y=83.5 走廊，落 pin28H ──────────
    d.to_hole("Wire90021914", "connector1", "pin28H")      # pin28I → pin28H
    d.bend("Wire90021869", "connector1", (153.0, 83.5))    # 从 pin19H 直接下到走廊
    d.bend("Wire90021914", "connector0", (234.0, 83.5))    # 走廊右端 → 再上 pin28H
    d.path([(153.0, 83.5), (234.0, 83.5)], C_RC,
           ("wire", "Wire90021869", "connector1"), ("wire", "Wire90021914", "connector0"))

    # ── ③ DATA_OUT 竖线让开 R5 本体：x=243 → x=238，y=170 再斜进 pin29A ─
    d.bend("Wire90021866", "connector1", (238.0, 261.11))
    d.bend("Wire90021867", "connector0", (238.0, 170.0))
    d.path([(238.0, 261.11), (238.0, 170.0)], C_DATA_OUT,
           ("wire", "Wire90021866", "connector1"), ("wire", "Wire90021867", "connector0"))

    # ── ④ DATA_IN_C 连线竖段回 x=157（别压在 col20 那列孔上）───────────
    d.bend("Wire90021875", "connector1", (207.0, 157.5))
    d.bend("Wire90021877", "connector0", (157.0, 157.5))
    d.bend("Wire90021877", "connector1", (157.0, 81.0))
    d.bend("Wire90021878", "connector0", (157.0, 81.0))
    d.path([(207.0, 157.5), (157.0, 157.5)], C_DLC,
           ("wire", "Wire90021875", "connector1"), ("wire", "Wire90021877", "connector0"))

    print("\n".join(d.log))
    bad = d.qc()
    if bad:
        print("✗ 自检 %d 条不过 ⇒ 不写文件 ✗" % len(bad))
        for b in bad[:20]:
            print("   " + b)
        return 1
    print("✓ 自检过：悬空引用 0 ✓｜一孔一端点 ✓｜`<instance>` %d → %d" % (n0, len(d.host)))
    d.save(out)
    print("⇒ 写出 %s" % out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
