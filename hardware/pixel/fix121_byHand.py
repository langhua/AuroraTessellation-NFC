# -*- coding: utf-8 -*-
r"""收拢用户手改版 `pixel-breadboard121_byHand.fzz` 并绕开 `pin61J`（2026-12-27）

用户把 121 美化了一版：
  · 5V 进线改走顶部直线（`Wire90021803`/`Wire90021735` 改接 `INA1.IN+`，删中间几段）；
  · `INA1.IN−` / `VBS` 改斜线，短了不少 ✓；
  · `INA1.GND` 仍直连 `pin59G`。

检查只剩一处新问题（`audit_layout` ② 13 → 14）：
  `Wire90029067`（`INA1.IN−` 的横段，y≈63）从 `pin61J`（531,63）的**孔口上压过去**；
  那颗孔是 `Wire90021723`（`U2.VO−` → `pin61Y`，5V 红线）的落点 ⇒ 图上看着像短路/插不进去。
改法：只重画这一段 —— 从 `Wire90029056` 的尾端 (558.0053, 62.8694) 往下绕到 y=67.5
（行 J=63 与行 I=72 的中线，离两排孔各 4.5 单位），再横到 col60 竖直到 `pin60J`。
其余线、件、位置一条不动。

用法：
    py -X utf8 fix121_byHand.py pixel-breadboard121_byHand.fzz _work\bb121_fixed.fzz
然后照旧 `finalize_byhand.py _work\bb121_fixed.fzz pixel-breadboard121.fzz` 补内嵌件 + 改名。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, r"F:\git\fritzing-parts-langhua\tools")
import bb_compare as BC                                             # noqa: E402
import rework_u1_006 as RW                                          # noqa: E402
import make_bench121 as B121                                        # noqa: E402


def main(argv):
    src = argv[0]
    out = argv[1]
    RW.BOFF = BC.board_off(src)
    d = RW.Doc(src)

    old = d.inst("Wire90029067")           # 标题是 90029067，modelIndex 是 90029070
    mi_old = old.get("modelIndex")
    d.drop("Wire90029067")
    B121.prune_dangling(d, {mi_old})

    w = d.inst("Wire90029056")
    g = d.geo(w)
    p1 = (float(g.get("x")) + float(g.get("x2")),
          float(g.get("y")) + float(g.get("y2")))
    hole = RW.hxy("pin60J")
    pts = [p1, (p1[0], 67.5), (hole[0], 67.5), hole]
    B121.path_any(d, pts, B121.C_5VIN,
                  ("wire", "Wire90029056", "connector1"), ("hole", "pin60J"))

    print("\n".join(d.log))
    bad = d.qc()
    if bad:
        print("✗ 自检 %d 条不过 ⇒ 不写文件 ✗" % len(bad))
        for b in bad[:20]:
            print("   " + b)
        return 1
    d.save(out)
    print("⇒ 写出 %s（只改 IN− 绕行段；内嵌件留给 finalize_byhand.py 补）" % out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
