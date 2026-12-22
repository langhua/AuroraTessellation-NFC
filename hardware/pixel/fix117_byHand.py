# -*- coding: utf-8 -*-
r"""台架图 117：把手改稿收拾干净（**幂等** ✓ —— 已经改过的那几条会自动跳过）

用户 12-22 手改的那一版（`pixel-breadboard117_byHand.fzz`，23:47 那稿）里有 5 处要收拾；
用户改的内容（重画 `LA0` 探头 / `SWIO` 拉直 / `Wire90015730` 直连 `pin30A→pin32A` /
DATA_OUT 改走板外 `y=261` …）**全部保留** ✓。

| # | 症状 | 改法 |
|---|---|---|
| ① | `R3.connector0` 落 `pin22A` ⇒ **DATA_IN 断成两片**（`U1.PC1` = `pin21C` 那条 bus 在 col21）| 腿回 `pin21A` |
| ② | RC 左路走 **row I（y=72）** ⇒ 压住 `pin27I`（DATA_IN_C 链线的孔）78% | 回 `y=83.5` 走廊，落 `pin28H` |
| ③ | DATA_OUT 竖线（x=243，`y=261→pin29A`）**穿过 `R5` 本体**（x 242…280 / y 175.7…184.2）| 竖段挪 x=238，到 `y=170` 再斜进 `pin29A` |
| ④ | DATA_IN_C 连线竖段贴在 **x=162.08 = col20 那一列孔**上（`pin20B…pin20H` 全被压）| 回 `x=157`（col19/20 中间）＋ `y=157.5` |
| ⑤ | `Wire90015726`（`pin19F↔pin19E`）是旧「RC 走 col19 下半」的过桥线；现在 RC 从 `pin19H`（上半）进 ⇒ col19 下半一个件都没有 | **删掉**（用户 12-22 点名）|

★ 为什么写成**幂等** ✗（2026-12-23 00:0x 踩过 ✓）：用户在 23:56 把 `*_byHand.fzz` 换成了
  「已经发出去的那版 117」⇒ 脚本再跑一遍就把 3 根线**又加了一遍**（`Wire90021985/6/7` 变成孤儿、
  `Wire90021988/9/90` 重复）✗ ⇒ 现在每条都先看一眼「是不是已经改过」✓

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


def geo(d, title):
    g = d.bv(d.inst(title)).find("geometry")
    return tuple(round(float(g.get(k) or 0), 2) for k in ("x", "y", "x2", "y2"))


def holes(d, title, cid):
    cs = d.conn(d.inst(title), cid).find("connects")
    return [(k.get("connectorId") or "") for k in (cs if cs is not None else [])
            if (k.get("layer") or "").endswith("breadboardbreadboard")]


def has_wire(d, want, tol=0.6):
    """图上已经有一根几何 = `want`（(x, y, x2, y2)）的线 ⇒ 返回它的名字 ✓（没有 ⇒ None）"""
    for e in d.host:
        if (e.get("moduleIdRef") or "") != "WireModuleID":
            continue
        bv = d.bv(e)
        g = bv.find("geometry") if bv is not None else None
        if g is None:
            continue
        cur = tuple(float(g.get(k) or 0) for k in ("x", "y", "x2", "y2"))
        if all(abs(cur[i] - want[i]) <= tol for i in range(4)):
            return (e.findtext("title") or "").strip()
    return None


def exists(d, title):
    return any((e.findtext("title") or "").strip() == title for e in d.host)


def main(argv):
    src, out = argv[0], argv[1]
    R.BOFF = BC.board_off(src)
    d = R.Doc(src)
    n0 = len(d.host)
    done = []

    # ── ① R3.1 回 pin21A（`U1.PC1` = pin21C，col21 下半那条 bus）────────
    if "pin21A" not in holes(d, "R3", "connector0"):
        d.leg("R3", "connector0", "pin21A")
        done.append("①")
    else:
        print("  · ① 已经是 pin21A ⇒ 跳过")

    # ── ② RC 左路：row I（压 pin27I）→ y=83.5 走廊，落 pin28H ──────────
    if not has_wire(d, (153.0, 83.5, 81.0, 0.0)):
        d.to_hole("Wire90021914", "connector1", "pin28H")  # pin28I → pin28H
        d.bend("Wire90021869", "connector1", (153.0, 83.5))  # 从 pin19H 直接下到走廊
        d.bend("Wire90021914", "connector0", (234.0, 83.5))  # 走廊右端 → 再上 pin28H
        d.path([(153.0, 83.5), (234.0, 83.5)], C_RC,
               ("wire", "Wire90021869", "connector1"), ("wire", "Wire90021914", "connector0"))
        done.append("②")
    else:
        print("  · ② 走廊线已在 ⇒ 跳过")

    # ── ③ DATA_OUT 竖线让开 R5 本体：x=243 → x=238，y=170 再斜进 pin29A ─
    if not has_wire(d, (238.0, 261.11, 0.0, -91.11)):
        d.bend("Wire90021866", "connector1", (238.0, 261.11))
        d.bend("Wire90021867", "connector0", (238.0, 170.0))
        d.path([(238.0, 261.11), (238.0, 170.0)], C_DATA_OUT,
               ("wire", "Wire90021866", "connector1"), ("wire", "Wire90021867", "connector0"))
        done.append("③")
    else:
        print("  · ③ x=238 那段已在 ⇒ 跳过")

    # ── ④ DATA_IN_C 连线竖段回 x=157（别压在 col20 那列孔上）───────────
    if not has_wire(d, (207.0, 157.5, -50.0, 0.0)):
        d.bend("Wire90021875", "connector1", (207.0, 157.5))
        d.bend("Wire90021877", "connector0", (157.0, 157.5))
        d.bend("Wire90021877", "connector1", (157.0, 81.0))
        d.bend("Wire90021878", "connector0", (157.0, 81.0))
        d.path([(207.0, 157.5), (157.0, 157.5)], C_DLC,
               ("wire", "Wire90021875", "connector1"), ("wire", "Wire90021877", "connector0"))
        done.append("④")
    else:
        print("  · ④ x=157 那段已在 ⇒ 跳过")

    # ── ⑤ 删掉 `Wire90015726`（`pin19F↔pin19E`：旧 RC 走 col19 下半的过桥线）─
    if exists(d, "Wire90015726"):
        d.drop("Wire90015726")
        done.append("⑤")
    else:
        print("  · ⑤ Wire90015726 已经不在 ⇒ 跳过")

    print("\n".join(d.log))
    print("本次改了：%s" % ("、".join(done) if done else "（无 —— 已经是收拾好的版本 ✓）"))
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
