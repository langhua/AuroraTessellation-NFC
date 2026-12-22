# -*- coding: utf-8 -*-
r"""按 **列** 平移一只面包板件（`<breadboardView>` 的 `x` ＋ 它脚上那条「插孔」`<connect>`）✓

★ 为什么要它（2026-12-22 换 CH32V006F8P7 时）：
  换件后 `U1.PD5`（`RC`）落到了 col29 那条 bus 上，和 `R3.2`/`R2.1`（`DATA_IN_C`）撞 ⇒
  `bb_route4` 报 `[SHORT] bus 2/9/J carries DATA_IN_C, RC` 并拒绝写文件 ✗
  ⇒ 得把 `R2` / `R3` 挪开几列（**只动面包板视图** ✓，腿间距不变 ✓）。

口径（与 `bb_route4` 一致）：一列 = **9 个草图单位** ✓；孔号 `pin<列><行>` ✓（行字母不变）。
用法：
    py -X utf8 nudge_bb.py <in.fzz> <out.fzz> R2 +1 R3 +2        # 干跑
    … --apply
"""
import os
import re
import sys
import zipfile
import xml.etree.ElementTree as ET

HOLE = re.compile(r"^pin(\d+)([A-Z])$")


def main(argv):
    apply = "--apply" in argv
    argv = [a for a in argv if a != "--apply"]
    if len(argv) < 4 or (len(argv) - 2) % 2 != 0:
        print(__doc__)
        return 2
    src, dst = argv[0], argv[1]
    moves = [(argv[i], int(argv[i + 1])) for i in range(2, len(argv), 2)]

    zin = zipfile.ZipFile(src)
    fz = [n for n in zin.namelist() if n.endswith(".fz")][0]
    root = ET.fromstring(zin.read(fz))
    host = root.find("instances")

    for title, dx in moves:
        hits = [i for i in host if (i.findtext("title") or "").strip() == title]
        if len(hits) != 1:
            raise SystemExit("✗ <%s> 不是唯一（%d）" % (title, len(hits)))
        inst = hits[0]
        bv = inst.find("views/breadboardView")
        geo = bv.find("geometry")
        x = float(geo.get("x") or 0) + 9.0 * dx
        geo.set("x", ("%g" % x))
        n = 0
        for c in bv.find("connectors"):
            cs = c.find("connects")
            if cs is None:
                continue
            for k in cs:
                if k.get("layer") != "breadboardbreadboard":
                    continue
                m = HOLE.match(k.get("connectorId") or "")
                if not m:
                    continue
                k.set("connectorId", "pin%d%s" % (int(m.group(1)) + dx, m.group(2)))
                n += 1
        print("  %s: 面包板 x %+d 列（%+.0f 单位）｜改了 %d 个孔号" % (title, dx, 9.0 * dx, n))

    body = ('<?xml version="1.0" encoding="utf-8"?>\n'
            + ET.tostring(root, encoding="utf-8").decode("utf-8")).encode("utf-8")
    if not apply:
        print("干跑 —— 加 --apply 才写 %s" % dst)
        return 0
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zo:
        for n in zin.namelist():
            zo.writestr(n, body if n == fz else zin.read(n))
    print("wrote %s" % dst)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
