# -*- coding: utf-8 -*-
r"""把线圈 `L1` 左移 4 列、`C4`（254 pF 电容板）挪到 `col 8-11` 下排 —— 消灭这两件的**本体重叠**

用法: py -3.13 -u move_l1_c4.py <in.fzz> <out.fzz>
      ★ 之后必须再跑 `sync_board_holes.py <out.fzz> <final.fzz>` ✓
        —— 孔名全换了（`pin6F/pin6E` → `pin2F/pin2E`、`pin2*/pin5*` → `pin8*/pin11*`、
        `pin6B/pin14B` → `pin2B/pin14B`），板件那边的孔声明要跟着重写 ✓
        （不然 `bb_precheck` ⑧ 会报 ✗）

为什么要挪（2026-12-09 用户定 A 案 ✓）：
  以前 `C4` 落 `(22.5, 58.5)` = `col2/col5` 的 `J..F`，本体框 `22.5,58.5..58.5,103.5`
  与线圈板 `20.5,44.8..105.5,129.8` 重叠 **10.2 × 2.3 mm** ✗ —— 图上压在绿色线圈板上，
  实物插不进去 ✗。整块面包板算完（19 个件的本体框 × 所有 2 列×5 行的孔组）：
  **除最右端 `col 56+`，别无空位** ✗，挡路的只有两个，且都挪不动：
    · 线圈板 24 × 24 mm，盖住 `col 1..10` 的 `row Y..E`（`row E` 的孔压在板下 0.6 mm）；
    · `D3`（6 脚小板）脚距 27 单位 ⇒ 只能跨中缝插（行距 27 的孔位只有 `F/E`、`Y/J`、`A/X`，
      后两组是电源轨 ✗），于是它钉死在 `col 12/14`，正好堵住 `col 11..15` 下排的入口。
  ⇒ 只能**线圈让路**（左右换列是合法的 ✓：两只脚一上一下跨中缝，仍是两条不同的 bus ✓）。

★ `C4` 为什么放**下排**（`row E..A`）而不是上排（`row J..F`）✗：
  两根「靠 bus 挂在圈线上的水平线」`Wire90015711`（`COIL_A`，走 `row G`）与
  `Wire90015714`（`COIL_B`，走 `row B`）要从 `col2` 拉到 `col12/col14` ✓ ——
  `C4` 本体横跨 4 列、5 行**全是焊盘行** ⇒ 挡在谁那一行上，那根线就得**穿过它的焊盘** ✗。
    · 放上排 ⇒ 挡住 `row G` 那根 ⇒ 只能绕 `C4` 上方再落 `col12`，
      而 `col12` 那侧的孔紧贴 `D3` 板顶、从上面下来要压 `D3` 板 ✗ ⇒ 绕不过去 ✗；
    · 放下排 ⇒ 只挡 `row B` 那根 ⇒ 往**下排下面那条空带**（`y≈172`，`row A` 与下电源轨之间，
      一个件都没有 ✓）绕一下就行 ✓ —— 改成 3 段折线 ✓（`bb_compare.load` 本来就会把
      「Wire ↔ Wire」的几段合成一根 ✓）。
  ⇒ `COIL_A` 那根照旧走 `row G`（`pin2G` → `pin12G` ✓）；`COIL_B` 那根换成
    `pin2B (27,153) → (27,172) → (135,172) → pin14B (135,153)` ✓（同 bus ✓ 网不变 ✓）。

★ 同时要注意：线圈换列后 `bus6F-J`/`bus6A-E` 跟线圈无关了 ✗ —— 那两根水平线**必须**跟着
  改插 `col2` 的孔，漏一根那张网就断（`bb_probe` 会报「断成 2 片」✓ 第一版就踩过 ✗）。
"""
import re
import sys
import zipfile

CAP_TITLE = "C4"
W_A_MI, W_B_MI = 90018131, 90018132       # `C4.connector2` / `connector7` → 线圈两只脚
W_COIL_A_MI = 90015711                    # `pin6G` → `pin12G`（`COIL_A` ✓）
W_COIL_B_MI = 90015714                    # `pin6B` → `pin14B`（`COIL_B` ✓）—— 要拆成 3 段
W_COIL_B_NEW = (90018141, 90018142, 90018143)

DX_L1 = -36.0                             # 左移 4 列 ✓
L1_X, L1_Y = 16.937, 41.2441              # 挪前
CAP_LOC_OLD = (22.5, 58.5)                # 挪前（`col2/col5` × 上排 `J..F`）
CAP_LOC_NEW = (76.5, 121.5)               # 挪后（`col8/col11` × 下排 `E..A` ✓）
CAP_PINS = {"connector2": 4.5, "connector7": 31.5}   # 真接了电容的两只（geometry x ✓）
CAP_PIN_DY = 22.5
ROW_Y = {27: "Z", 36: "Y", 63: "J", 72: "I", 81: "H", 90: "G", 99: "F",
         126: "E", 135: "D", 144: "C", 153: "B", 162: "A"}
COIL0, COIL1 = (27.0, 99.0), (27.0, 126.0)           # 挪后的线圈两只脚
BEND_Y = 172.0                                       # 下排下面那条空带 ✓
BRIDGE_B = (27.0, 153.0, 135.0, 153.0)               # `pin2B` / `pin14B`
COLOR_A, COLOR_B = "#8c3b00", "#fa50e6"
BOARD_MI = 5785

WIRE_XML = (
    '        <instance moduleIdRef="WireModuleID" modelIndex="%(mi)d" '
    'path=":/resources/parts/core/wire.fzp">\n'
    '            <title>Wire%(mi)d</title>\n'
    '            <views>\n'
    '                <breadboardView layer="breadboardWire">\n'
    '                    <geometry z="3.50445" x="%(x)s" y="%(y)s" x1="0" y1="0" '
    'x2="%(dx)s" y2="%(dy)s" wireFlags="64" />\n'
    '                    <wireExtras mils="22.2222" color="%(color)s" opacity="1" banded="0" />\n'
    '                    <connectors>\n'
    '                        <connector connectorId="connector0" layer="breadboardWire">\n'
    '                            <geometry x="0" y="0" />\n'
    '                            <connects>%(c0)s</connects>\n'
    '                        </connector>\n'
    '                        <connector connectorId="connector1" layer="breadboardWire">\n'
    '                            <geometry x="0" y="0" />\n'
    '                            <connects>%(c1)s</connects>\n'
    '                        </connector>\n'
    '                    </connectors>\n'
    '                </breadboardView>\n'
    '            </views>\n'
    '        </instance>\n')


def num(v):
    return ("%.6f" % float(v)).rstrip("0").rstrip(".")


def hole_name(x, y):
    col = int(round((x - 9) / 9.0))
    row = ROW_Y.get(int(round(y)))
    if row is None:
        raise SystemExit("(%.2f, %.2f) 不落在任何一行面包板孔上 ✗" % (x, y))
    return "pin%d%s" % (col, row)


def hole_conn(h):
    return '<connect connectorId="%s" modelIndex="%d" layer="breadboardbreadboard" />' % (h, BOARD_MI)


def wire_conn(mi, cid="connector0"):
    return '<connect connectorId="%s" modelIndex="%d" layer="breadboardWire" />' % (cid, mi)


def wire_xml(mi, start, end, c0, c1, color):
    return WIRE_XML % dict(mi=mi, x=num(start[0]), y=num(start[1]),
                           dx=num(end[0] - start[0]), dy=num(end[1] - start[1]),
                           color=color, c0=c0, c1=c1)


def blocks(text):
    out = {}
    for m in re.finditer(r"[ \t]*<instance\b.*?</instance>", text, re.S):
        t = re.search(r"<title>([^<]*)</title>", m.group(0))
        if t:
            out[t.group(1)] = (m.start(), m.end(), m.group(0))
    return out


def sub_block(text, title, fn):
    i, j, blk = blocks(text)[title]
    return text[:i] + fn(blk) + text[j:]


def set_start(blk, start, end):
    """改一条导线自己的两个端点（`geometry x/y` ＋ 相对 `x2/y2` ✓）"""
    g = re.search(r'<geometry z="([^"]*)" x="([^"]*)" y="([^"]*)" '
                  r'x1="([^"]*)" y1="([^"]*)" x2="([^"]*)" y2="([^"]*)"', blk)
    if not g:
        raise SystemExit("导线的面包板 geometry 认不出来 ✗")
    zz, x1, y1 = g.group(1), g.group(4), g.group(5)
    new = ('<geometry z="%s" x="%s" y="%s" x1="%s" y1="%s" x2="%s" y2="%s"'
           % (zz, num(start[0]), num(start[1]), x1, y1,
              num(end[0] - start[0]), num(end[1] - start[1])))
    return blk[:g.start()] + new + blk[g.end():]


def main(argv):
    src, out = argv[0], argv[1]
    z = zipfile.ZipFile(src)
    items = [(i, z.read(i.filename)) for i in z.infolist()]
    name = [n for n in z.namelist() if n.endswith(".fz")][0]
    text = z.read(name).decode("utf-8")

    ttl = blocks(text)
    for need in ("L1", CAP_TITLE, "Wire%d" % W_A_MI, "Wire%d" % W_B_MI,
                 "Wire%d" % W_COIL_A_MI, "Wire%d" % W_COIL_B_MI):
        if need not in ttl:
            raise SystemExit("图里找不到 `%s` ✗" % need)
    if 'x="%s" y="%s" />' % (num(CAP_LOC_OLD[0]), num(CAP_LOC_OLD[1])) not in ttl[CAP_TITLE][2]:
        raise SystemExit("`%s` 已经不在 %s 了 ⇒ 这张图应该已经挪过 ✓" % (CAP_TITLE, CAP_LOC_OLD))

    # ① 线圈：本体左移 4 列 ＋ 两只脚改插 col2
    def move_l1(blk):
        old = 'z="2.50466" x="%s" y="%s"' % (num(L1_X), num(L1_Y))
        if old not in blk:
            raise SystemExit("`L1` 的面包板 geometry 不是预期的 `%s` ✗" % old)
        blk = blk.replace(old, 'z="2.50466" x="%s" y="%s"' % (num(L1_X + DX_L1), num(L1_Y)), 1)
        return (blk.replace('connectorId="pin6F"', 'connectorId="pin2F"')
                   .replace('connectorId="pin6E"', 'connectorId="pin2E"'))
    text = sub_block(text, "L1", move_l1)

    # ② `C4`：落到 `col8/col11` × 下排；10 只脚的孔名按**新几何**重算 ✓（✗ 不按行字母硬映射 ✗）
    holes = {}

    def move_cap(blk):
        blk = blk.replace('x="%s" y="%s" />' % (num(CAP_LOC_OLD[0]), num(CAP_LOC_OLD[1])),
                          'x="%s" y="%s" />' % (num(CAP_LOC_NEW[0]), num(CAP_LOC_NEW[1])), 1)

        def one(m):
            cid, gx, gy, rest = m.group(1), float(m.group(2)), float(m.group(3)), m.group(4)
            h = hole_name(CAP_LOC_NEW[0] + gx, CAP_LOC_NEW[1] + gy)
            holes[cid] = h
            rest = re.sub(r'connectorId="pin\d+[A-Z]"', 'connectorId="%s"' % h, rest)
            return ('                        <connector connectorId="%s" layer="breadboard">\n'
                    '                            <geometry x="%s" y="%s" />\n'
                    '                            <connects>%s</connects>\n'
                    '                        </connector>\n'
                    % (cid, num(gx), num(gy), rest))
        blk = re.sub(r'[ \t]*<connector connectorId="(connector\d)" layer="breadboard">\s*'
                     r'<geometry x="([\d.]+)" y="([\d.]+)" />\s*<connects>(.*?)</connects>\s*</connector>\n',
                     one, blk, flags=re.S)
        if len(holes) != 10:
            raise SystemExit("`%s` 只认出 %d 只脚（应 10 只）✗" % (CAP_TITLE, len(holes)))
        return blk
    text = sub_block(text, CAP_TITLE, move_cap)

    # ③ `C4` 的两根短线：接到线圈的两只脚
    def fix_cap_wire(cid, end):
        start = (CAP_LOC_NEW[0] + CAP_PINS[cid], CAP_LOC_NEW[1] + CAP_PIN_DY)
        return lambda b: set_start(b, start, end)
    text = sub_block(text, "Wire%d" % W_A_MI, fix_cap_wire("connector2", COIL0))
    text = sub_block(text, "Wire%d" % W_B_MI, fix_cap_wire("connector7", COIL1))

    # ④ `COIL_A` 那根水平线：起点 `pin6G` → `pin2G`（终点 `pin12G` 不动 ✓ 仍走 `row G` ✓）
    def fix_a(blk):
        old = ('<geometry z="3.50446" x="63" y="90" x1="0" y1="0" '
               'x2="54.0011" y2="0" wireFlags="64" />')
        if old not in blk:
            raise SystemExit("`Wire%d` 的 geometry 不是预期的 ✗" % W_COIL_A_MI)
        blk = blk.replace(old, '<geometry z="3.50446" x="27" y="90" x1="0" y1="0" '
                               'x2="90.0011" y2="0" wireFlags="64" />', 1)
        return blk.replace('connectorId="pin6G"', 'connectorId="pin2G"')
    text = sub_block(text, "Wire%d" % W_COIL_A_MI, fix_a)

    # ⑤ `COIL_B` 那根：拆成 3 段折线，从下排下面那条空带绕过 `C4`
    i, j, _blk = blocks(text)["Wire%d" % W_COIL_B_MI]
    x0, y0, x1_, y1_ = BRIDGE_B
    m1, m2, m3 = W_COIL_B_NEW
    segs = (
        wire_xml(m1, (x0, y0), (x0, BEND_Y), hole_conn(hole_name(x0, y0)), wire_conn(m2), COLOR_B) +
        wire_xml(m2, (x0, BEND_Y), (x1_, BEND_Y), wire_conn(m1), wire_conn(m3), COLOR_B) +
        wire_xml(m3, (x1_, BEND_Y), (x1_, y1_), wire_conn(m2), hole_conn(hole_name(x1_, y1_)), COLOR_B))
    text = text[:i] + segs + text[j:]

    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
        for info, data in items:
            if info.filename == name:
                data = text.encode("utf-8")
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.compress_type = info.compress_type
            zi.external_attr = info.external_attr
            zo.writestr(zi, data)

    print("`L1`   x %s → %s（col6 → col2；脚 `pin6F`/`pin6E` → `pin2F`/`pin2E`）"
          % (num(L1_X), num(L1_X + DX_L1)))
    print("`%s` loc %s → %s（10 只脚：%s）"
          % (CAP_TITLE, CAP_LOC_OLD, CAP_LOC_NEW,
             ", ".join("%s=%s" % (c, holes[c]) for c in sorted(holes))))
    print("Wire%d：%s (81, 144) → 线圈 `connector0` %s｜Wire%d：%s (108, 144) → 线圈 `connector1` %s"
          % (W_A_MI, holes["connector2"], COIL0, W_B_MI, holes["connector7"], COIL1))
    print("Wire%d：`pin2G` (27, 90) → `pin12G` (117.0011, 90)" % W_COIL_A_MI)
    print("Wire%d/%d/%d：`pin2B` (27,153) → (27,172) → (135,172) → `pin14B` (135,153)"
          % W_COIL_B_NEW)
    print("⇒ 写出 %s（记得再跑 sync_board_holes.py ✓）" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
