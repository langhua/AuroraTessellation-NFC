# -*- coding: utf-8 -*-
r"""把台架图的 `D4` 从 **`BAT54`（单管，KL1）** 换成 **`BAT54C`（双管共阴，KL3）**，
并用空着的 `pad2` 把 **`BR+` 也钳到 5 V**（2026-12-14 用户定：安全第一 ✓）

用法: py -3.13 -u swap_d4_bat54c.py <in.fzz> <out.fzz>

★★ 为什么换而不是再加一颗 ✗
台架板太密：`BR+` 的 `col16` 上半总线 `F/G/H/J` 全占（`D3`、`R1`、`R6`、导线），
只剩 `pin16I`，而它在 `R1` 的本体框内 ⇒ **物理插不进**（`audit_layout` ④ 实测）。
另一条 `BR+` 总线是 `col17`（`D3.connector3` 在 `pin17F`）⇒ 空孔有 `17H/17I/17J` ✓

★★ 为什么 `BAT54C` 正好合适 ✓
```
BAT54 （KL1）：1=A      2=n.c.        3=K
BAT54C（KL3）：1=A1     2=A2          3=K（共阴）
```
| 落点（一个孔都不动 ✓）| 旧 `BAT54` | 新 `BAT54C` | 结果 |
|---|---|---|---|
| `pin32F`（`connector0`）| A | **A1** | 仍是 `RC` 侧的钳位 ✓ |
| `pin33F`（`connector2`）| K | **K（共阴）** | 仍接 `5V` ✓ |
| `pin34F`（`connector1`）| n.c. | **A2** | ← **新用途：钳 `BR+`** ✓ |

⇒ 一颗双管同时钳 `RC` 和 `BR+` 到 5 V ✓；封装/引脚间距/转接板完全一样 ✓
⇒ 只多一根跳线：`pin34F`（pad2 = `A2`）→ `pin17J`（`bus17F-J` = **`BR+`** ✓）

★ 跳线**必须从 `pin34F`（pad2 自己的孔）起** ✓ —— 用户 2026-12-14 直接指出
  "`D4.2` 物理上没有连线" ✗（旧版从同一 `bus34F-J` 的 `pin34J` 起，图上看着像没接线 ✗）。
★ 走向：`pin34F` →（竖）`y=49.5` 空档 →（横）→（竖）`pin17J`（3 段折线 ✓）
  · `y=49.5` 落在 `Y` 轨(36) 与 `J` 行(63) 之间，**这一带没有孔** ⇒ 横穿不遮任何接线孔 ✓
  · 竖段在 `col34`、`col17` 上，两列的 `G/H/I` 都没接线 ⇒ 遮挡 0 ✓
  · 代价：① 会报 1 处"插脚＋导线端点同孔" ✓ —— 这正是**跳线插在 pad2 那个孔里**的物理事实 ✓
★ 孔位坐标**一律借 `bb_compare.hole_xy(h, board_off())`** ✓：这张图的板子挪过（偏移 `(-18,+18)`），
  手算 `9*col+9` 会整体偏 3 列 ✗（踩过：跳线画到 `col37` 上，`audit_layout` ② 才把它照出来 ✓）
★ 跳线 `modelIndex` **运行期取 `max+1`** ✓：写死 `90018151` 会与既有 `Wire90018151..3` **撞号** ✗
  （`bb_probe` 会把两条不相干的线并成一根 ⇒ 假的"短接"✗）
"""
import re
import sys
import zipfile

import toolpaths                                             # noqa: E402  通用工具只在库仓 ✓
import bb_compare as BC                                      # noqa: E402  孔位尺子**只认这一份** ✓

TITLE = "D4"
NEW_ID = "BAT54C-Ada7510"
OLD_ID = "BAT54-Ada7510"
PART_ZIP = r"F:\git\fritzing-parts-langhua\fzpz\BAT54C-Ada7510.fzpz"   # 内嵌用（自包含 ✓）
MI_W = None      # ★ 运行期算：`max(modelIndex)+1` ✓（写死会撞上既有 `Wire90018151..3` ✗）
C_BR = "#ab58a2"
JMP = ("pin34F", "pin17J")
LANE_Y = 49.5   # ★ 走线通道：`Y` 轨(36) 与 `J` 行(63) 之间**这一带没有孔** ⇒ 横穿不遮任何孔 ✓
ROW_Y = {"Z": 9.0, "Y": 18.0, "J": 45.0, "I": 54.0, "H": 63.0, "G": 72.0, "F": 81.0,
         "E": 108.0, "D": 117.0, "C": 126.0, "B": 135.0, "A": 144.0, "X": 171.0, "W": 180.0}
BOFF = (0.0, 0.0)   # ★ 板位偏移（运行期由 `BC.board_off()` 算 ✓ —— 这张图的板子挪过 ✗）
OX, OY, BOARD_MI = None, None, "5785"


def num(v):
    return ("%.6f" % v).rstrip("0").rstrip(".")


def hole_xy(h):
    """孔 → sketch 坐标 ✓（★ 借 `bb_compare` 的尺子：手算 `9*col+9` 会偏 3 列 ✗）"""
    p = BC.hole_xy(h, BOFF)
    if p is None:
        raise SystemExit("孔名不认识：%s ✗" % h)
    return p



def wire_block(mi, a, b, color):
    """直连一根（两端都落在孔上）"""
    ax, ay = hole_xy(a)
    bx, by = hole_xy(b)
    return _seg(mi, ax, ay, bx - ax, by - ay, color,
                [('connector0', 'breadboardbreadboard', 'pin_%s' % a),
                 ('connector1', 'breadboardbreadboard', 'pin_%s' % b)],
                extra_links=None)


def _seg(mi, ax, ay, dx, dy, color, ends, extra_links=None):
    """一端或两端可以是裸点（`ends` 里给 ('connector0','breadboardWire', <MI>) 之类）"""
    def conns():
        out = []
        for cid, layer, target in ends:
            if isinstance(target, str) and target.startswith("pin_"):
                body = ('<connect connectorId="%s" modelIndex="%s" layer="breadboardbreadboard"/>'
                        % (target[4:], BOARD_MI))
            else:
                body = ('<connect connectorId="connector0" modelIndex="%s" layer="breadboardWire"/>'
                        % target)
            out.append('                        <connector connectorId="%s" layer="breadboardWire">\n'
                       '                            <geometry x="0" y="0"/>\n'
                       '                            <connects>%s</connects>\n'
                       '                        </connector>\n' % (cid, body))
        return "".join(out)

    return (
        '        <instance moduleIdRef="WireModuleID" modelIndex="%d" path=":/resources/parts/core/wire.fzp">\n'
        '            <title>Wire%d</title>\n'
        '            <views>\n'
        '                <breadboardView layer="breadboardWire">\n'
        '                    <geometry z="3.50103" x="%s" y="%s" x1="0" y1="0" x2="%s" y2="%s" wireFlags="64"/>\n'
        '                    <wireExtras mils="22.2222" color="%s" opacity="1" banded="0"/>\n'
        '                    <connectors>\n%s                    </connectors>\n'
        '                </breadboardView>\n'
        '            </views>\n'
        '        </instance>\n'
        % (mi, mi, num(ax), num(ay), num(dx), num(dy), color, conns()))


def polywire(mi_a, mi_b, mi_c, start_hole, end_hole, y_lane, color):
    """折线：孔 →（竖）→ 空档通道 →（横）→（竖）→ 孔（避开行总线上的既有接线孔 ✓）"""
    ax, ay = hole_xy(start_hole)
    bx, by = hole_xy(end_hole)
    s1 = _seg(mi_a, ax, ay, 0.0, y_lane - ay, color,
              [("connector0", "breadboardbreadboard", "pin_" + start_hole),
               ("connector1", "breadboardWire", mi_b)])
    s2 = _seg(mi_b, ax, y_lane, bx - ax, 0.0, color,
              [("connector0", "breadboardWire", mi_a),
               ("connector1", "breadboardWire", mi_c)])
    s3 = _seg(mi_c, bx, y_lane, 0.0, by - y_lane, color,
              [("connector0", "breadboardWire", mi_b),
               ("connector1", "breadboardbreadboard", "pin_" + end_hole)])
    return s1 + s2 + s3


def main(argv):
    global MI_W, BOFF
    src, out = argv[0], argv[1]
    z = zipfile.ZipFile(src)
    items = [(i, z.read(i.filename)) for i in z.infolist()]
    name = [n for n in z.namelist() if n.endswith(".fz")][0]
    text = z.read(name).decode("utf-8")
    BOFF = BC.board_off(src, quiet=True)
    print("  板位偏移 %s ⇒ pin34F=%s、pin17J=%s ✓"
          % (BOFF, hole_xy("pin34F"), hole_xy("pin17J")))
    MI_W = max(int(v) for v in re.findall(r'modelIndex="(\d+)"', text)) + 1
    print("  跳线 modelIndex 用 %d..%d（避开既有 id ✓）" % (MI_W, MI_W + 2))

    ms = [m for m in re.finditer(r"[ \t]*<instance\b.*?</instance>", text, re.S)
          if "<title>%s</title>" % TITLE in m.group(0)]
    if len(ms) != 1:
        raise SystemExit("找不到唯一的 `%s` ✗" % TITLE)
    blk = ms[0].group(0)
    if "BAT54-Ada7510" not in blk:
        raise SystemExit("`D4` 现在不是 `BAT54-Ada7510` ✗")
    if 'connectorId="pin34F"' not in blk:
        raise SystemExit("`D4` 的 `pad2` 不在 `pin34F` ✗（几何变了，脚本要重算）")

    new = blk.replace('moduleIdRef="BAT54-Ada7510"', 'moduleIdRef="%s"' % NEW_ID)
    new = new.replace('/BAT54-Ada7510.fzp"', '/%s.fzp"' % NEW_ID)
    new = new.replace('<property name="part number" value="BAT54-Ada7510" />',
                      '<property name="part number" value="%s" />' % NEW_ID)
    if NEW_ID not in new or "BAT54-Ada7510" in new:
        raise SystemExit("换件没换干净 ✗（还残留旧 id）")
    text = text[:ms[0].start()] + new + text[ms[0].end():]

    k = text.rindex("</instances>")
    # ★ 折线（3 段）：从 **pad2 自己的孔**出发 → 抬到 `y=45` 的空档 → 横穿 → 落到 `BR+` 总线 ✓
    text = (text[:k]
            + polywire(MI_W, MI_W + 1, MI_W + 2, JMP[0], JMP[1], LANE_Y, C_BR)
            + text[k:])

    bm = re.search(r'<instance [^>]*moduleIdRef="Breadboard-[^"]*"[^>]*>.*?</instance>', text, re.S)
    bblk = bm.group(0)
    hv = re.search(r"<breadboardView[^>]*>.*?</breadboardView>", bblk, re.S)
    bv = hv.group(0)
    nv = bv
    for hole, mi, cid in ((JMP[0], MI_W, "connector0"), (JMP[1], MI_W, "connector1")):
        decl = ('<connect connectorId="%s" modelIndex="%d" layer="breadboardWire"/>' % (cid, mi))
        anchor = 'connectorId="%s" layer="breadboardbreadboard"' % hole
        if anchor in nv:
            j = nv.index("<connects>", nv.index(anchor)) + len("<connects>")
            nv = nv[:j] + decl + nv[j:]
            print("  ＋孔 %s 追加声明 ✓" % hole)
        else:
            j = nv.rindex("</connectors>")
            nv = (nv[:j]
                  + ('            <connector connectorId="%s" layer="breadboardbreadboard">'
                     '<geometry x="0" y="0"/><connects>%s</connects></connector>\n        '
                     % (hole, decl))
                  + nv[j:])
            print("  ＋孔 %s 新建声明 ✓" % hole)
    text = text.replace(bv, nv)

    # ★ 内嵌件也要换 ✓（否则 `.fzz` 里还是旧 `BAT54-Ada7510` 的 fzp/svg ⇒ 换台机器打开会缺件 ✗）
    keep, dropped = [], []
    for info, data in items:
        fn = info.filename
        if fn == "part.%s.fzp" % OLD_ID or (fn.startswith("svg.") and ".%s_" % OLD_ID in fn):
            dropped.append(fn)
            continue
        keep.append((info, data))
    pz = zipfile.ZipFile(PART_ZIP)
    added = []
    for n2 in pz.namelist():
        if n2.startswith("svg.") or n2.startswith("part."):
            zi = zipfile.ZipInfo(n2, date_time=(2026, 12, 14, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            keep.append((zi, pz.read(n2)))
            added.append(n2)
    print("  －内嵌旧件 %d 个、＋新件 %d 个 ✓" % (len(dropped), len(added)))

    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
        for info, data in keep:
            if info.filename == name:
                data = text.encode("utf-8")
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zo.writestr(zi, data)

    print("✓ `D4`：BAT54（KL1）→ **BAT54C（KL3）**；pad1=A1→`RC` ✓、pad3=K→`5V` ✓、pad2=**A2**")
    print("✓ 加跳线 %s → %s（`BR+`）⇒ `BR+` 也被钳在 5 V+Vf ≈ 5.3 V" % JMP)
    print("⇒ 写出 %s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
