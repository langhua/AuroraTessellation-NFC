# -*- coding: utf-8 -*-
r"""把用户手改的 `pixel-breadboard118_byHand.fzz` 收拾成能发的那版（2026-12-24 0:3x）

★ 手改稿电气**全对**（RST 在 5V ✓、DATA_IN_C 三个端子都在 col31 上半 ✓、其它网逐条对过 ✓）；
  只差两处「审计 / 装配」上的账，本脚本就改这两条（别的一条不碰）：

  ① **绕行线的横段走行 B（y=153）** ⇒ 盖住 `pin26B`(R5)/`pin27B`/`pin28B`(D7)/`pin29B`/`pin30B`(DATA_OUT)，
     而且压 D7 本体（`audit_layout` ② 3→8 处、`bb_probe` ⑥ +1）
     ⇒ 横段走 **行 B 与行 A 的中线 y=157.5**（离两排孔各 4.5 单位 ⇒ 不算遮挡 ✓），`pin25B` 那头加一小折角；
     竖段仍沿 col31 上到 `pin31F`（`Wire90021878` 只改接头，不重画）。

  ② **`R2` 两只脚对调**（`connector0` 落 `pin31Y`＝5V 轨、`connector1` 落 `pin31J`＝DATA 列）：
     电阻无极性 ⇒ 电气等价 ✓，但网表按 connector 名记账 ⇒
       · `audit_layout` ⑤「bus 短接 1 处」（Y 轨上 5V 与 DATA_IN_C 看似短接）
       · `bb_probe` ①b `('pin3Y', ['5V','DATA_IN_C'])`
     ⇒ 把 `R2` **绕原位转 180°**（改 `<transform>` 的旋转方向）＋ 两条腿的末点重算、两只脚的孔对调回来。
     （`leg()` 那套只对**没旋转**的件管用 ✗ ⇒ 这里是按 `abs = geom + (m11·x + m21·y + m31, m12·x + m22·y + m32)`
       反解出腿末点的，见下面的 `ROT` / `LEG`。）

用法：
    py -X utf8 fix118_byHand.py pixel-breadboard118_byHand.fzz _work\bb118_fixed.fzz
自检：`Doc.qc()`（悬空引用 / 一孔一端点 / instance 计数）。
"""
import sys

sys.path.insert(0, r"F:\git\fritzing-parts-langhua\tools")
import bb_compare as BC                                             # noqa: E402
import rework_u1_006 as RW                                          # noqa: E402

C_DLC = RW.C_DLC                    # 灰色（DATA_IN_C 那条原来的色 ✓）

# ── ② R2：改 `<transform>` 的旋转方向 + 两条腿末点（local 坐标，相对各 connector 的 geometry）──
#   旧：m11=0 m12=1 m21=-1 m22=0 m31=23.6822 m32=-14.9431   （connector0 在上＝5V 轨）
#   新：m11=0 m12=-1 m21=1 m22=0 m31=14.642  m32=24.0569    （connector0 在下＝pin31J）
#   腿末点：反解 abs = geom + (m11·x + m21·y + m31, m12·x + m22·y + m32) ⇒
#     connector0 → pin31J(261,63) ⇒ p=(8.03533, -4.5405)
#     connector1 → pin31Y(261,36) ⇒ p=(1.6644,  -4.5405)
ROT = {"m11": "0", "m12": "-1", "m13": "0",
       "m21": "1", "m22": "0", "m23": "0",
       "m31": "14.642", "m32": "24.0569", "m33": "1"}
LEG = {"connector0": ("8.03533", "-4.5405"),
       "connector1": ("1.6644", "-4.5405")}
HOLE = {"connector0": "pin31J", "connector1": "pin31Y"}


def fmt(v):
    s = ("%.5f" % float(v)).rstrip("0").rstrip(".")
    return s if s not in ("-0", "") else "0"


def main(argv):
    src, out = argv[0], argv[1]
    RW.BOFF = BC.board_off(src)
    d = RW.Doc(src)
    n0 = len(d.host)

    # ── ① 绕行线：横段抬到行 B/A 中线 y=157.5（`Wire90021875` 换掉；`Wire90021878` 只改接头）──
    d.drop("Wire90021875")
    d.bend("Wire90021878", "connector0", (261.0, 157.5))
    d.path([RW.hxy("pin25B"), (207.0, 157.5), (261.0, 157.5)], C_DLC,
           ("hole", "pin25B"), ("wire", "Wire90021878", "connector0"))

    # ── ② R2 转 180°：connector0→pin31J、connector1→pin31Y ──────────────
    e = d.inst("R2")
    mi = e.get("modelIndex")
    tr = d.bv(e).find("geometry").find("transform")
    for k, v in ROT.items():
        tr.set(k, v)
    for cid, hole in HOLE.items():
        c = d.conn(e, cid)
        # ① 孔 → 脚（breadboard）回指：先摘旧的，再补新的
        cs = c.find("connects")
        for k in list(cs):
            if (k.get("layer") or "") == "breadboardbreadboard":
                d._del(d.hole_el(k.get("connectorId")), cid, mi)
                cs.remove(k)
        d._add(d.hole_el(hole), cid, mi, "breadboard")
        d._add(c, hole, "5785", "breadboardbreadboard")
        # ② 腿末点
        pts = c.find("leg").findall("point")
        pts[-1].set("x", LEG[cid][0])
        pts[-1].set("y", LEG[cid][1])
        d.log.append("  R2.%s → 孔 %s（腿末点 %s,%s）" % (cid, hole, LEG[cid][0], LEG[cid][1]))

    print("\n".join(d.log))
    bad = d.qc()
    if bad:
        print("✗ 自检 %d 条不过 ⇒ **不写文件** ✗" % len(bad))
        for b in bad[:20]:
            print("   " + b)
        return 1
    print("✓ 自检过：悬空引用 0 ✓｜一孔一端点 ✓｜`<instance>` %d → %d" % (n0, len(d.host)))
    d.save(out)
    print("⇒ 写出 %s" % out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
