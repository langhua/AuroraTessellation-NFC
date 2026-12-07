# -*- coding: utf-8 -*-
r"""把 **`nanoDLA`**（8ch 逻辑分析仪）画进台架图，并按 §D2 接两根线

用法: py -3.13 -u add_nanodla.py <in.fzz> <out.fzz>

**为什么加** ✓（用户 2026-12-08）：台架从 Phase D 起要靠它抓 `PC6` 的 WS2812 遥测 ✓，
但图上一直只有 `WCH-LinkE`、没有逻辑分析仪 ✗ ⇒ 图和实台不一致 ✗。

**落点**（都落在板子右端 `col47` 之后的大片空区 ✓）

```
    pin49F  pin50F  pin51F  pin52F  pin53F      ← 上排：插进面包板
     CH0     CH2     CH4     CH6    GND
      ○       ○       ○       ○      ○
      ○       ○       ○       ○      ○          ← 下排：悬在中缝里（实物就是这样 ✓）
     CH1     CH3     CH5     CH7    GND
```

两根线（`bench-instruments.md` §D2）：

| 从 | 到 | 为什么 |
|---|---|---|
| `pin49J`（= `CH0` 那条 `bus49F-J` 上的另一个孔 ✓）| `pin20B`（= `LED_DIN` 那条 `bus20A-E` ✓，`R5` 在 `pin20A`、`PC6` 在 `pin20C`）| `CH0` 量 `PC6` 的 LED 数据线 ✓ |
| `pin53J`（= `GND` 那条 `bus53F-J` ✓）| `pin53Z`（**Z 轨 = GND** ✓）| 共地 ✓ |

★ 为什么不直接接在 `CH0` 的孔上：一个孔只能有一只脚（闸门 ④）⇒ 用**同一块铜片上的邻孔** ✓
  （`WCH-LinkE` 的 `DIO` 也是这么接的 ✓ —— `pin42F` ← `col42` 上半 bus ← `pin22A` ✓）。
★ 体只往下盖中缝，`G`~`J` 行露在外面 ⇒ 两根跳线看得见 ✓。
"""
import re
import sys
import zipfile

PART_ID = "nanoDLA"
FZP_PATH = "C:/Users/huaru/Documents/Fritzing/parts/user/nanoDLA.fzp"
TITLE = "LA0"

# CH0 的焊盘中心用**闸门自己的实现**算（`bb_precheck.anchors`，与 Fritzing 的
# `calcTerminalPoint` 同口径 ✓）—— ✗ 别手算 svg 偏移 ✗（画布一改就错 ✓）
sys.path.insert(0, r"F:\git\fritzing-parts-langhua\tools")
import bb_precheck as BPC                                          # noqa: E402

# 上排 5 只脚（丝印顺序）与它们的落孔
TOP = [("connector0", "CH0", "pin49F"), ("connector1", "CH2", "pin50F"),
       ("connector2", "CH4", "pin51F"), ("connector3", "CH6", "pin52F"),
       ("connector4", "GND", "pin53F")]
# 下排 5 只脚：**悬空**（中缝里没有孔 ✓），所以不声明孔、也不接线 ✓
BOT = ["connector5", "connector6", "connector7", "connector8", "connector9"]

WIRES = [("pin49J", "pin20B", "#25cc35"),      # CH0 → LED_DIN（官方色 green ✓）
         ("pin53J", "pin53Z", "#404040")]      # GND → Z 轨（官方色 black ✓）
# ★ 为什么从 **`J` 行**出（不是紧挨着焊盘的 `G` 行）✓：`J` 行在板体**上面**、看得见 ✓，
#   `G` 行会被 `nanoDLA` 的板体盖住 ⇒ 线头看起来"插进零件里"✗（用户一眼就能看出不对 ✓）。
# ★ 为什么落在 **`pin20B`**（用户 2026-12-08 定 ✓）：与 `pin20A`（`R5` 的腿）同一块铜片
#   `bus20A-E` ✓ ⇒ 电气完全一样，但孔在 `A` 与 `C`（`U1.PC6`）**之间**、走线更顺 ✓
#   （原来落 `pin20E`，贴着下半区的 `E` 行、容易和别的线挤在一起 ✗）。

ROW_Y = {"Z": 9, "Y": 18, "J": 45, "I": 54, "H": 63, "G": 72, "F": 81,
         "E": 108, "D": 117, "C": 126, "B": 135, "A": 144, "X": 171, "W": 180}
BOARD_MI = "5785"


def num(v):
    return ("%.6f" % v).rstrip("0").rstrip(".")


def hole_xy(hole):
    m = re.search(r"pin(\d+)([A-Z])$", hole)
    return 9.0 * int(m.group(1)) + 9.0, float(ROW_Y[m.group(2)] + 18)


def board_block(text):
    m = re.search(r'<instance [^>]*moduleIdRef="Breadboard-[^"]*"[^>]*>.*?</instance>', text, re.S)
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


def instance_xml(mi, gx, gy):
    conns = []
    for cid, name, hole in TOP:
        conns.append(
            '                        <connector connectorId="%s" layer="breadboard">\n'
            '                            <geometry x="0" y="0"/>\n'
            '                            <connects>\n'
            '                                <connect connectorId="%s" modelIndex="%s" '
            'layer="breadboardbreadboard"/>\n'
            '                            </connects>\n'
            '                        </connector>\n' % (cid, hole, BOARD_MI))
    for cid in BOT:                 # 悬空脚：在这个视图里存在、但没有任何连接 ✓
        conns.append(
            '                        <connector connectorId="%s" layer="breadboard">\n'
            '                            <geometry x="0" y="0"/>\n'
            '                            <connects>\n'
            '                            </connects>\n'
            '                        </connector>\n' % cid)
    return (
        '        <instance moduleIdRef="%s" modelIndex="%d" path="%s">\n'
        '            <property name="family" value="Logic Analyzer"/>\n'
        '            <property name="package" value="USB dongle, 2x5 2.54mm header"/>\n'
        '            <property name="part number" value="nanoDLA"/>\n'
        '            <title>%s</title>\n'
        '            <views>\n'
        '                <breadboardView layer="breadboard">\n'
        '                    <geometry z="2.6" x="%s" y="%s"/>\n'
        '                    <connectors>\n'
        '%s'
        '                    </connectors>\n'
        '                </breadboardView>\n'
        '            </views>\n'
        '        </instance>\n'
        % (PART_ID, mi, FZP_PATH, TITLE, num(gx), num(gy), "".join(conns)))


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

    if 'moduleIdRef="%s"' % PART_ID in text:
        raise SystemExit("图里已经有 %s 了" % PART_ID)

    mi0 = max(int(x) for x in re.findall(r'modelIndex="(\d{6,})"', text)) + 1
    hole = dict((cid, h) for cid, _n, h in TOP)

    # ① 几何：connector0（CH0）落在 pin49F —— 焊盘中心用 `anchors()` 现算 ✓
    hx, hy = hole_xy(hole["connector0"])
    anc = BPC.anchors(FZP_PATH)["connector0"]
    gx, gy = hx - anc[0], hy - anc[1]

    # ② 板件：5 个孔都要声明"里面接了 LA" ✓
    bblk = board_block(text).group(0)
    nb = bblk
    for cid, _n, h in TOP:
        nb = board_add_hole(nb, h, mi0, cid)

    # ③ 两根跳线
    add = instance_xml(mi0, gx, gy)
    for k, (a, b, col) in enumerate(WIRES):
        wmi = mi0 + 1 + k
        add += wire_block(wmi, a, b, col)
        nb = board_add_hole(nb, a, wmi, "connector0")
        nb = board_add_hole(nb, b, wmi, "connector1")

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

    print("LA0 : modelIndex=%d  geometry=(%s, %s)" % (mi0, num(gx), num(gy)))
    print("     " + " / ".join("%s=%s" % (n, h) for _c, n, h in TOP))
    for a, b, _c in WIRES:
        print("     跳线 %s ↔ %s" % (a, b))
    print("⇒ 写出 %s" % out)
    return 0


sys.exit(main(sys.argv[1:]))
