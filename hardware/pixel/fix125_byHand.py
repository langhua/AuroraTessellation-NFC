# -*- coding: utf-8 -*-
r"""承接用户手改版 `pixel-breadboard124_byHand.fzz` → 交付件 125 前的**一处**小修（2027-01-02）：

用户这一版是「搬位置、不动网」（`LA0` 左移 2 列、`D6` 换到 `pin44G/45G`、`D5` 换到 `pin47Z/47Y`、
`U2` 从 col59/60/61 → col44/45/46、`INA1` 挪出板外改导线接）⇒ `bb_probe` **17/17 ✓**、149 个线端全对齐 ✓。

⚠ 唯一真错：**`U2`（CH213）的 y 多挪了 2.25 单位 = 0.63 mm**（x 是准的：−15 列 = −135.0 整）
  ⇒ 3 只腿都离孔 0.63/0.64 mm（`bb_precheck ②` 红 3 条：`connector0→pin44F` / `connector1→pin46F` /
  `connector2→pin45F`；实物插不进 ✗）。
  改法：y 由 `96.7412` 设回 **`94.4912`**（= 124 的那一行 —— 用户是在那一行上整行横移的）⇒ 3 只腿 Δ=0 ✓

用法: py -3.13 fix125_byHand.py <byHand.fzz> <out.fzz>
然后照旧 `finalize_byhand.py <out.fzz> pixel-breadboard125.fzz` 补内嵌件 + 改名。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, r"F:\git\fritzing-parts-langhua\tools")
import bb_compare as BC                                             # noqa: E402
from rework_u1_006 import Doc, fmt                                  # noqa: E402

U2_Y = 94.4912                      # 124 那一行的 y（用户把 U2 整行横移了 15 列，y 没跟着回来）
U2_HOLES = {"connector0": "pin44F", "connector1": "pin46F", "connector2": "pin45F"}


def main(argv):
    src, out = argv[0], argv[1]
    d = Doc(src)

    u2 = d.inst("U2")
    v = d.bv(u2)
    got = {}
    for c in v.find("connectors"):
        for k in c.findall("connects/connect"):
            if k.get("layer") == "breadboardbreadboard":
                got[c.get("connectorId")] = k.get("connectorId")
    if got != U2_HOLES:
        raise SystemExit("✗ U2 的孔声明和预期不一样：%s ⇒ 先人看 ✗" % sorted(got.items()))
    g = v.find("geometry")
    print("① U2 y: %s → %s（x 保持 %s）" % (g.get("y"), fmt(U2_Y), g.get("x")))
    g.set("y", fmt(U2_Y))

    bad = d.qc()
    if bad:
        raise SystemExit("✗ 自检不过：\n  " + "\n  ".join(bad))
    print("② 自检 `Doc.qc()` 空 ✓")
    d.save(out)
    print("③ 写 %s ✓" % out)


if __name__ == "__main__":
    main(sys.argv[1:])
