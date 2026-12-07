# -*- coding: utf-8 -*-
r"""`D4` 换成 **`SOT23-Adapter-7510` 转接小板**（7.5×10mm，丝印 `2 3 1`）＋ 把三个脚落到 `29F/30F/31F`

用法: py -3.13 -u swap_d4_to_adapter.py <in.fzz> <out.fzz>

**为什么要换** ✓（用户 2026-11-27 实拍）：用户手上是 **SOT-23 → 2.54mm 转接小板**，不是
"裸 SOT-23 直接插面包板"（后者物理上根本插不进去 ✗，之前图上画的正是那种假图 ✗）。
转接板插进面包板以后：

```
丝印：  2   3   1        ← 三个脚在**同一行**、脚序 2-3-1（不是 1-2-3 ✗）
        ○   ○   ○
```
⇒ 电气身份（装 `BAT54S`）：pad1 = `A1`（→ `RC`）、pad2 = `K2`（悬空）、pad3 = 中点（→ `5V`）✓
   与 `BAT54S_SOT23_1` 的连接器编号**完全一致**（0/1/2）⇒ `EXPECT` 一个都不用改 ✓。

**落点**（在 5V 那条 `bus30F-J` 里挑，见 `data-acquisition.md` §10.17 的搜索口径 ✓）：

| 脚 | 孔 | 铜片 | 用途 |
|---|---|---|---|
| `connector1` = pad **2**（`K2`）| `pin29F` | `bus29F-J`（空 ✓）| **悬空** ✓（绝不能碰 GND ✗）|
| `connector2` = pad **3**（中点）| `pin30F` | `bus30F-J` = **5 V** ✓ | **5 V 侧零跳线** ✓（联络线 `30J↔30Y` 不动 ✓）|
| `connector0` = pad **1**（`A1`）| `pin31F` | `bus31F-J`（空 ✓）| 跳线回 `col27` 的 `RC` ✓ |

★ 板体（10mm）从 `F` 行往**下**挂、盖住中缝 —— 上方 `G/H/I/J` 那一侧要留给 `R2`（`pin30I`）✗，
  往下挂正好不压任何零件 ✓（唯一被"压"的是 `R5` 让位后本来就要空出来的 `29E/30E` ✓）。
★ 三只脚的孔是**同一行相邻三列**（`29F/30F/31F`），跟"裸 SOT-23 跨中缝"那种 27 单位的
  三角完全不同 ✗ —— 这正是转接板的意义 ✓。
"""
import re
import sys
import zipfile

PART_ID = "SOT23-Adapter-7510"
FZP_PATH = "C:/Users/huaru/Documents/Fritzing/parts/user/%s.fzp" % PART_ID

# 面包板视图里三只脚的 svg 坐标（单位 = 0.001 in）；1 svg 单位 = 0.09 单位/sketch（1 in = 90 ✓）
PAD_SVG = {"connector0": (247.6378, 50.0),     # 右 = pad 1
           "connector1": (47.6378, 50.0),      # 左 = pad 2
           "connector2": (147.6378, 50.0)}     # 中 = pad 3
HOLES = {"connector0": "pin31F", "connector1": "pin29F", "connector2": "pin30F"}
RX = RY = 9.0                                   # 1 列 / 1 行 = 9 单位 = 2.54 mm ✓
ROW_Y = {"Z": 9, "Y": 18, "J": 45, "I": 54, "H": 63, "G": 72, "F": 81,
         "E": 108, "D": 117, "C": 126, "B": 135, "A": 144, "X": 171, "W": 180}
S2S = 0.09                                      # svg 单位 → sketch 单位
W_RC = "90018122"                               # RC 跳线：pin29D ↔ pin27D → 改成 pin31G ↔ pin27A
RC_NEW = ("pin31G", "pin27A")


def num(v):
    return ("%.6f" % v).rstrip("0").rstrip(".")


def hole_xy(hole):
    m = re.search(r"pin(\d+)([A-Z])$", hole)
    return RX * int(m.group(1)) + RX, ROW_Y[m.group(2)] + 18.0


def instance(text, needle):
    for m in re.finditer(r"[ \t]*<instance\b.*?</instance>", text, re.S):
        if needle in m.group(0):
            return m
    raise SystemExit("找不到 %s" % needle)


def board_block(text):
    m = re.search(r'<instance [^>]*moduleIdRef="Breadboard-[^"]*"[^>]*>.*?</instance>', text, re.S)
    if m is None:
        raise SystemExit("找不到板件实例")
    return m


def rename_holes(block, mapping):
    return re.sub(r'connectorId="(pin\d+[A-Z])"',
                  lambda m: 'connectorId="%s"' % mapping.get(m.group(1), m.group(1)), block)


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


def board_drop_hole(bblk, hole, mi):
    anchor = 'connectorId="%s" layer="breadboardbreadboard"' % hole
    if anchor not in bblk:
        return bblk
    i = bblk.index(anchor)
    j = bblk.index("</connector>", i) + len("</connector>")
    seg = re.sub(r'<connect connectorId="connector\d+" modelIndex="%s" layer="[^"]*"/>' % mi, "",
                 bblk[i:j])
    return bblk[:i] + seg + bblk[j:]


def main(argv):
    src, out = argv[0], argv[1]
    z = zipfile.ZipFile(src)
    items = [(i, z.read(i.filename)) for i in z.infolist()]
    name = [n for n in z.namelist() if n.endswith(".fz")][0]
    text = z.read(name).decode("utf-8")

    blk = instance(text, "<title>D4</title>").group(0)
    dmi = re.search(r'modelIndex="(\d+)"', blk).group(1)
    old_holes = {"connector0": re.search(r'connectorId="(pin\d+[A-Z])" modelIndex="5785"',
                                         blk.split('connectorId="connector2"')[0]).group(1)}

    # ① 身份：moduleIdRef / path / properties
    nb = re.sub(r'moduleIdRef="[^"]*"', 'moduleIdRef="%s"' % PART_ID, blk, count=1)
    nb = re.sub(r'path="[^"]*"', 'path="%s"' % FZP_PATH, nb, count=1)
    nb = nb.replace(' flippedSMD="true"', "")          # 转接板是过孔件 ⇒ 去掉 SMD 翻转旗标 ✓
    nb = re.sub(r'<property name="family" value="[^"]*"/>',
                '<property name="family" value="breakout board"/>', nb)
    nb = re.sub(r'<property name="type" value="[^"]*"/>', "", nb)
    nb = re.sub(r'<property name="part number" value="[^"]*"/>',
                '<property name="part number" value="%s"/>' % PART_ID, nb)
    nb = re.sub(r'<property name="package" value="[^"]*"/>',
                '<property name="package" value="THT 3-pin (2.54mm)"/>', nb)

    # ② 面包板 geometry：让 pad3（connector2）落在 HOLES["connector2"]
    hx, hy = hole_xy(HOLES["connector2"])
    px, py = PAD_SVG["connector2"]
    gx, gy = hx - px * S2S, hy - py * S2S
    old_geo = re.search(r'<breadboardView[^>]*>\s*<geometry [^/]*/>', nb, re.S).group(0)
    new_geo = re.sub(r'<geometry ([^/]*)/>',
                     '<geometry z="%s" x="%s" y="%s"/>' % (
                         re.search(r'z="([^"]*)"', old_geo).group(1), num(gx), num(gy)),
                     old_geo, count=1)
    nb = nb.replace(old_geo, new_geo)

    # ③ 孔名：旧 → 新（同时改，避免互踩）
    mapping = {}
    for cid, new in HOLES.items():
        m = re.search(r'<connector connectorId="%s".*?connectorId="(pin\d+[A-Z])" modelIndex="5785"'
                      % cid, nb, re.S)
        if m is None:
            raise SystemExit("D4 的 %s 没找到孔" % cid)
        mapping[m.group(1)] = new
    nb = rename_holes(nb, mapping)
    text = text.replace(blk, nb)

    # ④ 板件：旧孔摘掉、新孔声明上
    bblk = board_block(text).group(0)
    b2 = board_block(text).group(0)
    for old in mapping:
        b2 = board_drop_hole(b2, old, dmi)
    for cid, new in HOLES.items():
        b2 = board_add_hole(b2, new, dmi, cid)
    text = text.replace(bblk, b2)

    # ⑤ RC 跳线：pin29D ↔ pin27D → pin31G ↔ pin27A（A1 在 31F，经 bus31F-J 过来 ✓）
    #   ★ 落 **`pin27A`**（用户 2026-12-08 定 ✓）：与 `pin27D` 同一块铜片 `bus27A-E` ✓（`PD6` 在 `C`）
    #     ⇒ 电气一样，但孔在最外侧、不跟 `pin27D` 那一片挤在一起 ✓
    wblk = instance(text, "<title>Wire%s</title>" % W_RC).group(0)
    wb = rename_holes(wblk, {"pin29D": RC_NEW[0], "pin27D": RC_NEW[1]})
    g = re.search(r'<geometry ([^/]*)/>', wb).group(1)
    attrs = dict(re.findall(r'(\w+)="([^"]*)"', g))
    ax, ay = hole_xy(RC_NEW[0])
    bx, by = hole_xy(RC_NEW[1])
    attrs["x"], attrs["y"] = num(ax), num(ay)
    attrs["x2"], attrs["y2"] = num(bx - ax), num(by - ay)
    order = [k for k in ("z", "x", "y", "x1", "y1", "x2", "y2", "wireFlags") if k in attrs]
    order += [k for k in attrs if k not in order]
    wb = wb.replace(g, " ".join('%s="%s"' % (k, attrs[k]) for k in order))
    text = text.replace(wblk, wb)

    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
        for info, data in items:
            if info.filename == name:
                data = text.encode("utf-8")
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.compress_type = info.compress_type
            zi.external_attr = info.external_attr
            zo.writestr(zi, data)

    print("D4 -> %s：pad1(A1)=%s / pad2(K2)=%s / pad3(中点)=%s"
          % (PART_ID, HOLES["connector0"], HOLES["connector1"], HOLES["connector2"]))
    print("面包板 geometry: x=%s y=%s（板体往下挂到中缝）" % (num(gx), num(gy)))
    print("RC 跳线 Wire%s: %s ↔ %s" % (W_RC, RC_NEW[0], RC_NEW[1]))
    print("⇒ 写出 %s" % out)
    return 0


sys.exit(main(sys.argv[1:]))
