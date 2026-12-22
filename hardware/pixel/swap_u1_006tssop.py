# -*- coding: utf-8 -*-
r"""把台架图 116 的 `U1` 从 **`CH32V003F4U6`（QFN20）** 换成 **`CH32V006F8P7`（TSSOP20）** ⇒ 图 117

★ 为什么要换 ✓（2026-12-22 用户）：3 颗节点的芯片到了，用户焊的是 **TSSOP20 的 `CH32V006F8P7`**
  ⇒ 台架图里那 20 个孔要按 **TSSOP20 的脚序**接（和 QFN20 的 `CH32V003F4U6` **不是同一套脚序** ✗）。

★ 两个件在面包板上的**几何完全一样**（转接板 2×10、列距 6 格 ⇒ 逐点一致 ✓）⇒
  只做三件事（**孔位一个都不动** ✓）：
    1. 实例的 `moduleIdRef` / `path` / 属性 → `CH32V006F8P7`；
    2. 实例 `<connectors>` 里：**删掉 `connector20`（EPAD）**（TSSOP20 没有这脚）；
       每个脚的 `<connects>` 里**只留「插孔」那条**（`layer="breadboardbreadboard"` ✓）——
       旧的导线回指一律删掉（导线由 `bb_route4` 重布 ✓，反正脚名全换了）；
    3. 换掉包里那 5 个件文件（`part.X.fzp` ＋ 4 张 svg）；
    4. 实例的 schematic/pcb 视图删掉（脚序变了 ⇒ 旧的原理图/PCB 接线是错的 ✗，别留着骗人）。
  ⇒ 之后 `bb_route4.py … --nets=pixel_bench_nets006.py` 重新布线 ✓（那份网表只删了 `U1.EPAD`）。

★ 孔位怎么还在原处：每只脚的「插孔」那条 `<connect>`（`pin27G` 这种）**跟着脚号走**，不动它 ——
  `connectorJ` 还是落在原来 `connectorJ` 那个孔上（两个件的腿位置逐个相同 ✓）；
  变的只是**这个孔现在叫哪个信号**（TSSOP20 脚序）。
⚠ 引脚**名字**（`PC1` / `PD2` / `PD5` / `PD6` / `PC6` / `PD1` / `VDD` / `VSS`）两个件都有 ⇒ 网表照旧用名字 ✓；
  但**同一个名字落在不同孔** —— 这就是「换件后必须重布线」的原因 ✓。

用法:
    py -X utf8 swap_u1_006tssop.py pixel-breadboard116.fzz _work\bb117_skel.fzz
    （骨架不带导线 ⇒ 接着跑 bb_route4 出 pixel-breadboard117.fzz，见 README §9i）
"""
import copy
import os
import re
import sys
import zipfile
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), "fritzing-parts-langhua")
FZPZ = os.path.join(LIB, "fzpz", "CH32V006F8P7.fzpz")

OLD_MID = "CH32V003F4U6"
NEW_MID = "CH32V006F8P7"

# 走线/导线在 `<connect layer=…>` 里的层名（breadboard 视图）
WIRE_LAYERS = ("breadboardWire", "copper1", "copper0", "schematicTrace")
HOLE_LAYER = "breadboardbreadboard"


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    src, dst = argv
    zin = zipfile.ZipFile(src)
    fzname = [n for n in zin.namelist() if n.endswith(".fz")][0]
    root = ET.fromstring(zin.read(fzname))
    host = root.find("instances")

    u1 = [i for i in host if (i.findtext("title") or "").strip() == "U1"]
    if len(u1) != 1:
        raise SystemExit("✗ `<title>U1</title>` 不是唯一（%d 个）" % len(u1))
    u1 = u1[0]
    if u1.get("moduleIdRef") != OLD_MID:
        raise SystemExit("✗ U1 不是 %s（是 %s）—— 这张图已经换过了？" % (OLD_MID, u1.get("moduleIdRef")))

    u1.set("moduleIdRef", NEW_MID)
    p = u1.get("path") or ""
    u1.set("path", p.replace(OLD_MID + ".fzp", NEW_MID + ".fzp"))
    for pr in u1.findall("property"):
        if pr.get("name") == "part number" and pr.get("value") == OLD_MID:
            pr.set("value", NEW_MID)

    views = u1.find("views")
    for v in list(views):
        if v.tag != "breadboardView":
            views.remove(v)                     # 脚序变了 ⇒ 旧原理图/PCB 接线是错的，别留

    bv = views.find("breadboardView")
    conns = bv.find("connectors")
    dropped = []
    for c in list(conns):
        cid = c.get("connectorId")
        if cid == "connector20":                # EPAD —— TSSOP20 没这只脚
            conns.remove(c)
            dropped.append(cid)
            continue
        cs = c.find("connects")
        if cs is None:
            continue
        for k in list(cs):
            if k.get("layer") != HOLE_LAYER:     # 旧导线回指 ⇒ 删（bb_route4 会重布）
                cs.remove(k)
        if len(cs) == 0:
            cs.text = None

    print("U1 → %s；删掉 %s；每个脚只留插孔那条 ✓" % (NEW_MID, ", ".join(dropped) or "（无）"))

    # ── 件文件：换上 CH32V006F8P7 那 5 个 ──
    zp = zipfile.ZipFile(FZPZ)
    new_files = {os.path.basename(n): zp.read(n) for n in zp.namelist() if not n.endswith("/")}
    old_files = [n for n in zin.namelist()
                 if n.startswith("part." + OLD_MID) or n.startswith("svg.")
                 and ("." + OLD_MID + "_") in n or n.endswith("." + OLD_MID + ".fzp")]

    body = ('<?xml version="1.0" encoding="utf-8"?>\n'
            + ET.tostring(root, encoding="utf-8").decode("utf-8")).encode("utf-8")
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zo:
        for n in zin.namelist():
            if n == fzname:
                zo.writestr(n, body)
            elif n in old_files:
                continue                        # 旧件 5 个文件不留
            else:
                zo.writestr(n, zin.read(n))
        for n, d in sorted(new_files.items()):
            zo.writestr(n, d)
        # ★ 件在 fzz 里的名字就是 `part.X.fzp` / `svg.breadboard.X_breadboard.svg`（fzpz 里同名 ✓）
    print("wrote %s（%d KB）｜删旧件 %d 个文件，加新件 %d 个"
          % (dst, os.path.getsize(dst) // 1024, len(old_files), len(new_files)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
