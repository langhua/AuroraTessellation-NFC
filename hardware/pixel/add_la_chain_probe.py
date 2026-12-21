# -*- coding: utf-8 -*-
r"""把台架 116 图上 `LA0`（nanoDLA）的**探头接线**改成这次要用的那一档

用法: `py -3.13 -X utf8 add_la_chain_probe.py <in.fzz> <out.fzz>`

★ 改什么（2026-12-21 用户要：「把 nanoDLA 画到面包板图上」）
`LA0` 本来就在图上（`col 52…56`、`row F`），原来 `CH0` 接的是 **`LED_DIN`**（早先抓 WS2812 遥测那条）。
这次要抓链：**`D0(CH0)` = 链 DATA**、**`D2(CH2)` = 节点 `PD2`（`DATA_OUT`）**，所以：

| 探头 | 原来 | 现在 |
|---|---|---|
| `CH0`（D0）| `pin52H` → 5 段线 → `pin23A`（`LED_DIN`）| **`pin52H` ↔ `pin37H`** —— 37 列 `F–J` 那条铜片 = `J1.3`(链 DATA) |
| `CH2`（D2）| 空 | **`pin53H` →（144,81）→（144,162）→ `pin26A`** —— 26 列 `A–E` 那条铜片 = `U1.PD2` |
| `GND` | `pin56J` ↔ `pin57Z` | 不动 ✓ |
| `CH4 / CH6` | 空 | 空 ✓ |

★ 走线为什么这么绕：`LINK1`(x 366.8…425.2)／`LA0`(436.1…499.9) 两个 USB 棒从 y=85.5 一直垂到 255.6，
所以左边只能走 **`y=81`（row H）这条走廊**（下边 `D8` 到 76.3、上边两个棒子从 85.5 起）；
到 `26` 列还得避开 `U1` 那块板（x 162…256.5、y 85.5…148.5）—— 只能从 `pin26A`(row A) 进去，
所以绕到 `x=144` 再下来。
"""
import re
import sys
import zipfile

OLD_CHAIN = ["90018124", "90021701", "90021704", "90021710", "90021707"]   # CH0 → pin52H … pin23A
COLOR = "#f2c600"

# (孔 A, 孔 B, 折线点) —— 点 = sketch 坐标 (x, y)；首尾点 = 两个孔的位置
PATH_A = ("pin52H", "pin37H", [(450.0, 81.0), (315.0, 81.0)])                # 52H → 37H（直线，y=81）
PATH_B = ("pin53H", "pin26A",
          [(459.0, 81.0), (459.0, 78.0), (144.0, 78.0), (144.0, 162.0), (216.0, 162.0)])
#   ★ ② 那条走 y=78（和 ① 的 y=81 隔开 3 单位，免得「共线重叠」）—— 走廊只有 76.3…85.5 这么宽
#     （下面 D8 到 76.3、上面 LINK1/LA0 从 85.5 起）

TMPL = '''<instance moduleIdRef="WireModuleID" modelIndex="%d" path=":/resources/parts/core/wire.fzp">
            <title>%s</title>
            <views>
                <breadboardView layer="breadboardWire">
                    <geometry z="%.5f" x="%g" y="%g" x1="0" y1="0" x2="%g" y2="%g" wireFlags="64"/>
                    <wireExtras mils="22.2222" color="%s" opacity="1" banded="0"/>
                    <connectors>
                        <connector connectorId="connector0" layer="breadboardWire">
                            <geometry x="0" y="0"/>
                            <connects>
                                %s
                            </connects>
                        </connector>
                        <connector connectorId="connector1" layer="breadboardWire">
                            <geometry x="0" y="0"/>
                            <connects>
                                %s
                            </connects>
                        </connector>
                    </connectors>
                </breadboardView>
            </views>
        </instance>'''


def add_hole_record(t, hole, frag):
    """在面包板（5785）的面包板视图里，给孔 `hole` 的 <connects> 里加一条记录"""
    b = re.search(r'<instance\b[^>]*modelIndex="5785"[^>]*>', t)
    bs, be = b.start(), t.find("</instance>", b.start()) + len("</instance>")
    blk = t[bs:be]
    seg = re.search(r'<breadboardView.*?</breadboardView>', blk, re.S).group(0)
    m = re.search(r'(<connector connectorId="%s" layer="breadboardbreadboard">\s*<geometry[^>]*/>\s*<connects>)(.*?)(</connects></connector>)'
                  % hole, seg, re.S)
    if m:
        seg2 = seg[:m.start(2)] + frag + m.group(2) + seg[m.end(2):]
    else:
        new_elem = ('<connector connectorId="%s" layer="breadboardbreadboard">'
                    '<geometry x="0" y="0" />'
                    '<connects>%s</connects></connector>' % (hole, frag))
        i = seg.rfind("</connectors>")
        seg2 = seg[:i] + new_elem + seg[i:]
    return t[:bs] + blk.replace(seg, seg2) + t[be:]


def add_path(t, hole_a, hole_b, pts, nxt, color):
    """按折线点造一串 2 点线（中间接头用「线↔线」），两头挂到孔上"""
    segs = []
    for i in range(len(pts) - 1):
        x, y = pts[i]
        segs.append((x, y, pts[i + 1][0] - x, pts[i + 1][1] - y))
    mis = list(range(nxt, nxt + len(segs)))
    for i, (x, y, dx, dy) in enumerate(segs):
        c0 = ('<connect connectorId="%s" modelIndex="5785" layer="breadboardbreadboard"/>' % hole_a
              if i == 0 else
              '<connect connectorId="connector1" modelIndex="%d" layer="breadboardWire"/>' % mis[i - 1])
        c1 = ('<connect connectorId="%s" modelIndex="5785" layer="breadboardbreadboard"/>' % hole_b
              if i == len(segs) - 1 else
              '<connect connectorId="connector0" modelIndex="%d" layer="breadboardWire"/>' % mis[i + 1])
        blk = TMPL % (mis[i], "Wire%d" % mis[i], 3.5049 - i * 1e-5, x, y, dx, dy, color, c0, c1)
        k = t.find("</instance>", t.rfind("<instance", 0, t.rfind("</instances>"))) + len("</instance>")
        t = t[:k] + "\n        " + blk + t[k:]
    t = add_hole_record(t, hole_a, '<connect connectorId="connector0" modelIndex="%d" layer="breadboardWire"/>' % mis[0])
    t = add_hole_record(t, hole_b, '<connect connectorId="connector1" modelIndex="%d" layer="breadboardWire"/>' % mis[-1])
    return t, mis


def main(argv):
    src, out = argv[0], argv[1]
    z = zipfile.ZipFile(src)
    fzname = [n for n in z.namelist() if n.endswith(".fz")][0]
    t = z.read(fzname).decode("utf-8")

    # ── ① 拆掉旧的 CH0 → LED_DIN 那 5 段线（连它在孔上的记录）
    for mi in OLD_CHAIN:
        m = re.search(r'<instance\b[^>]*modelIndex="%s"[^>]*>.*?</instance>\s*' % mi, t, re.S)
        if not m:
            raise SystemExit("✗ 找不到旧线 %s ✗" % mi)
        t = t[:m.start()] + t[m.end():]
        t = re.sub(r'\s*<connect connectorId="connector\d" modelIndex="%s" layer="breadboardWire"\s*/>' % mi, "", t)

    nxt = max(int(x) for x in re.findall(r'modelIndex="(\d+)"', t)) + 1
    allmis = []
    for h_a, h_b, pts in (PATH_A, PATH_B):
        t, mis = add_path(t, h_a, h_b, pts, nxt, COLOR)
        allmis += mis
        nxt += len(mis)

    items = [(i, z.read(i.filename)) for i in z.infolist()]
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
        for info, data in items:
            if info.filename == fzname:
                data = t.encode("utf-8")
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.compress_type = info.compress_type
            zi.external_attr = info.external_attr
            zo.writestr(zi, data)
    print("✓ 拆掉旧 CH0→LED_DIN 链 %d 段" % len(OLD_CHAIN))
    print("✓ CH0(D0) → pin52H ↔ pin37H（37 列 F–J = J1.3 = 链 DATA）")
    print("✓ CH2(D2) → pin53H → (144,81) → (144,162) → pin26A（26 列 A–E = U1.PD2）")
    print("   新线 modelIndex: %s" % allmis)
    print("⇒ 写出 %s" % out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
