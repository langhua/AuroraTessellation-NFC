# -*- coding: utf-8 -*-
r"""把台架图的 `D4`（SOD-323 / 1N5819）换成 **BAT54**（SOT-23 单肖特基，丝印 KL1）

用法: py -3.13 -u swap_d4_bat54.py <in.fzz> <out.fzz>

**为什么换** ✗：`data-acquisition.md` §10.11 实测 `1N5819` 反向漏电 10–100 µA，
`C1=100 nF` 挡不住 ⇒ 节点被抬 0.3–3 V ✗；`bench-instruments.md` §A4/§9.2 的结论是
**换成低漏电 `BAT54`/`BAT85`** ✓。用户手上的 BAT54 是 **SOT-23 / 丝印 KL1**
⇒ 库仓新件 `BAT54`（`svg/BAT54/`，1=A、2=n.c.、3=K ✓）。

**引脚映射（本脚本做的那一列替换）**：

| 旧的 `D4`（SOD-323）| 新的 `BAT54` | 说明 |
|---|---|---|
| `connector1` = 阳极 | **`connector0` = A（pin1）** | 接 `RC` |
| `connector0` = 阴极 | **`connector2` = K（pin3）** | 接 `5V` |
| —（不存在）| `connector1` = NC（pin2）| 空脚，落到空 bus ✓ |

**面包板落点**（SOT-23 在面包板上是"1 列 × 3 行"的三角，和 SOD-323 的"4 列直排"不同 ✗）：

```
col30 下半 bus ← A   pin30E     （空 ✓）    → 跳线 pin30E → pin27E（col27 下半 = RC ✓）
col31 下半 bus ← NC  pin31E     （空 ✓，不接任何东西）
col31 上半 bus ← K   pin31F     （空 ✓）    → 跳线 pin31G → pin30G（col30 上半 = 5V ✓）
```

★ 为什么 A 不直接插 `col27`（`RC` 就在那儿 ✓）：`A` 与 `NC` 相隔 1 列、`NC` 必然落到
  相邻那一列；`col26`/`col28` 的下半 bus 都已被占（`U1.connector18` / `R4` + 跳线 ✗）
  ⇒ 把 `NC` 塞进别人的 bus 是**脏**做法 ✗ ⇒ 整只挪到空列、`A` 用一根跳线接回 `RC` ✓。
★ 两根跳线都走**行方向**、且都在元件本体之外 ✓（本体绿载板只盖 `col30`–`col31` 的 `E`/`F` 两行，
  `pin27E` 与 `pin31G`/`pin30G` 都在外面 ✓）。

**只动 `breadboardView` 的落孔** ✓；`schematicView` / `pcbView` 的**几何一律不动** ✓
（只按上面那张表把连接器号挪一下 ✓）—— 与 `move_d4.py` 同一套做法 ✓。
"""
import re
import sys
import zipfile

ROW_Y = {"Z": 9.0, "Y": 18.0, "J": 45.0, "I": 54.0, "H": 63.0, "G": 72.0, "F": 81.0,
         "E": 108.0, "D": 117.0, "C": 126.0, "B": 135.0, "A": 144.0,
         "X": 171.0, "W": 180.0}
OX, OY = 9.0, 18.0
BOARD_MI = "5785"
D4_MI = 90015689

BAT54_MI = "BAT54_SOT23_1"
BAT54_PATH = ("C:/Users/huaru/Documents/Fritzing/parts/user/"
              "BAT54_SOT23_1.fzp")

# 新落点： (连接器, 孔)
HOLES = {"connector0": "pin30E",     # A
         "connector1": "pin31E",     # NC
         "connector2": "pin31F"}     # K

# BAT54 面包板视图里三只焊盘的**局部**中心（sketch 单位）
#   svg: width 0.259in / viewBox 259 ⇒ 1 单位 = 0.09 sketch 单位 ✓
#   焊盘 = translate(63.535,334.05) 处的 31.93×31.9 rect ⇒ 中心 (79.5, 350.0) → (7.155, 31.5)
LOCAL = {"connector0": (7.155, 31.5),
         "connector1": (16.155, 31.5),
         "connector2": (16.155, 4.5)}

# 旧线：pin31E → pin30G 的那根 5 V 跳线（D4 换走以后要删）
OLD_WIRE = "Wire90018132"

# 新跳线： (起点, 终点, 颜色)
#   RC = 橙 #ef6100、5 V = 红 #cc1414（`pixel_nets.py` 官方配色 ✓）
NEW = [("pin30E", "pin27E", "#ef6100"),      # A → col27 下半（RC）
       ("pin31G", "pin30G", "#cc1414")]      # K 的 bus → col30 上半（5 V）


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


def board_add_hole(bblk, hole, mi, cid, layer="breadboardbreadboard"):
    anchor = 'connectorId="%s" layer="breadboardbreadboard"' % hole
    newc = '<connect connectorId="%s" modelIndex="%s" layer="%s"/>' % (cid, mi, layer)
    if anchor in bblk:
        i = bblk.index("<connects>", bblk.index(anchor)) + len("<connects>")
        return bblk[:i] + newc + bblk[i:]
    j = bblk.rindex("</connectors>")
    add = ('            <connector connectorId="%s" layer="breadboardbreadboard">'
           '<geometry x="0" y="0"/><connects>%s</connects></connector>\n        '
           % (hole, newc))
    return bblk[:j] + add + bblk[j:]


def board_drop_connect(bblk, hole, mi):
    """删掉"某孔里接的某实例"这一条 connect；孔条目空了就整块收掉 ✓"""
    anchor = 'connectorId="%s" layer="breadboardbreadboard"' % hole
    if anchor not in bblk:
        return bblk
    i = bblk.index(anchor)
    j = bblk.index("</connector>", i) + len("</connector>")
    seg = bblk[i:j]
    seg = re.sub(r'<connect connectorId="connector\d+" modelIndex="%s" layer="[^"]*"/>' % mi,
                 "", seg)
    bblk = bblk[:i] + seg + bblk[j:]
    # 只剩空 <connects/> 的孔：整条 connector 收掉 ✓
    return re.sub(r'[ \t]*<connector connectorId="pin\d+[A-Z]" layer="breadboardbreadboard">'
                  r'\s*<geometry[^>]*/>\s*<connects>\s*</connects>\s*</connector>\s*', "", bblk)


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


def remap_outer_connectors(block, layer):
    """把视图块里**外层** `<connector connectorId=...>` 的编号按 0→2、1→0 改 ✓

    ★ 只改外层那一层 ✗ —— 内层 `<connect connectorId="…" modelIndex="<wire>"/>` 的
      `connectorId` 指的是**导线自己**的连接器，改了就断线 ✗。
    """
    for old, ph in (("connector1", "@@A@@"), ("connector0", "connector2")):
        block = block.replace('<connector connectorId="%s" layer="%s">' % (old, layer),
                              '<connector connectorId="%s" layer="%s">' % (ph, layer))
    block = block.replace('<connector connectorId="@@A@@" layer="%s">' % layer,
                          '<connector connectorId="connector0" layer="%s">' % layer)
    # 空脚 NC：补一条**没有连接**的连接器（否则 Fritzing 会说这只脚在这个视图里不存在 ✗）
    stub = ('\n                        <connector connectorId="connector1" layer="%s">\n'
            '                            <geometry x="0" y="0"/>\n'
            '                            <connects>\n'
            '                            </connects>\n'
            '                        </connector>' % layer)
    j = block.rindex("</connectors>")
    return block[:j] + stub + "\n                    " + block[j:]


def d4_block(orig, new_geo, mapping):
    """新的 D4 实例（BAT54）

    · `breadboardView`：**重新生成**（落点/连接器号都变了 ✓）
    · `schematicView` / `pcbView`：**几何一个字不动** ✗，只把外层连接器号按 0→2、1→0 挪 ✓
      ＋ 补一条空的 `connector1`（NC）✓
    · `modelIndex` 沿用旧的 ✓ —— 否则上百条线要重指 ✗
    """
    def conn(cid, wires, board_hole):
        s = ('                        <connector connectorId="%s" layer="breadboard">\n'
             '                            <geometry x="%s" y="%s"/>\n'
             % (cid, num(LOCAL[cid][0]), num(LOCAL[cid][1])))
        s += '                            <connects>\n'
        s += ('                                <connect connectorId="%s" modelIndex="%s" '
              'layer="breadboardbreadboard"/>\n' % (board_hole, BOARD_MI))
        for w in wires:
            s += ('                                <connect connectorId="%s" modelIndex="%s" '
                  'layer="breadboardWire"/>\n' % (w[0], w[1]))
        s += '                            </connects>\n'
        s += '                        </connector>\n'
        return s

    s = ('        <instance moduleIdRef="%s" modelIndex="%d" path="%s">\n'
         % (BAT54_MI, D4_MI, BAT54_PATH))
    s += '            <property name="family" value="Diode"/>\n'
    s += '            <property name="type" value="Schottky"/>\n'
    s += '            <property name="part number" value="BAT54"/>\n'
    s += '            <property name="package" value="SOT23-3"/>\n'
    s += '            <title>D4</title>\n'
    s += '            <views>\n'

    # ① breadboardView（重排）
    s += '                <breadboardView layer="breadboard">\n'
    s += ('                    <geometry z="2.50475" x="%s" y="%s"/>\n'
          % (num(new_geo[0]), num(new_geo[1])))
    s += '                    <connectors>\n'
    s += conn("connector0", mapping["connector1"], HOLES["connector0"])
    s += conn("connector1", [], HOLES["connector1"])
    s += conn("connector2", mapping["connector0"], HOLES["connector2"])
    s += '                    </connectors>\n'
    s += '                </breadboardView>\n'

    # ② 其余视图：原样保留几何，只挪外层连接器号 ✓
    for tag_name, layer in (("pcbView", "copper0"), ("schematicView", "schematic")):
        m = re.search(r"[ \t]*<%s\b.*?</%s>" % (tag_name, tag_name), orig, re.S)
        if m is None:
            continue
        s += remap_outer_connectors(m.group(0).rstrip() + "\n", layer)

    s += '            </views>\n'
    s += '        </instance>\n'
    return s


def main(argv):
    src, out = argv[0], argv[1]
    z = zipfile.ZipFile(src)
    items = [(i, z.read(i.filename)) for i in z.infolist()]
    name = [n for n in z.namelist() if n.endswith(".fz")][0]
    text = z.read(name).decode("utf-8")

    if 'moduleIdRef="%s"' % BAT54_MI in text:
        raise SystemExit("看起来已经换过了（已经存在 BAT54 实例）")

    m = find_instance(text, "D4")
    if m is None:
        raise SystemExit("找不到 D4")
    dblk = m.group(0)
    old_mi = re.search(r'modelIndex="(\d+)"', dblk).group(1)
    if old_mi != str(D4_MI):
        raise SystemExit("D4 的 modelIndex 变了（%s），先核对脚本" % old_mi)

    # 旧 D4 各连接器上挂着的线与旧孔
    def wires_of(cid):
        seg = re.search(r'<connector connectorId="%s" layer="breadboard">.*?</connector>'
                        % cid, dblk, re.S)
        if seg is None:
            return []
        return re.findall(r'<connect connectorId="([^"]+)" modelIndex="(\d+)" '
                          r'layer="breadboardWire"/>', seg.group(0))

    mapping = {"connector1": wires_of("connector1"),      # 阳极 → A
               "connector0": wires_of("connector0")}      # 阴极 → K
    old_holes = {}
    for cid in ("connector0", "connector1"):
        seg = re.search(r'<connector connectorId="%s" layer="breadboard">.*?</connector>'
                        % cid, dblk, re.S).group(0)
        h = re.search(r'<connect connectorId="(pin\d+[A-Z])" modelIndex="%s" '
                      r'layer="breadboardbreadboard"/>' % BOARD_MI, seg)
        old_holes[cid] = h.group(1)

    # ── ① 全局：别的实例对 D4 的连接器号，按映射改（0→2、1→0）──
    text = text.replace('<connect connectorId="connector1" modelIndex="%d"' % D4_MI,
                        '<connect connectorId="@@A@@" modelIndex="%d"' % D4_MI)
    text = text.replace('<connect connectorId="connector0" modelIndex="%d"' % D4_MI,
                        '<connect connectorId="connector2" modelIndex="%d"' % D4_MI)
    text = text.replace('<connect connectorId="@@A@@" modelIndex="%d"' % D4_MI,
                        '<connect connectorId="connector0" modelIndex="%d"' % D4_MI)

    # ── ② 板件：拆掉 D4 的两个旧孔、旧跳线的两个孔 ──
    bm = board_block(text)
    bblk = bm.group(0)
    nb = bblk
    for cid, hole in old_holes.items():
        nb = board_drop_connect(nb, hole, D4_MI)
    nb = board_drop_connect(nb, "pin31E", 90018132)
    nb = board_drop_connect(nb, "pin30G", 90018132)
    text = text.replace(bblk, nb)

    # ── ③ 新 D4（BAT54）：落点 pin30E / pin31E / pin31F ──
    px, py = hole_xy(HOLES["connector0"])
    geo = (px - LOCAL["connector0"][0], py - LOCAL["connector0"][1])
    text = text.replace(dblk, d4_block(dblk, geo, mapping))

    # ── ④ 板件：补新孔声明（BAT54 三只 + 两根新跳线）──
    bm = board_block(text)
    bblk = bm.group(0)
    nb = bblk
    for cid, hole in HOLES.items():
        nb = board_add_hole(nb, hole, D4_MI, cid)

    # ── ⑤ 删旧跳线、加两根新跳线 ──
    text = text.replace(bblk, nb)
    text = drop_instance(text, OLD_WIRE)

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

    print("D4 -> BAT54(SOT-23)")
    print("  A (pin1) : %s   (旧阳极 %s)" % (HOLES["connector0"], old_holes["connector1"]))
    print("  NC(pin2) : %s" % HOLES["connector1"])
    print("  K (pin3) : %s   (旧阴极 %s)" % (HOLES["connector2"], old_holes["connector0"]))
    print("  legacy wires: A %d 条 / K %d 条"
          % (len(mapping["connector1"]), len(mapping["connector0"])))
    print("  删旧跳线 %s；加 %s / %s"
          % (OLD_WIRE, " ".join("%s->%s" % (a, b) for a, b, _ in NEW), ""))
    print("  modelIndex %d / %d；写出 %s" % (mi0, mi0 + 1, out))
    return 0


sys.exit(main(sys.argv[1:]))
