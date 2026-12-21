# -*- coding: utf-8 -*-
r"""给 `pixel-main1node-breadboard.fzz` 的主板一侧加两样东西（2026-12-21 用户要：

「画吧（烧录接头），主板需要抓数据吗？如果需要的画，最好把怎么抓数据也一并画了。」）

1. **`LINK2`（WCH-LinkE）** —— 烧主控 `U1` 用的：
   `col 54…58` / `row F`（左→右 = `5V0 3V3 GND DIO CLK`，和 116 那块的 `LINK1` 同号同序）
   - `DIO`（connector6 → 孔 `57F`）→ 跳线 `57I` ↔ `39I`（= `U1` 的 `SWIO`，39 列 A–E 那条）
   - `GND`（connector7 → 孔 `56F`）→ 跳线 `56J` ↔ `56Z`（Z 轨 = GND）
   - `5V0` / `3V3` / `CLK` **不接线**（5 V 由 `U2` 的 USB 供；只允许一个 5 V 源）

2. **`LA1`（nanoDLA）** —— 抓主板数据（**主板上只要抓一根**：`U1.PD5` = USART1 TX → U2）
   `col 59…63` / `row F`（CH0 / CH2 / CH4 / CH6 / GND）
   - `CH0`（connector0 → 孔 `59F`）→ 跳线 `59H` → `43B`（43 列 A–E = `U1.PD5`；`43D` 是他的脚，`43A` 已被占）
   - `GND`（connector4 → 孔 `63F`）→ 跳线 `63J` ↔ `63Z`（Z 轨）
   - 其余通道空着
   ⚠ 实际只有一只 nanoDLA：抓节点就是 `N_LA0`（116 那边）那两根，抓主板就挪到 `LA1` 这两根。

用法: `py -3.13 -X utf8 add_master_flash_la.py <in.fzz> <out.fzz>`
"""
import re
import sys
import zipfile

BOARD = "5785"          # 主板 Breadboard1（node 板是 100005785，别搞错）
COLOR = "#00a0c6"

# 主板的孔坐标（= 116 那套整体挪 (18, -18)：x = 9*col，row 见下表）
ROWY = {"A": 144, "B": 135, "C": 126, "D": 117, "E": 108, "F": 81, "G": 72,
        "H": 63, "I": 54, "J": 45, "X": 171, "Y": 18, "Z": 9}


def P(col, row):
    return (9.0 * col, float(ROWY[row]))


# ── 要加的两个件：clone 自图上现成的，只换 modelIndex / 标题 / 位置 / 落孔 ──
PARTS = [
    # (源标题, 新标题, 新 modelIndex, 首个脚的列, 落孔映射)
    ("N_LINK1", "LINK2", 190022001, 54,
     {"connector9": "pin54F", "connector8": "pin55F", "connector7": "pin56F",
      "connector6": "pin57F", "connector5": "pin58F"}),
    ("N_LA0", "LA1", 190022002, 59,
     {"connector0": "pin59F", "connector1": "pin60F", "connector2": "pin61F",
      "connector3": "pin62F", "connector4": "pin63F"}),
]
# 件原点 → 首脚（最左那个）的偏移（从 116/N_LA0 实测反推）
OFF_X = {"N_LINK1": 16.632, "N_LA0": 19.284}
OFF_Y = 18.9               # row F(81) − 18.9 = 62.1

# 四条跳线：首尾挂两个孔；折线点 = 中间拐点（绝对坐标）
WIRES = [
    ("pin56J", "pin56Z", [P(56, "J"), P(56, "Z")]),                       # LINK2 GND → Z 轨
    # LINK2 DIO → `U1.SWIO`（39 列 **A–E** 那条铜片；39D 是脚，落 39B）
    #   走法：57I →（45° 出孔）x=517.5 竖下 → y=139.5（row B 与 row A 之间，不压孔）→ 45° 进 39B
    ("pin57I", "pin39B", [P(57, "I"), (517.5, 58.5), (517.5, 139.5), (355.5, 139.5), P(39, "B")]),
    # LA1 CH0 → `U1.PD5`（43 列 A–E 那条；43D 是脚、43A 已占，落 43C）
    #   走法：59H →（45° 出孔）x=535.5 竖下 → y=130.5（row C 与 row B 之间）→ 45° 进 43C
    ("pin59H", "pin43C", [P(59, "H"), (535.5, 67.5), (535.5, 130.5), (391.5, 130.5), P(43, "C")]),
    ("pin63J", "pin63Z", [P(63, "J"), P(63, "Z")]),                       # LA1 GND → Z 轨
]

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


def board_block(t):
    b = re.search(r'<instance\b[^>]*modelIndex="%s"[^>]*>' % BOARD, t)
    s = b.start()
    e = t.find("</instance>", s) + len("</instance>")
    return s, e


def add_hole_record(t, hole, frag):
    """给主板（5785）这个孔的 <connects> 里挂一条；孔还没有记录就新建"""
    s, e = board_block(t)
    blk = t[s:e]
    seg = re.search(r'<breadboardView.*?</breadboardView>', blk, re.S).group(0)
    m = re.search(r'(<connector connectorId="%s" layer="breadboardbreadboard">\s*<geometry[^>]*/>\s*<connects>)(.*?)(</connects>)'
                  % hole, seg, re.S)
    if m:
        new = seg[:m.end(1)] + "\n" + frag + m.group(2) + seg[m.end(2):]
    else:
        new_elem = ('<connector connectorId="%s" layer="breadboardbreadboard">'
                    '<geometry x="0" y="0"/>'
                    '<connects>%s</connects></connector>' % (hole, frag))
        i = seg.rfind("</connectors>")
        new = seg[:i] + new_elem + seg[i:]
    return t[:s] + blk.replace(seg, new) + t[e:]


def add_wire(t, hole_a, hole_b, pts, nxt):
    segs = []
    for i in range(len(pts) - 1):
        x, y = pts[i]
        segs.append((x, y, pts[i + 1][0] - x, pts[i + 1][1] - y))
    mis = list(range(nxt, nxt + len(segs)))
    for i, (x, y, dx, dy) in enumerate(segs):
        c0 = ('<connect connectorId="%s" modelIndex="%s" layer="breadboardbreadboard"/>' % (hole_a, BOARD)
              if i == 0 else
              '<connect connectorId="connector1" modelIndex="%d" layer="breadboardWire"/>' % mis[i - 1])
        c1 = ('<connect connectorId="%s" modelIndex="%s" layer="breadboardbreadboard"/>' % (hole_b, BOARD)
              if i == len(segs) - 1 else
              '<connect connectorId="connector0" modelIndex="%d" layer="breadboardWire"/>' % mis[i + 1])
        blk = TMPL % (mis[i], "Wire%d" % mis[i], 3.5049 - i * 1e-5, x, y, dx, dy, COLOR, c0, c1)
        k = t.rfind("</instance>") + len("</instance>")
        t = t[:k] + "\n        " + blk + t[k:]
    t = add_hole_record(t, hole_a, '<connect connectorId="connector0" modelIndex="%d" layer="breadboardWire"/>' % mis[0])
    t = add_hole_record(t, hole_b, '<connect connectorId="connector1" modelIndex="%d" layer="breadboardWire"/>' % mis[-1])
    return t, mis


def clone_part(t, src_title, new_title, new_mi, first_col, mapping, off_x):
    m = None
    for mm in re.finditer(r'<instance\b[^>]*>.*?</instance>', t, re.S):
        if "<title>%s</title>" % src_title in mm.group(0):
            m = mm
            break
    if not m:
        raise SystemExit("找不到源件 %s" % src_title)
    body = m.group(0)
    src_mi = re.search(r'modelIndex="(\d+)"', body).group(1)
    gx = 9.0 * first_col - off_x
    gy = ROWY["F"] - OFF_Y
    nb = body.replace('modelIndex="%s"' % src_mi, 'modelIndex="%d"' % new_mi, 1)
    nb = nb.replace("<title>%s</title>" % src_title, "<title>%s</title>" % new_title, 1)
    nb = re.sub(r'<geometry z="[^"]*" x="[^"]*" y="[^"]*"/>',
                '<geometry z="2.50434" x="%.3f" y="%.3f"/>' % (gx, gy), nb, count=1)
    for cid, hole in mapping.items():
        nb, n = re.subn(r'(<connector connectorId="%s" layer="breadboard">.*?<connects>\s*)'
                        r'<connect [^>]*/>' % cid,
                        r'\g<1><connect connectorId="%s" modelIndex="%s" layer="breadboardbreadboard"/>'
                        % (hole, BOARD), nb, count=1, flags=re.S)
        if n != 1:
            raise SystemExit("改 %s 的 %s 失败" % (new_title, cid))
    k = t.rfind("</instance>") + len("</instance>")
    t = t[:k] + "\n        " + nb + t[k:]
    for cid, hole in mapping.items():
        t = add_hole_record(t, hole,
                            '<connect connectorId="%s" modelIndex="%d" layer="breadboard"/>' % (cid, new_mi))
    return t


def main(argv):
    src, out = argv[0], argv[1]
    z = zipfile.ZipFile(src)
    fzname = [n for n in z.namelist() if n.endswith(".fz")][0]
    t = z.read(fzname).decode("utf-8")

    nxt = max(int(x) for x in re.findall(r'modelIndex="(\d+)"', t)) + 1
    for src_title, new_title, new_mi, first_col, mapping in PARTS:
        assert 'modelIndex="%d"' % new_mi not in t, new_mi
        t = clone_part(t, src_title, new_title, new_mi, first_col, mapping, OFF_X[src_title])

    for ha, hb, pts in WIRES:
        t, mis = add_wire(t, ha, hb, pts, nxt)
        nxt = max(mis) + 1
        print("线 %s ↔ %s：%s" % (ha, hb, mis))

    zo = zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED)
    for n in z.namelist():
        if n == fzname:
            zo.writestr(n, t.encode("utf-8"))
        else:
            zo.writestr(n, z.read(n))
    zo.close()
    print("写出", out)


if __name__ == "__main__":
    main(sys.argv[1:])