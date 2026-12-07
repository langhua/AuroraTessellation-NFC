# -*- coding: utf-8 -*-
r"""把 `Wire90015711`（线圈内圈 → `pin12G` 那根 `#8c3b00` 线）的**起点**从线圈焊盘改到 `pin6G`

用法: py -3.13 -u move_coil_wire_end.py <in.fzz> <out.fzz>

**改前**（斜线 ✓）：起点落在**线圈焊盘**上 `(63, 99)` = `pin6F` 那一格，终点 `(117.0011, 90)` = `pin12G`
⇒ 画出来从 `F` 行斜到 `G` 行 ✓，而且按 §5b-8「一个脚只能插孔或接线，二选一」，
`pin6F` 上**同时**有线圈的腿和这根线 ⚠。

**改后**（横线 ✓）：起点改到 `pin6G` `(63, 90)`，终点不动 ⇒ 整根线**沿 `G` 行水平走** ✓；
线改插 `pin6G` 这颗**空孔**，线圈的腿仍插 `pin6F` ⇒ 一个孔一只脚 ✓。

**电气等价** ✓：`pin6F` 和 `pin6G` 同属 `bus6F-J` ⇒ 还是同一张网 `COIL_A` ✓（`bb_probe` 判）。
"""
import re
import sys
import zipfile

WIRE = "Wire90015711"
BOARD_MI = "5785"                          # breadboard2 的 modelIndex
HOLE = "pin6G"
NEW_Y = 90.0                               # `pin6G` 的 y


def num(v):
    return ("%.6f" % v).rstrip("0").rstrip(".")


def blocks(text, pred):
    return [m for m in re.finditer(r"[ \t]*<instance\b.*?</instance>", text, re.S) if pred(m.group(0))]


def main(argv):
    src, out = argv[0], argv[1]
    z = zipfile.ZipFile(src)
    items = [(i, z.read(i.filename)) for i in z.infolist()]
    name = [n for n in z.namelist() if n.endswith(".fz")][0]
    text = z.read(name).decode("utf-8")

    # ① 线：起点上移一行、终点不动 ⇒ y2 跟着改，x2 不变 ✓
    w = blocks(text, lambda s: "<title>%s</title>" % WIRE in s)[0].group(0)
    if 'connectorId="%s"' % HOLE in w:
        raise SystemExit("这根线好像已经改过了（已经是 %s）" % HOLE)
    g = re.search(r'<geometry (?=[^>]*wireFlags)[^>]*/>', w).group(0)
    old_y = float(re.search(r'\by="([-\d.]+)"', g).group(1))
    old_y2 = float(re.search(r'\by2="([-\d.]+)"', g).group(1))
    ng = re.sub(r'\by="[-\d.]+"', 'y="%s"' % num(NEW_Y), g, count=1)
    ng = re.sub(r'\by2="[-\d.]+"', 'y2="%s"' % num(old_y + old_y2 - NEW_Y), ng, count=1)
    nw = w.replace(g, ng, 1)

    # ② 线：起点从「线圈的焊盘」改成「`pin6G` 这颗孔」
    old_c = ('<connect connectorId="connector0" modelIndex="86333565" layer="breadboard"/>')
    assert old_c in nw, "没找到线起点那条 connect"
    nw = nw.replace(old_c, '<connect connectorId="%s" modelIndex="%s" layer="breadboardbreadboard"/>'
                    % (HOLE, BOARD_MI), 1)
    text = text.replace(w, nw, 1)

    # ③ 板件：`pin6G` 这颗孔登记上这根线（空孔没有 `<connector>` 块 ⇒ 新建一个 ✓，放在 `pin6F` 后面 ✓）
    b = [m for m in re.finditer(r'<instance [^>]*moduleIdRef="Breadboard-[^"]*"[^>]*>.*?</instance>', text, re.S)][0]
    bblk = b.group(0)
    if '<connector connectorId="%s"' % HOLE in bblk:
        raise SystemExit("板件里已经有 %s 了 ✗" % HOLE)
    anchor = re.search(r'[ \t]*<connector connectorId="pin6F".*?</connector>', bblk, re.S)
    assert anchor, "板件里没有 pin6F 块，插不进去"
    ind = re.match(r"[ \t]*", anchor.group(0)).group(0)
    new_hole = (
        '\n%s<connector connectorId="%s" layer="breadboardbreadboard">'
        '\n%s    <geometry x="0" y="0"/>'
        '\n%s    <connects>'
        '\n%s        <connect connectorId="connector0" modelIndex="%s" layer="breadboardWire"/>'
        '\n%s    </connects>'
        '\n%s</connector>' % (ind, HOLE, ind, ind, ind, "90015711", ind, ind))
    nb = bblk.replace(anchor.group(0), anchor.group(0) + new_hole, 1)
    text = text.replace(bblk, nb, 1)

    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
        for info, data in items:
            if info.filename == name:
                data = text.encode("utf-8")
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.compress_type = info.compress_type
            zi.external_attr = info.external_attr
            zo.writestr(zi, data)

    print("%s 起点 (63, %s) → (63, %s) = %s ✓（终点 (117.0011, 90) = pin12G 不动 ✓）"
          % (WIRE, num(old_y), num(NEW_Y), HOLE))
    print("     y2 %s → %s（线改成沿 G 行水平走 ✓）" % (num(old_y2), num(old_y + old_y2 - NEW_Y)))
    print("     connect：线圈焊盘 → 空孔 %s（bus6F-J 同网 ✓ COIL_A 不变 ✓）" % HOLE)
    print("⇒ 写出 %s" % out)
    return 0


sys.exit(main(sys.argv[1:]))
