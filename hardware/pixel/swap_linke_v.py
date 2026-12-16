# -*- coding: utf-8 -*-
r"""把台架图里的 `LINK1` 从**平躺件** `WCH-LinkE` 换成**竖插件** `WCH-LinkE-V` ✓

用法: py -3.13 -u swap_linke_v.py <in.fzz> <out.fzz>
（换完**必须**再跑 `sync_board_holes.py`，把板件里的孔声明对齐 ✓）

**为什么** ✓（2026-12-16 用户定）：
  实物是 2×5 **卧式**排针 ⇒ 插进面包板时板子**竖着**：一排 5 根进孔、另一排 2.54 mm 外
  **落中缝**（那里没孔）。用户实测：丝印面朝自己、USB 朝上 ⇒ 落孔那排**左→右 =
  `5V0 3V3 GND DIO CLK`**。旧件（平躺）画的是 `CLK DIO GND 3V3 5V0` ⇒ **正好左右反** ✗。

| 脚 | 旧件落 | 新件落 |
|---|---|---|
| `connector9` 5V0 | `pin48F` | **`pin44F`** |
| `connector8` 3V3 | `pin47F` | **`pin45F`** |
| `connector7` GND | `pin46F` | `pin46F`（**不动** ✓）|
| `connector6` DIO | `pin45F` | **`pin47F`** |
| `connector5` CLK | `pin44F` | **`pin48F`** |

★ 五颗孔还是**同一批**（col 44…48 / row F）⇒ **别的件一根都不用挪** ✓；
  但电气上 `DIO` 从 col 45 挪到 col 47、`5V0` 从 col 48 挪到 col 44 ⇒ 三处**跟着搬**：
  1. `Wire90016361`（DIO → `R7`）：`pin45J` → **`pin47J`**，几何右端伸到 col 47；
  2. `Wire90016372`（5V0 → Y 轨）：`pin48J` → **`pin44J`**、`pin47Y` → **`pin45Y`**
     （col 44 是轨孔的**空档列** ⇒ 没有 `pin44Y` ✗）；
  3. `D8`（TVS，夹 `SWIO_L` ↔ `GND`）：一条腿从 `pin45I` 挪到 **`pin47I`**
     ⇒ 件整体**右移 1 列 ＋ 转 180°**（`m11=m22=-1`，`TVS-Ada2P` 双向、无极性 ✓）。
  `connector7`（GND = col 46）那根 `pin46J`→`pin46Z` **不用动** ✓。
"""
import os
import re
import sys
import zipfile

LIB = r"F:\git\fritzing-parts-langhua\svg"
TOOLS = os.path.join(os.path.dirname(LIB), "tools")
sys.path.insert(0, TOOLS)
import bb_precheck as BPC                                          # noqa: E402
import part_box as pbox                                            # noqa: E402

MI_LINK = "90016928"
MI_WIRE_DIO = "90016953"
MI_WIRE_5V = "90016976"
MI_D8 = "90021794"
BOARD_MI = "5785"
ROW_Y = {"Z": 9, "Y": 18, "J": 45, "I": 54, "H": 63, "G": 72, "F": 81,
         "E": 108, "D": 117, "C": 126, "B": 135, "A": 144, "X": 171, "W": 180}
CANON_BOARD_XY = (-4.6484, 0.0)

NEW_HOLE = {"connector5": "pin48F", "connector6": "pin47F", "connector7": "pin46F",
            "connector8": "pin45F", "connector9": "pin44F"}


def inst_blk(text, mi):
    m = re.search(r'[ \t]*<instance [^>]*modelIndex="%s".*?</instance>' % mi, text, re.S)
    if not m:
        raise SystemExit("找不到 modelIndex=%s 的实例 ✗" % mi)
    return m


def main(argv):
    src, out = argv[0], argv[1]
    z = zipfile.ZipFile(src)
    items = [(i, z.read(i.filename)) for i in z.infolist()]
    name = [n for n in z.namelist() if n.endswith(".fz")][0]
    text = z.read(name).decode("utf-8")

    if 'moduleIdRef="WCH-LinkE-V"' in text:
        raise SystemExit("这稿已经是竖插版 `WCH-LinkE-V` 了 ✓（不用再换）")

    # 板子偏移：`sketch = 孔的标准坐标 (9*col, ROW_Y) + 偏移`
    bmi = text.index('moduleIdRef="Breadboard-RSR03MB102-ModuleID"')
    bstart = text.rfind("<instance", 0, bmi)
    bgeo = re.search(r'<geometry z="[^"]*" x="([-\d.]+)" y="([-\d.]+)"', text[bstart:bstart + 900])
    OFF = (float(bgeo.group(1)) - CANON_BOARD_XY[0], float(bgeo.group(2)) - CANON_BOARD_XY[1])

    def hole_xy(hid):
        m = re.fullmatch(r"pin(\d+)([A-Z])", hid)
        return (9.0 * int(m.group(1)) + OFF[0], ROW_Y[m.group(2)] + OFF[1])

    # ── ① LINK1 换件 ────────────────────────────────────────────────────────────
    link_fzp = re.search(r'path="([^"]+)"', inst_blk(text, MI_LINK).group(0)).group(1)
    link_fzp = re.sub(r"WCH-LinkE\.fzp$", "WCH-LinkE-V.fzp", link_fzp)
    anc = BPC.anchors(pbox.localize_fzp(link_fzp))
    hx, hy = hole_xy(NEW_HOLE["connector9"])            # 5V0 落 col 44
    gx, gy = hx - anc["connector9"][0], hy - anc["connector9"][1]
    conns = []
    for cid in ("connector5", "connector6", "connector7", "connector8", "connector9"):
        conns.append(
            '                        <connector connectorId="%s" layer="breadboard">\n'
            '                            <geometry x="0" y="0"/>\n'
            '                            <connects>\n'
            '                                <connect connectorId="%s" modelIndex="%s" '
            'layer="breadboardbreadboard"/>\n'
            '                            </connects>\n'
            '                        </connector>' % (cid, NEW_HOLE[cid], BOARD_MI))
    new_link = (
        '        <instance moduleIdRef="WCH-LinkE-V" modelIndex="%s" path="%s">\n'
        '            <title>LINK1</title>\n'
        '            <views>\n'
        '                <breadboardView layer="breadboard">\n'
        '                    <geometry z="2.50446" x="%s" y="%s"/>\n'
        '                    <connectors>\n%s\n'
        '                    </connectors>\n'
        '                </breadboardView>\n'
        '            </views>\n'
        '        </instance>\n'
        % (MI_LINK, link_fzp, num(gx), num(gy), "\n".join(conns)))
    m = inst_blk(text, MI_LINK)
    text = text[:m.start()] + new_link + text[m.end():]

    # ── ② DIO 那根：pin45J → pin47J（右端伸 1 列）──────────────────────────────
    m = inst_blk(text, MI_WIRE_DIO)
    blk = m.group(0)
    x0, y0 = hole_xy("pin42J")
    x1, y1 = hole_xy("pin47J")
    blk = blk.replace('connectorId="pin45J"', 'connectorId="pin47J"')
    blk = re.sub(r'<geometry z="([-\d.]+)" x="[-\d.]+" y="[-\d.]+" x1="0" y1="0" '
                 r'x2="[-\d.]+" y2="[-\d.]+"',
                 lambda mo: '<geometry z="%s" x="%s" y="%s" x1="0" y1="0" x2="%s" y2="%s"'
                 % (mo.group(1), num(x0), num(y0), num(x1 - x0), num(y1 - y0)), blk, count=1)
    text = text[:m.start()] + blk + text[m.end():]

    # ── ③ 5V0 那根：pin48J → pin44J、pin47Y → pin45Y（col 44 没有轨孔 ✗）────────
    m = inst_blk(text, MI_WIRE_5V)
    blk = m.group(0)
    x0, y0 = hole_xy("pin45Y")          # connector0 那一端（原来是 pin47Y）
    x1, y1 = hole_xy("pin44J")          # connector1 那一端（原来是 pin48J）
    blk = blk.replace('connectorId="pin48J"', 'connectorId="pin44J"')
    blk = blk.replace('connectorId="pin47Y"', 'connectorId="pin45Y"')
    blk = re.sub(r'<geometry z="([-\d.]+)" x="[-\d.]+" y="[-\d.]+" x1="0" y1="0" '
                 r'x2="[-\d.]+" y2="[-\d.]+"',
                 lambda mo: '<geometry z="%s" x="%s" y="%s" x1="0" y1="0" x2="%s" y2="%s"'
                 % (mo.group(1), num(x0), num(y0), num(x1 - x0), num(y1 - y0)), blk, count=1)
    text = text[:m.start()] + blk + text[m.end():]

    # ── ④ D8：腿 pin45I → pin47I（整体右移 1 列 ＋ 转 180°）────────────────────
    m = inst_blk(text, MI_D8)
    blk = m.group(0)
    if 'connectorId="pin45I"' not in blk:
        raise SystemExit("D8 的 `pin45I` 找不到 ✗（这稿结构变了？）")
    anc2 = BPC.anchors(pbox.localize_fzp(
        re.search(r'path="([^"]+)"', blk).group(1)))
    tx, ty = hole_xy("pin47I")
    # 转 180°：`pad = geometry + (-1)·anchor`（`m11=m22=-1`、`t=0`）
    d8x, d8y = tx + anc2["connector0"][0], ty + anc2["connector0"][1]
    blk = blk.replace('connectorId="pin45I"', 'connectorId="pin47I"')
    blk = re.sub(r'<geometry z="([-\d.]+)" x="[-\d.]+" y="[-\d.]+"/>',
                 lambda mo: ('<geometry z="%s" x="%s" y="%s">\n'
                             '                        <transform m11="-1" m12="0" m13="0" '
                             'm21="0" m22="-1" m23="0" m31="0" m32="0" m33="1"/>\n'
                             '                    </geometry>'
                             % (mo.group(1), num(d8x), num(d8y))), blk, count=1)
    text = text[:m.start()] + blk + text[m.end():]

    # ── ⑤ 内嵌零件：删旧件那三份、装新件那三份 ────────────────────────────────
    drop = [n for n in z.namelist() if "WCH-LinkE" in n and "WCH-LinkE-V" not in n]
    add = ["part.WCH-LinkE-V.fzp", "svg.breadboard.WCH-LinkE-V_breadboard.svg",
           "svg.icon.WCH-LinkE-V_icon.svg"]
    pdir = os.path.join(LIB, "WCH-LinkE-V")
    missing = [n for n in add if not os.path.isfile(os.path.join(pdir, n))]
    if missing:
        raise SystemExit("库仓缺 %s ⇒ 先跑 `svg\\WCH-LinkE-V\\gen_part.py` ✗" % "、".join(missing))

    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
        for info, data in items:
            if info.filename == name:
                data = text.encode("utf-8")
            elif info.filename in drop:
                continue
            zo.writestr(info, data)
        for n in add:
            with open(os.path.join(pdir, n), "rb") as f:
                zo.writestr(n, f.read())

    print("LINK1 → WCH-LinkE-V（geometry=(%s, %s)，无 transform ✓）" % (num(gx), num(gy)))
    for c in ("connector5", "connector6", "connector7", "connector8", "connector9"):
        print("   %-11s → %s" % (c, NEW_HOLE[c]))
    print("DIO 线 pin45J→pin47J ✓｜5V0 线 pin48J→pin44J、pin47Y→pin45Y ✓｜"
          "D8 腿 pin45I→pin47I（右移 1 列 ＋ 180°）✓")
    print("内嵌零件：删 %s ／ 加 %s" % (drop, add))
    print("⚠ 接着必须跑 `sync_board_holes.py`（板件孔声明）✓")
    print("⇒ 写出 %s" % out)
    return 0


def num(v):
    return ("%.4f" % v).rstrip("0").rstrip(".")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
