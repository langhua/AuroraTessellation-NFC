# -*- coding: utf-8 -*-
r"""台架图 **113 → 114**：`WCH-LinkE` 侧接线做成「**串阻 ＋ 外侧钳位**」（2026-12-15 ✓）

用法: py -3.13 add_linke_swio_guard.py <in.fzz> <out.fzz>

★ 起因（`README.md` §9c 那句"等接 LinkE 时再做"）：
  113 里 `LINK1`（WCH-LinkE）的 `GND`/`5V0` 已经接好（`pin46J→pin46Z`、`pin48J→pin48Y`，见
  `Wire90016351` / `Wire90016372` ✓），而 **`DIO`（`pin45F`）被一条 6 段手画线直接连到了 `SWIO`**
  （链：`pin25A → (206.9,180.1) → (225,198) → (342,198) → (359.9,180.1) → (359.9,72.1) → pin45I`）
  ⇒ **没有串阻、没有外侧钳位** ⇒ "手/探针碰到裸着的 SWIO" 与 "LinkE 那一侧" 电学上分不开 ✗。

★★ 114 做的事（**只动两处线 ＋ 加两个件 ＋ 一根新线**）

| # | 改什么 | 结果 |
|---|---|---|
| 1 | `Wire90016362`（mi `90016956`）：尾端从 `(359.9,72.1)` 缩到 **`pin42B`** | 链的 SWIO 尾巴落在 **bus 42A–E** ✓ |
| 2 | `Wire90016361`（mi `90016953`）：头端改为 **`pin42I`**（尾端仍是 `pin45I`）| 该段 = `pin42I → pin45I`（= `DIO` 那条 bus）✓ |
| 3 | 加 **`R7`（220 Ω）**：`pin42D`（bus 42A–E）↔ `pin42F`（bus 42F–J）| **SWIO —R7— SWIO_L** ✓（`R6` 同一个 0603 弯脚件、400 mil 跨距）|
| 4 | 加 **`D8`（`TVS-Ada2P`，`PESD5V0S1BA`）**：`pin42H`（bus 42F–J = `SWIO_L`）↔ `pin41H`（bus 41F–J）| **外侧钳位** ✓ |
| 5 | 新线（3 段）：`pin41I` → `x=346.5` 竖下去 → **`pin41Z`**（Z 轨 = `GND`）| 给 `D8` 的 GND 侧接地 ✓ |

⇒ 网络：**`SWIO`（`U1.PD1` / `D7`）— `R7` — `SWIO_L`（`LINK1.DIO` / `D8`）— `GND`**

★ **为什么孔位要挑成这几个**（2026-12-15 踩出来的 ✓）：
  · `LINK1` 的本体框 = `(366.8,76.9)..(425.2,227)` ⇒ **col43–49 的 A–H 排全在它下面** ✗
    （`45G/45H`、`46G/46H` 都插不进）⇒ `D8` 不能摆在 LinkE 底下 ⇒ 挪到 **col41/42** ✓
  · 行 I（y=72）在 x≥395.9、行 J（y=63）在 x∈[351,387] 被 `CH213.VI+` 那条手画线压着 ✗
    ⇒ `pin45J` / `pin46I` 都不能用
  · col42 的 A–E 在 113 里被 SWIO 那条竖线压着（剪短到 `pin42B` 之后才空出来）✓
  · GND **只在 Z 轨**（X 轨那条联络线在 113 里没接上 ⇒ 见 §⑥ 基线）⇒ 新线只能走到 `pin41Z` ✓
  · 竖线走 `x=346.5`（col40/41 之间）会**横穿** `CH213.VI+` 那根从 `(351,63)` 到 `(333,81)` 的斜线
    —— 交叉不算违规（③ 只报**共线重叠**），面包板上跳线交叉也正常 ✓
"""
import io
import re
import sys
import zipfile

MODULE_R = "R0603_36137a0f26fc46e91e48eb74468f61a7_1-5BandResistorModuleID"
MODULE_TVS = "TVS-Ada2P"
C_BOARD = "5785"

# ① 两处线的改写（按 modelIndex 定位；旧串必须唯一命中 ✓）
WIRE_PATCH = {
    # 链尾巴：缩到 pin42B（bus 42A–E）
    "90016956": dict(
        geom=('<geometry z="3.50454" x="359.908" y="180.094" x1="0" y1="0" '
              'x2="0.092" y2="-27.094" wireFlags="64"/>'),
        old_conn=('<connect connectorId="connector0" modelIndex="90016953" '
                  'layer="breadboardWire"/>'),
        new_conn=('<connect connectorId="pin42B" modelIndex="5785" '
                  'layer="breadboardbreadboard"/>'),
    ),
    # DIO 那一段：头端改接 pin42I（尾端 pin45I 不动 ✓）
    "90016953": dict(
        geom=('<geometry z="3.50455" x="360" y="72" x1="0" y1="0" x2="27" y2="0" '
              'wireFlags="64"/>'),
        old_conn=('<connect connectorId="connector1" modelIndex="90016956" '
                  'layer="breadboardWire"/>'),
        new_conn=('<connect connectorId="pin42I" modelIndex="5785" '
                  'layer="breadboardbreadboard"/>'),
    ),
}

# ② 两个新件
#    R7：`R6` 的 0603 弯脚件、转 90°（同 R6 的 transform）⇒ 脚距 400 mil；
#        connector1（上，y=99）=`pin42F`（SWIO_L）、connector0（下，y=135）=`pin42D`（SWIO）
R7 = dict(title="R7", src_title="R6", m31="355.4595", m32="136.3333",
          conns=(("connector1", "pin42F"), ("connector0", "pin42D")))
#    D8：`D7` 同样的 `TVS-Ada2P`（两孔 100 mil）；col41 ↔ col42，row H
D8 = dict(title="D8", src_title="D7", ox="346.5", oy="76.5",
          conns=(("connector1", "pin42H"), ("connector0", "pin41H")))

# ③ 新线：`pin41I`（bus 41F–J = D8 的 GND 侧）→ 绕开/横穿 CH213.VI+ 的斜线 → `pin41Z`（Z 轨 = GND）
LANE_X = 346.5
GND_LANE = [("pin41I", "pin41Z", [(LANE_X, 72.0), (LANE_X, 27.0)], "#404040")]


def num(v):
    return ("%.6f" % v).rstrip("0").rstrip(".")


def wire(mi, ax, ay, bx, by, color, end_a, end_b):
    def conn(cid, kind, val):
        if kind == "hole":
            body = ('<connect connectorId="%s" modelIndex="%s" layer="breadboardbreadboard"/>'
                    % (val, C_BOARD))
        else:
            body = ('<connect connectorId="connector0" modelIndex="%s" layer="breadboardWire"/>'
                    % val)
        return ('                <connector connectorId="%s" layer="breadboardWire">\n'
                '                    <geometry x="0" y="0"/>\n'
                '                    <connects>%s</connects>\n'
                '                </connector>\n' % (cid, body))

    return ('        <instance moduleIdRef="WireModuleID" modelIndex="%d" '
            'path=":/resources/parts/core/wire.fzp">\n'
            '            <title>Wire%d</title>\n'
            '            <views>\n'
            '                <breadboardView layer="breadboardWire">\n'
            '                    <geometry z="3.50103" x="%s" y="%s" x1="0" y1="0" '
            'x2="%s" y2="%s" wireFlags="64"/>\n'
            '                    <wireExtras mils="22.2222" color="%s" opacity="1" banded="0"/>\n'
            '                    <connectors>\n%s%s                    </connectors>\n'
            '                </breadboardView>\n'
            '            </views>\n'
            '        </instance>\n'
            % (mi, mi, num(ax), num(ay), num(bx - ax), num(by - ay), color,
               conn("connector0", *end_a), conn("connector1", *end_b)))


def block(text, pattern):
    m = re.search(pattern, text, re.S)
    if not m:
        raise SystemExit("✗ 找不到：%s" % pattern[:60])
    return m


def patch_wire(text, mi, p):
    m = block(text, r'<instance moduleIdRef="WireModuleID" modelIndex="%s".*?</instance>' % mi)
    blk = m.group(0)
    nb, k = re.subn(r'<geometry z="[^"]*" x="[^"]*" y="[^"]*" x1="[^"]*" y1="[^"]*" '
                    r'x2="[^"]*" y2="[^"]*" wireFlags="64"/>', p["geom"], blk, count=1)
    if k != 1:
        raise SystemExit("✗ %s 的 breadboard geometry 没改到" % mi)
    if nb.count(p["old_conn"]) != 1:
        raise SystemExit("✗ %s 的旧 <connect> 命中 %d 次（要 1 次）" % (mi, nb.count(p["old_conn"])))
    nb = nb.replace(p["old_conn"], p["new_conn"], 1)
    return text.replace(blk, nb, 1)


def add_board_hole(text, hole, connect_xml):
    """在**板子实例的 `breadboardView`** 里加一条孔声明

    ★ 板子实例有 **两个** `<connectors>`（`breadboardView` 一个、`schematicView` 一个）⇒
      必须插进 breadboardView 那个块（第一次用 `rindex("</connectors>")` 插到 schematic 里了 ✗）。
    """
    m = block(text, r'<instance [^>]*moduleIdRef="Breadboard-[^"]*"[^>]*>.*?</instance>')
    blk = m.group(0)
    anchor = 'connectorId="%s" layer="breadboardbreadboard"' % hole
    nb = blk
    bb = nb.index("<breadboardView")
    be = nb.index("</breadboardView>", bb)
    seg = nb[bb:be]
    if anchor in seg:
        raise SystemExit("✗ %s 已经声明过了（本脚本只做新增）" % hole)
    j = seg.index("</connectors>")
    seg = seg[:j] + (
        '                        <connector connectorId="%s" '
        'layer="breadboardbreadboard">\n'
        '                            <geometry x="0" y="0"/>\n'
        '                            <connects>%s</connects>\n'
        '                        </connector>\n' % (hole, connect_xml)) + seg[j:]
    return text.replace(blk, nb[:bb] + seg + nb[be:], 1)


def main(argv):
    src, out = argv[0], argv[1]
    zin = zipfile.ZipFile(io.BytesIO(open(src, "rb").read()))
    name = [n for n in zin.namelist() if n.endswith(".fz")][0]
    text = zin.read(name).decode("utf-8")

    for mi, p in WIRE_PATCH.items():
        text = patch_wire(text, mi, p)
        print("  改线 %s ✓" % mi)

    mi_new = max(int(v) for v in re.findall(r'modelIndex="(\d+)"', text)) + 1

    # ── R7：抄 R6 的块（R6 本体不动 ✓），只改 名字 / 阻值 / transform / 落孔 ──
    mr = block(text, r'<instance [^>]*>(?:(?!</instance>).)*<title>%s</title>.*?</instance>'
               % R7["src_title"])
    rb = mr.group(0)
    nr = rb.replace('modelIndex="90018121"', 'modelIndex="%d"' % mi_new)
    nr = nr.replace('<title>%s</title>' % R7["src_title"], '<title>%s</title>' % R7["title"])
    nr = nr.replace('<property name="resistance" value="1M"/>',
                    '<property name="resistance" value="220"/>')
    nr = nr.replace('m31="121.46" m32="64.3334"', 'm31="%s" m32="%s"' % (R7["m31"], R7["m32"]))
    nr = nr.replace('connectorId="pin16Z" modelIndex="5785"', 'connectorId="%s" modelIndex="5785"'
                    % R7["conns"][0][1])
    nr = nr.replace('connectorId="pin16J" modelIndex="5785"', 'connectorId="%s" modelIndex="5785"'
                    % R7["conns"][1][1])
    print("  加 R7 ✓ (modelIndex %d)" % mi_new)
    R7_MI = mi_new
    mi_new += 1

    # ── D8：抄 D7 的块（D7 本体不动 ✓）──
    md = block(text, r'<instance [^>]*>(?:(?!</instance>).)*<title>%s</title>.*?</instance>'
               % D8["src_title"])
    db = md.group(0)
    nd = db.replace('modelIndex="90021783"', 'modelIndex="%d"' % mi_new)
    nd = nd.replace('<title>%s</title>' % D8["src_title"], '<title>%s</title>' % D8["title"])
    nd = nd.replace('<geometry z="2.5052" x="193.5" y="148.5"/>',
                    '<geometry z="2.5052" x="%s" y="%s"/>' % (D8["ox"], D8["oy"]))
    nd = nd.replace('connectorId="pin25B" modelIndex="5785"', 'connectorId="%s" modelIndex="5785"'
                    % D8["conns"][0][1])
    nd = nd.replace('connectorId="pin24B" modelIndex="5785"', 'connectorId="%s" modelIndex="5785"'
                    % D8["conns"][1][1])
    print("  加 D8 ✓ (modelIndex %d)" % mi_new)
    D8_MI = mi_new
    mi_new += 1

    # ── 新线（GND 那条）──
    sys.path.insert(0, r'F:\git\fritzing-parts-langhua\tools')
    import bb_compare as BC                                          # noqa: E402
    boff = BC.board_off(src, quiet=True)

    wires, decl = [], []
    for a, b, bends, color in GND_LANE:
        hx = {h: BC.hole_xy(h, boff) for h in (a, b)}
        pts = [hx[a]] + list(bends) + [hx[b]]
        mi0 = mi_new
        for i in range(len(pts) - 1):
            end_a = ("hole", a) if i == 0 else ("wire", mi_new - 1)
            end_b = ("hole", b) if i == len(pts) - 2 else ("wire", mi_new + 1)
            wires.append(wire(mi_new, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                              color, end_a, end_b))
            mi_new += 1
        decl.append((a, mi0))
        decl.append((b, mi_new - 1))
        print("  新线 %s → %s 走 %d 段（W%d..%d）✓" % (a, b, len(pts) - 1, mi0, mi_new - 1))

    k = text.rindex("</instances>")
    text = text[:k] + nr + nd + "".join(wires) + text[k:]

    # ── 板子侧的孔声明 ──
    conn_decl = [
        ("pin42B", "90016956", "breadboardWire", "connector1"),
        ("pin42I", "90016953", "breadboardWire", "connector0"),
        ("pin42F", str(R7_MI), "breadboard", "connector1"),
        ("pin42D", str(R7_MI), "breadboard", "connector0"),
        ("pin42H", str(D8_MI), "breadboard", "connector1"),
        ("pin41H", str(D8_MI), "breadboard", "connector0"),
    ]
    for hole, mi in decl:
        cid = "connector0" if hole == GND_LANE[0][0] else "connector1"
        conn_decl.append((hole, str(mi), "breadboardWire", cid))
    for hole, mi, layer, cid in conn_decl:
        text = add_board_hole(text, hole, '<connect connectorId="%s" modelIndex="%s" '
                                          'layer="%s"/>' % (cid, mi, layer))
        print("  ＋孔声明 %s ✓" % hole)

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
