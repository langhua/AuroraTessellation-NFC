# -*- coding: utf-8 -*-
r"""承接用户手改版 `pixel-main-breadboard_byHand.fzz` → 交付件前的**一处**小修（2027-01-02）：

用户把主控板上的 `J3`（链首 **SH-1.0-3P-V**）**转了 180°**（`transform m11=-1, m22=-1`，y 45 → 72 让三只脚
仍落在 `pin51F/52F/53F`）⇒ 脚序从「1=5V 2=GND 3=DATA」变成「**1=DATA 2=GND 3=5V**」——
这样才和**节点台（`pixel-breadboard125.fzz`）的 `J3`** 同序（节点 `J3` = 1=DATA_IN_C / 2=GND / 3=5V_IN；
节点 `J1`/`J2` 则是 1=5V_IN，别接错）。用户 2027-01-02 确认「主控 `J3` → 节点 `J3`」走这条。

修两件事（电性/几何一字不动 ✓）：
  ① 图例 ⑦ 的文字：`1=5V 2=GND 3=DATA` → **`1=DATA 2=GND 3=5V`**（老文字会误导人插反）
  ② 顺带核对 `J3` 的脚确实按 180° 后的顺序落孔（`connector0→pin53F`、`connector2→pin51F`），
     不对就停下（别在错的前提下改文字 ✓）

网表那一半在 `pixel_main_nets.py`（`EXPECT` / `NETS` 里 `J3` 的 1↔3 对调）＋ `build_main_bb.py`（生成器同步）。

用法: py -3.13 fix_main_byHand.py <byHand.fzz> <out.fzz>
然后照旧 `finalize_byhand.py <out.fzz> pixel-main-breadboard.fzz`。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, r"F:\git\fritzing-parts-langhua\tools")
import rework_u1_006 as RW                                          # noqa: E402
from rework_u1_006 import Doc                                       # noqa: E402

J3_HOLES = {"connector0": "pin53F", "connector1": "pin52F", "connector2": "pin51F"}
OLD_TXT = "1=5V 2=GND 3=DATA"
NEW_TXT = "1=DATA 2=GND 3=5V"


def main(argv):
    src, out = argv[0], argv[1]
    d = Doc(src)

    # ① J3 必须是转 180° 的那一版（m11 = -1）且脚按新顺序落孔
    j3 = d.inst("J3")
    v = d.bv(j3)
    tr = v.find("geometry").find("transform")
    if tr is None or tr.get("m11") != "-1" or tr.get("m22") != "-1":
        raise SystemExit("✗ J3 没有转 180°（transform=%s）⇒ 停手，先人看"
                         % (None if tr is None else tr.attrib))
    got = {}
    for c in v.find("connectors"):
        for k in c.findall("connects/connect"):
            if k.get("layer") == "breadboardbreadboard":
                got[c.get("connectorId")] = k.get("connectorId")
    if got != J3_HOLES:
        raise SystemExit("✗ J3 的孔声明不是 180° 后的顺序：%s ⇒ 停手" % sorted(got.items()))
    print("① J3 转 180° ✓（connector0→pin53F、connector1→pin52F、connector2→pin51F）")

    # ② 图例 ⑦ 的文字
    n = 0
    for e in d.root.iter("instance"):
        if "BreadboardLogoText" not in (e.get("moduleIdRef") or ""):
            continue
        for p in e.findall("property"):
            if p.get("name") == "logo" and OLD_TXT in (p.get("value") or ""):
                p.set("value", p.get("value").replace(OLD_TXT, NEW_TXT))
                n += 1
    if n != 1:
        raise SystemExit("✗ 图例 ⑦ 的文字替换命中 %d 处（应 1 处）" % n)
    print("② 图例 ⑦：`%s` → `%s` ✓" % (OLD_TXT, NEW_TXT))

    bad = d.qc()
    if bad:
        raise SystemExit("✗ 自检不过：\n  " + "\n  ".join(bad))
    print("③ 自检 `Doc.qc()` 空 ✓")
    d.save(out)
    print("④ 写 %s ✓" % out)


if __name__ == "__main__":
    main(sys.argv[1:])
