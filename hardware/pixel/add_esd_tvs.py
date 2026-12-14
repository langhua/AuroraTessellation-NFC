# -*- coding: utf-8 -*-
r"""台架图 **110 → 111**：加 3 颗 **ESD / 瞬态钳位（双向 TVS）**（2026-12-14 ✓）

用法: py -3.13 add_esd_tvs.py <in.fzz> <out.fzz>

★ 背景（见 `README.md` §71.9）：这块板子**原来没有任何 ESD 器件**。三处最该加：
  · `D5`：`5V` 轨 ↔ `GND` 轨   —— 保护整条 5 V（MCU / LED / `D4` 的钳位落点）
  · `D6`：`5V_IN` ↔ `GND`     —— **保住 `CH213` 的 5.5 V 上限**（`VI+` 就在它旁边）
  · `D7`：`SWIO` ↔ `GND`      —— MCU 上**唯一裸着的信号脚**（`TP1` 不在这张图上）

★ 落点（都是"**相邻两个孔**"，因为库里那颗 `TVS-Ada2P` 的两孔正好 100 mil）：

| 件 | 脚 1 | 脚 2 | 接线 |
|---|---|---|---|
| `D5` | `pin62J`（col62 下半 bus） | `pin63J`（col63 下半 bus） | 两根跳线：`pin62I`→`pin62Y`(5V 轨)、`pin63I`→`pin63Z`(GND 轨) |
| `D6` | `pin59H`（= `U2.GND` 那条 bus） | `pin60H`（= `U2.VI+` = `5V_IN`） | **零跳线**，就贴在 `CH213` 旁边 ✓ |
| `D7` | `pin24B`（col24 上半 bus） | `pin25B`（col25 上半 bus = `U1.SWIO` ✓） | 一根直连跳线 `pin24A → pin24X`（X 轨 = GND） |

★ 本体为什么不会盖住别人的孔：新件（`svg/_adapters/ada2p.py`）把**本体画在孔的上方**，
  5.08 × 7.62 mm ⇒ 插进去后本体落在**两排孔中间的空档**里（0.5–5.8 mil 当量）✓
  ⇒ `audit_layout` ④（孔在本体下）不新增 ✓

★ 为什么用**双向** TVS：脚 1/2 不分极性 ⇒ 台架插反也不会把 5 V 短到地 ✓（ESD 有正有负，双向本来合适）
"""
import io
import re
import sys
import zipfile

sys.path.insert(0, r'F:\git\fritzing-parts-langhua\tools')
import bb_compare as BC                                          # noqa: E402

MODULE = "TVS-Ada2P"
FZP = "C:/Users/huaru/Documents/Fritzing/parts/user/TVS-Ada2P.fzp"
PART_ZIP = r"F:\git\fritzing-parts-langhua\fzpz\TVS-Ada2P.fzpz"
C_BOARD = "5785"
SCALE = 0.09                      # svg 单位(1/1000 in) → sketch 单位(1/90 in)
PIN = {"connector0": (50.0, 50.0), "connector1": (150.0, 50.0)}   # 5.08×2.54 mm 载板：孔心在板中线

# 位号 → (脚 1 孔, 脚 2 孔)
#   ⚠ **脚 1 永远是"左边那个焊盘"**（丝印 `1` 那侧、画着阴极带）—— 零件的两孔在 svg 里是
#     `x=50` 与 `x=150`（不可镜像），所以"脚 1 朝哪个孔"由**孔对的位置**决定，不能靠交换元组 ✓
#     · `D5`：`pin62J`(左) → 跳去 Y 轨 = `5V` ✓ ⇒ 脚 1 = 热侧
#     · `D6`：`pin59H`(左) = `U2.GND` ⇒ **脚 1 = GND 侧**（另一头 `pin60H` = `5V_IN`）
#     · `D7`：`pin24B`(左, 跳去 X 轨 = `GND`) ⇒ **脚 1 = GND 侧**（另一头 `pin25B` = `U1.SWIO`）
#   ⇒ 用**双向**件（`PESD5V0S1BA`）时无所谓 ✓；
#     用**单向**件（`D7` 的 `TPD1E05U06`）时**必须让器件的阴极（`I/O` 端）朝 `SWIO`** ⇒
#     实物把载板**转 180° 插**（或焊的时候反过来焊）⚠ 插反 ⇒ `SWIO` 被正向钳到 ≈0.7 V ✗
PLACE = {"D5": ("pin62J", "pin63J"),
         "D6": ("pin59H", "pin60H"),
         "D7": ("pin24B", "pin25B")}

# 实物料号（**按漏电/结电容选**，手册值见 README §9c ✓ 2026-12-14 用户定"按推荐改"）
#   · 轨上：`PESD5V0S1BA`（SOD-323，双向，35 pF，5 nA typ / 100 nA max，130 W / 12 A）
#   · 信号脚：`TPD1E05U06`（SOD-523，单向，0.42 pF，0.01 nA typ / 10 nA max）
#   ⚠ 原来是 `SMAJ5.0CA` —— 漏电 max 1600 µA（比 R6 的 2 µA 大 3 个数量级）、Cj ≈1–2 nF
#     ⇒ 吃掉无源感应的能量、还会把 1 MHz 的 SWIO 抹平 ✗（111 → 112 就为换这个）
MPN = {"D5": "PESD5V0S1BA", "D6": "PESD5V0S1BA", "D7": "TPD1E05U06"}

# 跳线：(孔A, 孔B, 中间拐点[(x,y)…], 颜色)
#   ★ 两个实测坑 ✗（2026-12-14）：
#     ① **导轨孔只到 3…61 列** —— `pin62Y`/`pin63Z` 在板子 fzp 里**不存在**（我按坐标算得出来、图上也画得出，
#        但 `bb_probe` 只认 fzp 里的孔 ⇒ D5 会报"孤立" ✗）⇒ 只能落到 `pin60Y` / `pin58Z`（都空闲 ✓）
#     ② 跳线的**第一段不能沿本列走** —— 会从自己那颗脚压过去（`audit_layout` ② 遮挡接线孔 ✗）
#        ⇒ 先横向挪到**列与列之间的空档**（x=544.5 / 553.5，离孔心 4.5 单位），再竖直走 ✓
LANES = [("pin62I", "pin60Y", [(544.5, 72.0), (544.5, 50.0), (522.0, 50.0)], "#cc1414"),
         ("pin63I", "pin58Z", [(553.5, 72.0), (553.5, 44.0), (504.0, 44.0)], "#404040"),
         ("pin24A", "pin24X", [], "#8a2be2")]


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


def tvs_instance(title, mi, ox, oy, h1, h2, mpn):
    conns = "".join(
        '                    <connector connectorId="%s" layer="breadboard">\n'
        '                        <geometry x="0" y="0"/>\n'
        '                        <connects><connect connectorId="%s" modelIndex="%s" '
        'layer="breadboardbreadboard"/></connects>\n'
        '                    </connector>\n' % (cid, hole, C_BOARD)
        for cid, hole in (("connector0", h1), ("connector1", h2)))
    return ('        <instance moduleIdRef="%s" modelIndex="%d" path="%s">\n'
            '            <title>%s</title>\n'
            '            <property name="part number">%s</property>\n'
            '            <views>\n'
            '                <breadboardView layer="breadboard">\n'
            '                    <geometry z="2.6" x="%s" y="%s"/>\n'
            '                    <connectors>\n%s                    </connectors>\n'
            '                </breadboardView>\n'
            '            </views>\n'
            '        </instance>\n'
            % (MODULE, mi, FZP, title, mpn, num(ox), num(oy), conns))


def main(argv):
    src, out = argv[0], argv[1]
    zin = zipfile.ZipFile(io.BytesIO(open(src, "rb").read()))
    name = [n for n in zin.namelist() if n.endswith(".fz")][0]
    text = zin.read(name).decode("utf-8")

    boff = BC.board_off(src, quiet=True)
    need = set()
    for h1, h2 in PLACE.values():
        need |= {h1, h2}
    for a, b, _, _ in LANES:
        need |= {a, b}
    hx = {h: BC.hole_xy(h, boff) for h in need}

    mi = max(int(v) for v in re.findall(r'modelIndex="(\d+)"', text)) + 1
    print("板位偏移 %s；新 modelIndex 从 %d 起" % (boff, mi))

    parts, decl = [], []
    for title, (h1, h2) in PLACE.items():
        ox = hx[h1][0] - PIN["connector0"][0] * SCALE
        oy = hx[h1][1] - PIN["connector0"][1] * SCALE
        ex = (ox + PIN["connector1"][0] * SCALE, oy + PIN["connector1"][1] * SCALE)
        err = max(abs(ex[0] - hx[h2][0]), abs(ex[1] - hx[h2][1]))
        print("   %-3s %-7s ＋ %-7s ⇒ origin (%.3f, %.3f)；脚2 算得 (%.3f, %.3f) 差 %.3f %s"
              % (title, h1, h2, ox, oy, ex[0], ex[1], err, "✓" if err < 0.02 else "✗"))
        parts.append(tvs_instance(title, mi, ox, oy, h1, h2, MPN[title]))
        decl.append((h1, '<connect connectorId="connector0" modelIndex="%d" layer="breadboard"/>'
                     % mi))
        decl.append((h2, '<connect connectorId="connector1" modelIndex="%d" layer="breadboard"/>'
                     % mi))
        mi += 1

    wires = []
    for a, b, bends, color in LANES:
        pts = [hx[a]] + list(bends) + [hx[b]]
        mi0 = mi
        for i in range(len(pts) - 1):
            end_a = ("hole", a) if i == 0 else ("wire", mi - 1)
            end_b = ("hole", b) if i == len(pts) - 2 else ("wire", mi + 1)
            wires.append(wire(mi, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                              color, end_a, end_b))
            mi += 1
        decl.append((a, '<connect connectorId="connector0" modelIndex="%d" '
                        'layer="breadboardWire"/>' % mi0))
        decl.append((b, '<connect connectorId="connector1" modelIndex="%d" '
                        'layer="breadboardWire"/>' % (mi - 1)))
        print("   %s → %s 走 %d 段（W%d..%d）✓" % (a, b, len(pts) - 1, mi0, mi - 1))

    k = text.rindex("</instances>")
    text = text[:k] + "".join(parts) + "".join(wires) + text[k:]
    print("  加 3 颗 %s ＋ %d 段跳线 ✓" % (MODULE, len(wires)))

    bm = re.search(r'<instance [^>]*moduleIdRef="Breadboard-[^"]*"[^>]*>.*?</instance>', text, re.S)
    blk = bm.group(0)
    nb = blk
    for hole, d in decl:
        anchor = 'connectorId="%s" layer="breadboardbreadboard"' % hole
        if anchor in nb:
            j = nb.index("<connects>", nb.index(anchor)) + len("<connects>")
            nb = nb[:j] + d + nb[j:]
            print("  ＋孔 %-7s 追加声明 ✓" % hole)
        else:
            j = nb.rindex("</connectors>")
            nb = (nb[:j]
                  + ('                        <connector connectorId="%s" '
                     'layer="breadboardbreadboard">\n'
                     '                            <geometry x="0" y="0"/>\n'
                     '                            <connects>%s</connects>\n'
                     '                        </connector>\n' % (hole, d))
                  + nb[j:])
            print("  ＋孔 %-7s 新建声明 ✓" % hole)
    text = text.replace(blk, nb, 1)

    items = [(i, zin.read(i.filename)) for i in zin.infolist()]
    have = set(i.filename for i, _ in items)
    pz = zipfile.ZipFile(PART_ZIP)
    added = []
    for n2 in pz.namelist():
        if (n2.startswith("svg.") or n2.startswith("part.")) and n2 not in have:
            zi = zipfile.ZipInfo(n2, date_time=(2026, 12, 14, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            items.append((zi, pz.read(n2)))
            added.append(n2)
    print("  内嵌 %s 的 %d 个文件 ✓" % (MODULE, len(added)))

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
