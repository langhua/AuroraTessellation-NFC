# -*- coding: utf-8 -*-
r"""把**用户手改版 109_byHand** 里没吸上孔的那根 `VI+` 线接回去 ⇒ 出 `pixel-breadboard110.fzz`

用法: py -3.13 fix_byhand_viplus.py <in.fzz> <out.fzz>

★ 手改版实测（2026-12-14 15:56 用户存的 `pixel-breadboard109_byHand.fzz`）：
  `bb_probe` 报 `5V_IN` **断成 2 片**：`(2) J1.connector0, J2.connector0 | (1) U2.connector2`
  ⇒ `U2` 的 `VI+` **悬空**，板子没有供电通路 ✗。

★ 查下来不是"没画"，而是"**差一点点没吸上**"（用户其实就是照着接的 ✓）：
  · 用户把 `U2` 挪到 **59/60/61 列并翻转 180°**（丝印变成 `1 3 2`）
    ⇒ `1`=GND→`pin59F` ✓、`3`=VI+→`pin60F` ✓、`2`=VO−→`pin61F` ✓；
    `VO−`→`pin61Y`（Y 轨 5V ✓）、`GND`→`pin59Z`（Z 轨 ✓）**全对** ✓
  · `VI+` 那条粉色折线（7 段）一头已经落在 **`pin36H`**（= `J1.1` 那条 `5V_IN` bus ✓），
    另一头停在 `(522.132, 72.0375)` —— 离 **`pin60I`** 只有 **0.17 单位（0.05 mm）**，
    但 Fritzing 里**没生成 `<connect>`** ⇒ 电学上等于没接 ✗（`pin60I` 与 `pin60F` 同一列 bus ✓）

★ 所以只做**一件事**：把那个端头正式接到 `pin60I` ✓
  **不改用户的走线、不删任何东西、不动别的网** ✓
  （第一版我自作聪明把整条线换成 `y=52` 五段折线 —— 那是**多余**的 ✗：用户的走法本身没错）
"""
import io
import math
import re
import sys
import zipfile

sys.path.insert(0, r'F:\git\fritzing-parts-langhua\tools')
import bb_compare as BC                                          # noqa: E402

C_BOARD = "5785"
TARGET_HOLE = "pin60I"       # 用户那根线停的位置（与 pin60F = VI+ 同一列 bus ✓）
TOL = 0.6                    # 端头离孔多近算"就是它"


def main(argv):
    src, out = argv[0], argv[1]
    zin = zipfile.ZipFile(io.BytesIO(open(src, "rb").read()))
    name = [n for n in zin.namelist() if n.endswith(".fz")][0]
    text = zin.read(name).decode("utf-8")

    boff = BC.board_off(src, quiet=True)
    tx, ty = BC.hole_xy(TARGET_HOLE, boff)
    print("目标孔 %s = (%.3f, %.3f)" % (TARGET_HOLE, tx, ty))

    hit = None
    for m in re.finditer(r'<instance\b[^>]*moduleIdRef="WireModuleID"[^>]*'
                         r'modelIndex="(\d+)".*?</instance>', text, re.S):
        b = m.group(0)
        g = re.search(r'x="([-\d.e]+)" y="([-\d.e]+)" x1="[-\d.e]+" y1="[-\d.e]+" '
                      r'x2="([-\d.e]+)" y2="([-\d.e]+)"', b)
        if not g:
            continue
        x, y, x2, y2 = [float(v) for v in g.groups()]
        for cid, px, py in (("connector0", x, y), ("connector1", x + x2, y + y2)):
            cm = re.search(r'<connector connectorId="%s"[^>]*>(.*?)</connector>' % cid, b, re.S)
            if not cm or 'layer="breadboardbreadboard"' in cm.group(1):
                continue
            d = math.hypot(px - tx, py - ty)
            if d < TOL and (hit is None or d < hit[3]):
                hit = (int(m.group(1)), cid, b, d)
    if not hit:
        raise SystemExit("没找到停在 %s 附近的自由端头 ✗（是不是已经接好了？）" % TARGET_HOLE)

    mi, cid, b, d = hit
    print("端头在 W%d 的 %s 上，离孔 %.3f ✓ ⇒ 接上" % (mi, cid, d))
    new_body = re.sub(r'(<connector connectorId="%s"[^>]*>\s*<geometry[^>]*/>\s*<connects>)'
                      % cid,
                      r'\1\n                                <connect connectorId="%s" '
                      r'modelIndex="%s" layer="breadboardbreadboard"/>' % (TARGET_HOLE, C_BOARD),
                      b, count=1)
    if new_body == b:
        raise SystemExit("接线插入失败 ✗（XML 结构与预期不符）")
    text = text.replace(b, new_body, 1)

    decl = ('<connect connectorId="%s" modelIndex="%d" layer="breadboardWire"/>' % (cid, mi))
    bm = re.search(r'<instance [^>]*moduleIdRef="Breadboard-[^"]*"[^>]*>.*?</instance>', text, re.S)
    blk = bm.group(0)
    nb = blk
    anchor = 'connectorId="%s" layer="breadboardbreadboard"' % TARGET_HOLE
    if anchor in nb:
        j = nb.index("<connects>", nb.index(anchor)) + len("<connects>")
        nb = nb[:j] + decl + nb[j:]
        print("＋孔 %s 声明追加 ✓" % TARGET_HOLE)
    else:
        j = nb.rindex("</connectors>")
        nb = (nb[:j]
              + ('                        <connector connectorId="%s" '
                 'layer="breadboardbreadboard">\n'
                 '                            <geometry x="0" y="0"/>\n'
                 '                            <connects>%s</connects>\n'
                 '                        </connector>\n' % (TARGET_HOLE, decl))
              + nb[j:])
        print("＋孔 %s 声明新建 ✓" % TARGET_HOLE)
    text = text.replace(blk, nb, 1)

    items = [(i, zin.read(i.filename)) for i in zin.infolist()]
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
        for info, data in items:
            if info.filename == name:
                data = text.encode("utf-8")
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zo.writestr(zi, data)
    print("⇒ 写出 %s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

