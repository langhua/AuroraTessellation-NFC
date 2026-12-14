# -*- coding: utf-8 -*-
r"""把 **`CH213`（3 脚理想二极管）** 画进台架图：**串在电源入口**（2026-12-14 用户定 ✓）

用法: py -3.13 -u add_ch213_ideal_diode.py <in.fzz> <out.fzz>

★ 为什么要这一颗 ✗（见 README §七十一.7/8b/8c/8d）：
  `D4`（`BAT54C`）只把 `RC` 与 `BR+` **钳**到 5 V，防不了"板内 5 V 倒灌回电源" ✗；
  串联肖特基能挡但掉 0.3–0.4 V（读数偏小 ≈7%）⇒ 用 `CH213`（17 mV @200 mA、反向漏 0.01 µA）✓

★ 电气上做了什么（**唯一动了网表的地方**）：
  原来 `5V` 是一个网：`J1.1` ＋ `J2.1` ＋ 板内（`U1.VDD`/`C2`/`LED2.VDD`/`D4.K`/`R2`/`LINK1.5V`/Y 轨），
  两者之间只靠**一根**跳线 `Wire90015710`（`pin33H` ↔ `pin36H`）连着 ✓
  ⇒ 删掉那根，改由 `CH213` 从中间过：
```
   J1.1 ┐                          ┌ 板内 5V（Y 轨 / U1.VDD / D4.K …）
   J2.1 ┴─(bus39A-E = 5V_IN)─[3 VI+] CH213 [2 VO-]─(bus58J..F)─ Y 轨
                                    [1 GND]─(bus60J..F)─ Z 轨
```
  ⇒ `J1`↔`J2` 的 5 V **仍然直通**（还能继续串下一块灯板 ✓），倒灌只挡在"外部 → 板"这一侧 ✓

★ 落点为什么是 **行 F、列 58/59/60**（一个孔都不动别人的 ✓，2026-12-14 用 `part_box` 量出来的）：
  · `CH213` 的脚序是**丝印左→右 = 2 3 1** ⇒ 左=**VO−(connector1)**、中=**VI+(connector2)**、右=**GND(connector0)**
  · 右边那块被两个模块本体占着：`LINK1`（WCH-LinkE）盖 **43–49 列**、`LA0`（nanoDLA）盖 **51–57 列**
    ⇒ 孔落在框内就"物理插不进"✗ ⇒ 只能取 **58/59/60**（三列全在框外 ✓）
  · 行 F：58/59/60 三孔全空 ✓；本体朝下盖住 E/D 行的 58–60 列 —— 那两行列内**没有插脚也没导线端点** ✓
  · 导线从**本体上方**那几行（J/I/H/G）出脚：`bus58J..F` 等总线在那里全空 ✓（物理上也插得进 ✓）

★ 单位换算（`_PINS` 是 CH213 面包板 svg 里的脚心，单位 = 1/1000 in；草图单位 = 1/90 in）：
  `偏移 = svg脚心 × 0.09` ⇒ VO−(50.03,306.77)→(4.5027,27.609)、VI+(150.03,306.67)→(13.5027,27.6003)、
  GND(250.03,306.77)→(22.5027,27.609)（与 `D4` 同口径 ✓ —— 它的 `47.6378×0.09=4.2874` 正好对上）
"""
import io
import math
import re
import sys
import zipfile

sys.path.insert(0, r'F:\git\fritzing-parts-langhua\tools')
import bb_compare as BC                                          # noqa: E402  孔位尺子只认这一份 ✓

TITLE = "U2"
MODULE = "CH213"
FZP = "C:/Users/huaru/Documents/Fritzing/parts/user/CH213.fzp"
PART_ZIP = r"F:\git\fritzing-parts-langhua\fzpz\CH213.fzpz"   # 内嵌用（自包含 ✓）

PIN = {"connector1": (50.03, 306.77),      # VO−（左）
       "connector2": (150.03, 306.67),     # VI+（中）
       "connector0": (250.03, 306.77)}     # GND（右）
SCALE = 0.09

H_VO, H_VI, H_GND = "pin58F", "pin59F", "pin60F"          # 三只脚插的孔
BUS_VO, BUS_VI, BUS_GND = "pin58J", "pin59J", "pin60J"    # 导线从总线上方那几行出脚
RAIL_5V, RAIL_GND = "pin58Y", "pin60Z"                    # 板内 5V（Y 轨）/ GND（Z 轨）
EXT_HOLE = "pin39D"                                       # 外部 5V：bus39A-E = J2.1 那一竖
LANE_Y = 52.0                                             # 走线通道：Y 轨(36) 与 J 行(63) 之间
LANE_X = 355.5                                            # 下行通道：LED2 本体右边(345.1)与 41 列(351)之间
HOOK_Y = 140.0                                            # 拐进 pin39D 前的那一横：D 行(135) 与 C 行(144) 之间
C_BOARD = "5785"
OLD_BRIDGE = "90015710"      # pin33H ↔ pin36H（板内 5V ↔ J1/J2 的 5V）⇒ 删掉，改走 CH213
C_5V = "#cc1414"
C_5V_IN = "#e07b00"
C_GND = "#404040"

CONN_OF_HOLE = {H_VO: "connector1", H_VI: "connector2", H_GND: "connector0"}


def num(v):
    return ("%.6f" % v).rstrip("0").rstrip(".")


def wire(mi, ax, ay, bx, by, color, end_a, end_b):
    """一段导线：end = ('hole', <孔名>) 或 ('wire', <modelIndex>)"""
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


def main(argv):
    src, out = argv[0], argv[1]
    zin = zipfile.ZipFile(io.BytesIO(open(src, "rb").read()))
    name = [n for n in zin.namelist() if n.endswith(".fz")][0]
    text = zin.read(name).decode("utf-8")

    boff = BC.board_off(src, quiet=True)
    holes = (H_VO, H_VI, H_GND, BUS_VO, BUS_VI, BUS_GND, RAIL_5V, RAIL_GND, EXT_HOLE)
    hx = {h: BC.hole_xy(h, boff) for h in holes}
    print("孔位（板位偏移 %s）：" % (boff,))
    for h in holes:
        print("   %-7s %s" % (h, hx[h]))

    off = {c: (x * SCALE, y * SCALE) for c, (x, y) in PIN.items()}
    origin = (hx[H_VO][0] - off["connector1"][0], hx[H_VO][1] - off["connector1"][1])
    for c, h in (("connector2", H_VI), ("connector0", H_GND)):
        p = (origin[0] + off[c][0], origin[1] + off[c][1])
        err = math.hypot(p[0] - hx[h][0], p[1] - hx[h][1])
        print("   %-11s 算得 (%.3f, %.3f) / 目标 %s %s ⇒ 差 %.3f %s"
              % (c, p[0], p[1], h, hx[h], err, "✓" if err < 0.05 else "✗"))

    mi = max(int(v) for v in re.findall(r'modelIndex="(\d+)"', text)) + 1
    print("  新件 modelIndex = %d；导线 %d..%d" % (mi, mi + 1, mi + 5))

    n_ref = len(re.findall(r'modelIndex="%s"' % OLD_BRIDGE, text))
    old_inst = re.search(r'[ \t]*<instance\b[^>]*modelIndex="%s".*?</instance>\s*' % OLD_BRIDGE,
                         text, re.S)
    if not old_inst:
        raise SystemExit("找不到旧桥线 Wire%s ✗" % OLD_BRIDGE)
    text = text[:old_inst.start()] + text[old_inst.end():]
    text = re.sub(r'[ \t]*<connect [^>]*modelIndex="%s"[^>]*/>\s*' % OLD_BRIDGE, "", text)
    print("  删掉 Wire%s（原引用 %d 处）✓" % (OLD_BRIDGE, n_ref))

    conns = []
    for hole, cid in CONN_OF_HOLE.items():
        conns.append('                    <connector connectorId="%s" layer="breadboard">\n'
                     '                        <geometry x="0" y="0"/>\n'
                     '                        <connects><connect connectorId="%s" modelIndex="%s" '
                     'layer="breadboardbreadboard"/></connects>\n'
                     '                    </connector>\n' % (cid, hole, C_BOARD))
    inst = ('        <instance moduleIdRef="%s" modelIndex="%d" path="%s">\n'
            '            <title>%s</title>\n'
            '            <views>\n'
            '                <breadboardView layer="breadboard">\n'
            '                    <geometry z="2.6" x="%s" y="%s"/>\n'
            '                    <connectors>\n%s                    </connectors>\n'
            '                </breadboardView>\n'
            '            </views>\n'
            '        </instance>\n'
            % (MODULE, mi, FZP, TITLE, num(origin[0]), num(origin[1]), "".join(conns)))
    k = text.rindex("</instances>")
    text = text[:k] + inst + text[k:]
    print("  加件 %s（%s）@ (%.3f, %.3f) ✓" % (TITLE, MODULE, origin[0], origin[1]))

    # 号先排好：VO−=+1、GND=+2、VI+ 五段=+3..+7
    w = {"vo": mi + 1, "gnd": mi + 2,
         "vi1": mi + 3, "vi2": mi + 4, "vi3": mi + 5, "vi4": mi + 6, "vi5": mi + 7}
    parts = [
        wire(w["vo"], hx[BUS_VO][0], hx[BUS_VO][1], hx[RAIL_5V][0], hx[RAIL_5V][1], C_5V,
             ("hole", BUS_VO), ("hole", RAIL_5V)),
        wire(w["gnd"], hx[BUS_GND][0], hx[BUS_GND][1], hx[RAIL_GND][0], hx[RAIL_GND][1], C_GND,
             ("hole", BUS_GND), ("hole", RAIL_GND)),
        wire(w["vi1"], hx[BUS_VI][0], hx[BUS_VI][1], hx[BUS_VI][0], LANE_Y, C_5V_IN,
             ("hole", BUS_VI), ("wire", w["vi2"])),
        wire(w["vi2"], hx[BUS_VI][0], LANE_Y, LANE_X, LANE_Y, C_5V_IN,
             ("wire", w["vi1"]), ("wire", w["vi3"])),
        wire(w["vi3"], LANE_X, LANE_Y, LANE_X, HOOK_Y, C_5V_IN,
             ("wire", w["vi2"]), ("wire", w["vi4"])),
        wire(w["vi4"], LANE_X, HOOK_Y, hx[EXT_HOLE][0], HOOK_Y, C_5V_IN,
             ("wire", w["vi3"]), ("wire", w["vi5"])),
        wire(w["vi5"], hx[EXT_HOLE][0], HOOK_Y, hx[EXT_HOLE][0], hx[EXT_HOLE][1], C_5V_IN,
             ("wire", w["vi4"]), ("hole", EXT_HOLE)),
    ]
    k = text.rindex("</instances>")
    text = text[:k] + "".join(parts) + text[k:]
    print("  加 7 段导线（VO−→Y、GND→Z、VI+→%s 五段折线）✓" % EXT_HOLE)

    bm = re.search(r'<instance [^>]*moduleIdRef="Breadboard-[^"]*"[^>]*>.*?</instance>', text, re.S)
    blk = bm.group(0)
    nb = blk
    decl = [(h, '<connect connectorId="%s" modelIndex="%d" layer="breadboard"/>' % (cid, mi))
            for h, cid in CONN_OF_HOLE.items()]
    decl += [(BUS_VO, '<connect connectorId="connector0" modelIndex="%d" layer="breadboardWire"/>'
              % w["vo"]),
             (RAIL_5V, '<connect connectorId="connector1" modelIndex="%d" layer="breadboardWire"/>'
              % w["vo"]),
             (BUS_GND, '<connect connectorId="connector0" modelIndex="%d" layer="breadboardWire"/>'
              % w["gnd"]),
             (RAIL_GND, '<connect connectorId="connector1" modelIndex="%d" layer="breadboardWire"/>'
              % w["gnd"]),
             (BUS_VI, '<connect connectorId="connector0" modelIndex="%d" layer="breadboardWire"/>'
              % w["vi1"]),
             (EXT_HOLE, '<connect connectorId="connector1" modelIndex="%d" layer="breadboardWire"/>'
              % w["vi5"])]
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
    # ★ 内嵌 `CH213`（part.* ＋ svg.*）⇒ 换台机器打开不缺件 ✓（与 `BAT54C-Ada7510` 同一口径）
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
