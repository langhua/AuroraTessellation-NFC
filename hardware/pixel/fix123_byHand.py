# -*- coding: utf-8 -*-
r"""收拢用户手改版 `pixel-breadboard122_byHand.fzz` → 交付件 123 前的三处小修（2027-01-01）

用户手改那版的闸门已经很好（`audit_layout` 23 处 = 转正基线；③ 0；压本体只剩 1 根 `R5`），
只有三处「不修就带病」的地方（**都不动网表**）：

  ① **`C4` 没坐在网格上**：本体从 122 的 `(76.5, 112.5)` 被拖到 `(77.4, 105.3)`
     （上移 7.2 单位 ≈ 2.03 mm，为了腾出 `pin11B` / `pin14B` 给 `Wire90030018` / `Wire90030026`）
     ⇒ 6 只已声明的脚**离孔 0.57 mm**（`bb_precheck ②` 默认 0.6 mm 勉强过、`--tol-mm=0.3` 立刻红 6 条）。
     改法：**x 回 76.5、y 回 103.5**（= 122 的 112.5 − 9，整整上一行）⇒ 6 只脚 Δ=0 ✓。
     ⚠ 该件的第 4 行脚（`connector3` / `connector6`）会落在 y=117 —— 那是 DIP 中缝、**没有孔**，
     所以这 2 只脚**本来就没法插**（用户把 C4 上移一行就注定如此）；电学上无影响：
     `C4.connector7`=COIL_A（`pin11E`）、`C4.connector2`=COIL_B（`pin14E`）两只入网的脚都在 ✓。

  ② **一个空文字件**：`BreadboardLogoText`，`logo=""`、`#0000ff`、在 (411, −122)
     —— 图上不可见，但会一直留在文件里（Fritzing 里能选中、导出 tex 也会带）。

  ③ **3 根 `wireFlags="128"` 的残线**（`Wire90017015` / `90017019` / `90017020`，0 个 `connect`）：
     老导入留下的无主线段，两版图里都有。

用法：
    py -X utf8 fix123_byHand.py <byHand.fzz> <out.fzz>
然后照旧 `finalize_byhand.py <out.fzz> pixel-breadboard123.fzz` 补内嵌件 + 改名。
自检：`Doc.qc()` 空 ＋ 逐条打印改了什么。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, r"F:\git\fritzing-parts-langhua\tools")
import bb_compare as BC                                             # noqa: E402
import rework_u1_006 as RW                                          # noqa: E402
from rework_u1_006 import Doc, fmt                                  # noqa: E402

C4_XY = ("76.5", "103.5")            # = 122 的 (76.5, 112.5) 上移一整行（9 单位）
C4_DECLARED = {                      # 修完应当落在这些孔上（Δ=0）；c3/c6 落在 DIP 中缝、无孔
    "connector0": "pin14C", "connector1": "pin14D", "connector2": "pin14E",
    "connector7": "pin11E", "connector8": "pin11D", "connector9": "pin11C",
}


def main(argv):
    src, out = argv[0], argv[1]
    RW.BOFF = BC.board_off(src)
    d = Doc(src)

    # ── ① C4 回网格 ────────────────────────────────────────────────────
    c4 = d.inst("C4")
    v = d.bv(c4)
    got = {}
    for c in (v.find("connectors") if v.find("connectors") is not None else []):
        for k in c.findall("connects/connect"):
            if k.get("layer") == "breadboardbreadboard":
                got[c.get("connectorId")] = k.get("connectorId")
    if got != C4_DECLARED:
        raise SystemExit("✗ C4 的孔声明和预期不一样：%s" % sorted(got.items()))
    g = v.find("geometry")
    print("① C4：(%s, %s) → (%s, %s)"
          % (g.get("x"), g.get("y"), C4_XY[0], C4_XY[1]))
    g.set("x", fmt(C4_XY[0]))
    g.set("y", fmt(C4_XY[1]))

    # ── ② 删空文字件 ──────────────────────────────────────────────────
    for e in list(d.host):
        logo = None
        for p in e.findall("property"):
            if p.get("name") == "logo":
                logo = p.get("value")
        if logo is not None and logo.strip() == "":
            print("② 删空文字件：%s（modelIndex %s）"
                  % ((e.findtext("title") or "").strip(), e.get("modelIndex")))
            d.host.remove(e)

    # ── ③ 删 0-connect 的 128 残线 ────────────────────────────────────
    for e in list(d.host):
        if e.get("moduleIdRef") != "WireModuleID":
            continue
        v = d.bv(e)
        g = v.find("geometry") if v is not None else None
        if g is None or g.get("wireFlags") != "128":
            continue
        n = sum(len(list(c.findall("connects/connect")))
                for c in (v.find("connectors") if v.find("connectors") is not None else []))
        if n == 0:
            print("③ 删残线：%s（modelIndex %s）(%.2f,%.2f)→(%.2f,%.2f)"
                  % ((e.findtext("title") or "").strip(), e.get("modelIndex"),
                     float(g.get("x")), float(g.get("y")),
                     float(g.get("x")) + float(g.get("x2") or 0),
                     float(g.get("y")) + float(g.get("y2") or 0)))
            d.host.remove(e)

    bad = d.qc()
    print("自检（Doc.qc）：%s" % ("✓ 过" if not bad else "✗ %d 条" % len(bad)))
    for b in bad:
        print("   ", b)
    if bad:
        return 1
    print("实例数：%d" % len(d.host))
    d.save(out)
    print("写出 %s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
