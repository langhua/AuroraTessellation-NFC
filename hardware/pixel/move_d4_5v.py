# -*- coding: utf-8 -*-
r"""让 `D4`（BAT54）的 **K（pin 3）直接落在 5 V 母线上** —— 5 V 侧不再需要任何跳线

用法: py -3.13 -u move_d4_5v.py <in.fzz> <out.fzz>

**为什么改** ✓（用户 2026-11-27 提 ✓）：上一版 `K` 在 `pin31F`、5 V 靠跳线 `pin31G → pin30G` ✗ ——
虽然 `pin31F`/`pin31G` 在**同一条 5 孔铜片**（`bus31F-J` ✓）上、电气确实通 ✓，
但画出来是一根**没碰到脚**的线 ⇒ 按图接线的人容易插到别条铜片上 ✗
⇒ 改成 **`K` 本身就在 5 V 母线上** ✓：

```
K  pin30G   ⇒ bus30F-J（`R2` 的 5 V 脚就在这条 `pin30I` 上 ✓）⇒ **不需要任何跳线** ✓
NC pin30J   （同一条 bus，空脚 ✓）
A  pin29J   ⇒ bus29F-J（`col29` 上半，全空 ✓）
        └─ 跳线 pin29I → pin27D  ⇒ bus27A-E = **RC** ✓（斜着跨中缝：`col29` 下半被 `R5` 占了 ✗）
```

**要让位的那根线** ✓：`Wire90015707` 现在是 `pin30J ↔ pin30Y`（把 `col30` 上半 bus 连到 **Y 轨 = 5 V** ✓）——
把它的 `30J` 一端挪到 **`pin30F`** ✓（同一条 bus ✓，`pin30J` 就空出来给 `NC`）。

**删掉的两根**：`Wire90018132`（`30E ↔ 27E`，旧的 RC 跳线 ✗ A 已经不在 `30E` 了）
与 `Wire90018133`（`31G ↔ 30G`，旧的 5 V 跳线 ✗ K 现在自己在 5 V 上）。

只动 `breadboardView` ✓；`schematicView` / `pcbView` 的几何一个字不碰 ✗（只换外层连接器号/孔名 ✓）。
"""
import re
import sys
import zipfile

ROW_Y = {"Z": 9.0, "Y": 18.0, "J": 45.0, "I": 54.0, "H": 63.0, "G": 72.0, "F": 81.0,
         "E": 108.0, "D": 117.0, "C": 126.0, "B": 135.0, "A": 144.0,
         "X": 171.0, "W": 180.0}
OX, OY = 9.0, 18.0
BOARD_MI = "5785"

# BAT54 面包板视图里三只焊盘的**局部**中心（sketch 单位 ✓ 与 swap_d4_bat54.py 同一套）
LOCAL = {"connector0": (7.155, 31.5),
         "connector1": (16.155, 31.5),
         "connector2": (16.155, 4.5)}
HOLES = {"connector0": "pin29J", "connector1": "pin30J", "connector2": "pin30Y"}
OLD_HOLES = {"connector0": "pin30E", "connector1": "pin31E", "connector2": "pin31F"}

OLD_WIRES = ["Wire90018132", "Wire90018133"]     # 旧 RC 跳线 / 旧 5 V 跳线
TIE = "Wire90015707"                             # 5 V 联络线：30J ↔ 30Y
# ★ 两头都要挪：`30J` 让给 `NC`、`30Y` 让给 `K`（K 本身就在 Y 轨 = 5 V 上 ✓）
#   新落点 `30F`（同 bus30F-J ✓）↔ `31Y`（同 rail Y ✓）⇒ `bus30F-J` 仍旧挂在 5 V 上 ✓
TIE_MOVE = [("pin30J", "pin30F"), ("pin30Y", "pin31Y")]

NEW = [("pin29I", "pin27D", "#ef6100")]          # A 的 bus → RC（斜线，唯一选择）


def num(v):
    return ("%.6f" % v).rstrip("0").rstrip(".")


def hole_xy(h):
    m = re.fullmatch(r"pin(\d+)([A-Z])", h)
    return (int(m.group(1)) * 9.0 + OX, ROW_Y[m.group(2)] + OY)


def find_instance(text, title):
    for m in re.finditer(r"[ \t]*<instance\b.*?</instance>", text, re.S):
        if "<title>%s</title>" % title in m.group(0):
            return m
    return None


def drop_instance(text, title):
    m = find_instance(text, title)
    if m is None:
        raise SystemExit("找不到实例 %s" % title)
    end = m.end()
    while end < len(text) and text[end] in "\r\n":
        end += 1
    return text[:m.start()] + text[end:]


def board_block(text):
    m = re.search(r'<instance [^>]*moduleIdRef="Breadboard-[^"]*"[^>]*>.*?</instance>',
                  text, re.S)
    if m is None:
        raise SystemExit("找不到板件实例")
    return m


def board_add_hole(bblk, hole, mi, cid):
    anchor = 'connectorId="%s" layer="breadboardbreadboard"' % hole
    newc = '<connect connectorId="%s" modelIndex="%s" layer="breadboardbreadboard"/>' % (cid, mi)
    if anchor in bblk:
        i = bblk.index("<connects>", bblk.index(anchor)) + len("<connects>")
        return bblk[:i] + newc + bblk[i:]
    j = bblk.rindex("</connectors>")
    add = ('            <connector connectorId="%s" layer="breadboardbreadboard">'
           '<geometry x="0" y="0"/><connects>%s</connects></connector>\n        ' % (hole, newc))
    return bblk[:j] + add + bblk[j:]


def board_drop_connect(bblk, hole, mi):
    anchor = 'connectorId="%s" layer="breadboardbreadboard"' % hole
    if anchor not in bblk:
        return bblk
    i = bblk.index(anchor)
    j = bblk.index("</connector>", i) + len("</connector>")
    seg = re.sub(r'<connect connectorId="connector\d+" modelIndex="%s" layer="[^"]*"/>' % mi,
                 "", bblk[i:j])
    bblk = bblk[:i] + seg + bblk[j:]
    return re.sub(r'[ \t]*<connector connectorId="pin\d+[A-Z]" layer="breadboardbreadboard">'
                  r'\s*<geometry[^>]*/>\s*<connects>\s*</connects>\s*</connector>\s*', "", bblk)


def board_rename_hole(bblk, old, new, mi):
    i = bblk.find('connectorId="%s" layer="breadboardbreadboard"' % old)
    if i < 0:
        raise SystemExit("板件里没有孔 %s" % old)
    j = bblk.find("</connector>", i)
    seg = bblk[i:j + 12]
    if 'modelIndex="%s"' % mi not in seg:
        raise SystemExit("孔 %s 上没有 modelIndex=%s" % (old, mi))
    return bblk[:i] + seg.replace('"%s"' % old, '"%s"' % new) + bblk[j + 12:]


def wire_block(mi, a, b, color):
    ax, ay = hole_xy(a)
    bx, by = hole_xy(b)
    return (
        '        <instance moduleIdRef="WireModuleID" modelIndex="%d" '
        'path=":/resources/parts/core/wire.fzp">\n'
        '            <title>Wire%d</title>\n'
        '            <views>\n'
        '                <breadboardView layer="breadboardWire">\n'
        '                    <geometry z="3.50103" x="%s" y="%s" x1="0" y1="0" x2="%s" y2="%s" '
        'wireFlags="64"/>\n'
        '                    <wireExtras mils="22.2222" color="%s" opacity="1" banded="0"/>\n'
        '                    <connectors>\n'
        '                        <connector connectorId="connector0" layer="breadboardWire">\n'
        '                            <geometry x="0" y="0"/>\n'
        '                            <connects><connect connectorId="%s" modelIndex="%s" '
        'layer="breadboardbreadboard"/></connects>\n'
        '                        </connector>\n'
        '                        <connector connectorId="connector1" layer="breadboardWire">\n'
        '                            <geometry x="0" y="0"/>\n'
        '                            <connects><connect connectorId="%s" modelIndex="%s" '
        'layer="breadboardbreadboard"/></connects>\n'
        '                        </connector>\n'
        '                    </connectors>\n'
        '                </breadboardView>\n'
        '            </views>\n'
        '        </instance>\n'
        % (mi, mi, num(ax), num(ay), num(bx - ax), num(by - ay), color, a, BOARD_MI, b, BOARD_MI))


def main(argv):
    src, out = argv[0], argv[1]
    z = zipfile.ZipFile(src)
    items = [(i, z.read(i.filename)) for i in z.infolist()]
    name = [n for n in z.namelist() if n.endswith(".fz")][0]
    text = z.read(name).decode("utf-8")

    if '"pin30G"' in text and '"pin29J"' in text:
        raise SystemExit("看起来已经改过了（pin29J / pin30G 都在）")

    md = find_instance(text, "D4")
    if md is None:
        raise SystemExit("找不到 D4")
    dblk = md.group(0)
    dm = re.search(r'modelIndex="(\d+)"', dblk).group(1)

    # ── ① 删两根旧跳线的孔回指（★ 先删再改孔名 ✗ 否则回指会跟着"搬"过去）──
    bm = board_block(text)
    bblk = bm.group(0)
    nb = bblk
    for title in OLD_WIRES:
        mi = int(title[4:])
        for hole in ("pin30E", "pin27E", "pin31G", "pin30G"):
            nb = board_drop_connect(nb, hole, mi)
    text = text.replace(bblk, nb)
    for title in OLD_WIRES:
        text = drop_instance(text, title)

    # ── ② 5 V 联络线：两头一起挪（30J→30F 让给 NC、30Y→31Y 让给 K）──
    mt = find_instance(text, TIE)
    if mt is None:
        raise SystemExit("找不到 %s" % TIE)
    tblk = mt.group(0)
    nt = tblk
    for old, new in TIE_MOVE:
        if ('"%s"' % old) not in nt:
            raise SystemExit("%s 里没找到 %s" % (TIE, old))
        nt = nt.replace('"%s"' % old, '"%s"' % new)
    text = text.replace(tblk, nt)
    bm = board_block(text)
    bblk = bm.group(0)
    nb = bblk
    for old, new in TIE_MOVE:
        nb = board_rename_hole(nb, old, new, int(TIE[4:]))
    text = text.replace(bblk, nb)

    # ── ③ D4 落点：A@29J / NC@30J / K@30G ──
    px, py = hole_xy(HOLES["connector0"])
    geo = (px - LOCAL["connector0"][0], py - LOCAL["connector0"][1])
    old_geo = re.search(r'<geometry z="[^"]*" x="([^"]+)" y="([^"]+)"/>', dblk)
    if old_geo is None:
        raise SystemExit("D4 的 breadboardView geometry 形状不认识")
    nd = dblk.replace(old_geo.group(0),
                      '<geometry z="2.50475" x="%s" y="%s"/>' % (num(geo[0]), num(geo[1])), 1)
    for cid, old in OLD_HOLES.items():
        nd = nd.replace('connectorId="%s"' % old, 'connectorId="%s"' % HOLES[cid])
    text = text.replace(dblk, nd)

    bm = board_block(text)
    bblk = bm.group(0)
    nb = bblk
    for cid, old in OLD_HOLES.items():
        nb = board_rename_hole(nb, old, HOLES[cid], dm)
    text = text.replace(bblk, nb)

    # ── ④ 加那根斜跳线（A 的 bus → RC）──
    mi0 = max(int(x) for x in re.findall(r'modelIndex="(\d{6,})"', text)) + 1
    add = ""
    for k, (a, b, col) in enumerate(NEW):
        mi = mi0 + k
        add += wire_block(mi, a, b, col)
        bm = board_block(text)
        bblk = bm.group(0)
        nb = board_add_hole(bblk, a, mi, "connector0")
        nb = board_add_hole(nb, b, mi, "connector1")
        text = text.replace(bblk, nb)
    i = text.rindex("</instances>")
    text = text[:i] + add + text[i:]

    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
        for info, data in items:
            if info.filename == name:
                data = text.encode("utf-8")
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.compress_type = info.compress_type
            zi.external_attr = info.external_attr
            zo.writestr(zi, data)

    print("D4 : A %s / NC %s / K %s（K 在 Y 轨 = 5 V 上 ✓ 不需要 5 V 跳线）"
          % (HOLES["connector0"], HOLES["connector1"], HOLES["connector2"]))
    print("%s : %s" % (TIE, " ; ".join("%s->%s" % (a, b) for a, b in TIE_MOVE)))
    print("删旧线 %s；加 %s（modelIndex %d）⇒ 写出 %s"
          % (", ".join(OLD_WIRES), " ".join("%s->%s" % (a, b) for a, b, _ in NEW), mi0, out))
    return 0


sys.exit(main(sys.argv[1:]))
