# -*- coding: utf-8 -*-
r"""承接用户手改版 `pixel-breadboard123_byHand.fzz` → 交付件 124 前的一处小修（2027-01-02）：

用户这一版把「D8 / R8 的长跳线」全化简了 ✓（都不动网表也能读懂，见 `pixel_bench_nets006.py` 图 124）：
  · `D8`（PESD5V0S1BA，**双向**）直接插到 `J1` 的两条铜片上：`pin36I`（= `J1.connector1` GND）／`pin37I`（= `J1.connector2` DATA_IN_C）
  · `R8`（100 Ω，**无极性**）挪到 `pin37C`（DATA_OUT_C）／`pin45C`（TX_ALT）
  · `SW1.connector3` 的线删掉 ✓（壳脚现在走 `<bus id="SHELL">`，接一脚即可 ✓）
  · 跳线 `Wire90022014` 从 `pin31I→pin42I` 挪到 `pin37H→pin42H`，旧链 `pin31F` 那一串整条删掉 ✓

⚠ 唯一真问题（**不是** "看着有没有线"，是台架通电后 DATA_IN 少上拉 ✗）：
  两条跳线一挪，**col31 F–J 那片铜片上就一根线都没有了** ⇒ `R2.connector0`（4.7 kΩ，DATA_IN 上拉）**悬空**，
  `DATA_IN_C` 断成两片（`bb_probe` ⑥ 会报 `pin31J | pin25A,pin37J,pin42F`）。

修法：补**一根** `pin31I → pin37F`（斜拉、蓝色 `#418dd9` = DATA_IN ✓）⇒ 不动别的 ✗。

用法: py -3.13 fix124_byHand.py <byHand.fzz> <out.fzz>
然后照旧 `finalize_byhand.py <out.fzz> pixel-breadboard124.fzz` 补内嵌件 + 改名。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, r"F:\git\fritzing-parts-langhua\tools")
import bb_compare as BC                                             # noqa: E402
import rework_u1_006 as RW                                          # noqa: E402
from rework_u1_006 import Doc, hxy                                  # noqa: E402

C_DATA = "#418dd9"                   # DATA_IN（蓝）✓ 见 `bb_compare.COLOR_NAME`
JUMP = ("pin31I", "pin37F")          # 补的那一根（col31 F–J ↔ col37 F–J）；
#   ⚠ 只能这样拉：`31G→37G/37F`、`31F→37F`、`31I→42I`（挪 `Wire90022014` 回去）全都要**压住已用孔** ✗
#     （`pin31G` 上面压着别人的线、`31F` 那一排是 `D4` 的三只脚、`36I/37I` 是 `D8` 的两只脚）
#     ⇒ 实测唯一 ② 不增加的走法 ✓（`audit_layout` ② = 1、⑥ 8 处 = 基线 ✓）


def main(argv):
    src, out = argv[0], argv[1]
    RW.BOFF = BC.board_off(src)
    d = Doc(src)

    for hid in JUMP:                                        # 两个孔都得空着 ✓
        el = d.hole_el(hid)
        conns = el.find("connects")
        if conns is not None and len(conns):
            raise SystemExit("✗ %s 已经挂着东西了：%s ⇒ 换一根的位置 ✗"
                             % (hid, [c.get("modelIndex") for c in conns]))

    mis = d.path([hxy(JUMP[0]), hxy(JUMP[1])], C_DATA,
                 ("hole", JUMP[0]), ("hole", JUMP[1]))
    print("① 补跳线 %s → %s（Wire%d，%s）" % (JUMP[0], JUMP[1], mis[0], C_DATA))

    bad = d.qc()
    if bad:
        raise SystemExit("✗ 自检不过：\n  " + "\n  ".join(bad))
    print("② 自检 `Doc.qc()` 空 ✓")
    d.save(out)
    print("③ 写 %s ✓" % out)


if __name__ == "__main__":
    main(sys.argv[1:])
