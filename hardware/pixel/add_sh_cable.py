# -*- coding: utf-8 -*-
r"""建 **SH1.0-3P 双头端子线**元件（fzpz）＋ 把主板 `J3` ↔ 节点 `N_J1` 的三根手画线换成一个「线」元件。

用法: `py -X utf8 add_sh_cable.py <in.fzz> <out.fzz>`

- 元件 `SH1.0-3P-cable`：6 个脚 = 插头 A 的 1/2/3（connector0..2）＋ 插头 B 的 1/2/3（connector3..5），
  fzp 里用 `<buses>` 把 A_i 和 B_i 内部连起来（= 现实里就是一根线 ✓）
- 图上：电连接点（connector 锚点，看不见）= J3 的三个脚（(423,81)(432,81)(441,81)）、
  N_J1 的三个脚（(497,483)(506,483)(515,483)）⇒ 实例 geometry = (393, 41)
  （SVG 里 A 锚点在 (30,40)(39,40)(48,40)、B 锚点在 (104,442)(113,442)(122,442)）
- ★ 插头图形画在 `J3` / `N_J1` 的卡座上（socket），不是压在排线孔上
- 把旧的三根手画线（`Wire200000000..008` 共 9 段）删掉、`<connect>` 清干净
- ★ 2026-12-21 18:1x：画面参数都提到下面 `PARAMS` 里（改完重跑）；同时写进 fzp 的 `<properties>`
  ⇒ 在 Fritzing 指示栏里能**看到**这几个值（注意：原版 Fritzing 里自定义属性是**只读**的）
"""
import io, os, re, sys, zipfile

PART_ID = "SH1.0-3P-cable"
LIB_FZPZ = r"F:\git\fritzing-parts-langhua\fzpz"
W, H = 150, 470                 # sketch 单位（1 单位 = 1/90 in = 0.282222 mm）
MMU = 25.4 / 90.0
OLD_WIRES = ["20000000%d" % i for i in range(9)]
J3_MI, NJ1_MI = "90024005", "190012715"

# ── 画面参数（★ 要改就改这里；改完重跑脚本 + 重新发布）────────────────────────
PARAMS = {
    "plug_w": 19.0,          # 插头宽（= SH1.0-3P 插座开口；插座实测 ≈ 20，绿板 27）
    "plug_h": 9.5,           # 插头厚
    "dot_r": 1.3,            # 插头里那 3 个触点
    "wire_w": 2.2,           # 导线线宽
    "wire_gap": 5.0,         # 三根线的间距
    "curve_hi": 190.0,       # 贝塞尔第 1 个控制点 y
    "curve_lo": 250.0,       # 贝塞尔第 2 个控制点 y
    "colors": ("#e03030", "#1a1a1a", "#f0d000"),   # 红 / 黑 / 黄
}
# 两个插头（卡座）的中心（svg 坐标）：J3 的卡座在 (39.5, 13.3)、N_J1 的在 (113.5, 415.3)
SOCKET_A = (39.5, 13.3)
SOCKET_B = (113.5, 415.3)

FZP = """<?xml version="1.0" encoding="UTF-8"?>
<module fritzingVersion="1.0.3" moduleId="%(id)s">
 <version>1</version>
 <author>langhua</author>
 <title>1.0mm 3P double-ended cable (SH1.0-3P)</title>
 <label>W</label>
 <date>2026-12-21</date>
 <tags><tag>cable</tag><tag>SH1.0</tag><tag>3P</tag><tag>jumper</tag></tags>
 <properties>
  <property name="family">cable</property>
  <property name="series">SH1.0</property>
  <property name="part number">SH1.0-3P-cable</property>
  <property name="pitch">1mm</property>
  <property name="pins">3</property>
%(props)s
 </properties>
 <description>SH1.0 1mm 3P double-ended cable harness: plug A = connector0..2, plug B = connector3..5 (A_i and B_i are the same wire).</description>
 <views>
  <iconView><layers image="icon/%(id)s_icon.svg"><layer layerId="icon"/></layers></iconView>
  <breadboardView><layers image="breadboard/%(id)s_breadboard.svg"><layer layerId="breadboard"/></layers></breadboardView>
 </views>
 <connectors>
%(conn)s
 </connectors>
 <buses>
%(bus)s
 </buses>
</module>
"""

CONN = """  <connector id="connector%(i)d" name="%(nm)s" type="male">
   <description>%(desc)s</description>
   <views><breadboardView><p layer="breadboard" svgId="connector%(i)dpin"/></breadboardView></views>
  </connector>"""

BUS = """  <bus id="w%(i)d">
   <nodeMember connectorId="connector%(i)d"/>
   <nodeMember connectorId="connector%(b)d"/>
  </bus>"""

SVG = """<?xml version="1.0" encoding="utf-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="%(w).4fmm" height="%(h).4fmm" viewBox="0 0 %(W)d %(H)d">
 <g id="%(layer)s">
%(wires)s
%(plugs)s
%(anchors)s
 </g>
</svg>
"""


def _plug(cx, cy, p):
    x, y = cx - p["plug_w"] / 2.0, cy - p["plug_h"] / 2.0
    iw, ih = p["plug_w"] - 5.0, p["plug_h"] - 4.5
    ix, iy = x + 2.5, y + 2.3
    d = p["wire_gap"]
    dots = "".join(
        '  <circle cx="%.1f" cy="%.1f" r="%g" fill="#c9a227"/>\n' % (cx + (i - 1) * d, cy, p["dot_r"])
        for i in range(3))
    return ('  <rect x="%g" y="%.1f" width="%g" height="%g" rx="2.2" fill="#f4f4ef" stroke="#8a8a8a" stroke-width="1"/>\n'
            '  <rect x="%.1f" y="%.1f" width="%g" height="%g" rx="1.4" fill="#e6e2d2" stroke="#b9b3a0" stroke-width="0.6"/>\n'
            % (x, y, p["plug_w"], p["plug_h"], ix, iy, iw, ih)) + dots


def svg_body(p, layer):
    ax, ay = SOCKET_A
    bx, by = SOCKET_B
    gap = p["wire_gap"]
    y0 = ay + p["plug_h"] / 2.0            # 从插头 A 的下沿出来
    y1 = by - p["plug_h"] / 2.0            # 进插头 B 的上沿
    wires = ""
    for i, col in enumerate(p["colors"]):
        dx = (i - 1) * gap
        wires += ('  <path d="M%.1f,%.1f C%.1f,%g %.1f,%g %.1f,%.1f" fill="none" stroke="%s" '
                  'stroke-width="%g" stroke-linecap="round"/>\n'
                  % (ax + dx, y0, ax + dx, p["curve_hi"], bx + dx, p["curve_lo"], bx + dx, y1,
                     col, p["wire_w"]))
    plugs = _plug(ax, ay, p) + _plug(bx, by, p)
    anchors = "".join(
        '  <circle id="connector%dpin" cx="%g" cy="%g" r="1" fill="none" stroke="none"/>\n'
        % (i, 30 + 9 * (i % 3), 40 if i < 3 else 442) for i in range(6))
    return SVG % {"w": W * MMU, "h": H * MMU, "W": W, "H": H, "layer": layer,
                  "wires": wires, "plugs": plugs, "anchors": anchors}


def fzp_text(p):
    conns, buses, props = [], [], []
    for i in range(6):
        plug, num = ("A", i + 1) if i < 3 else ("B", i - 2)
        conns.append(CONN % {"i": i, "nm": "%d%s" % (num, plug),
                             "desc": "plug %s pin %d" % (plug, num)})
    for i in range(3):
        buses.append(BUS % {"i": i, "b": i + 3})
    props.append('  <property name="plug size">%g x %g</property>' % (p["plug_w"], p["plug_h"]))
    props.append('  <property name="wire width">%g</property>' % p["wire_w"])
    props.append('  <property name="wire colors">red / black / yellow</property>')
    return FZP % {"id": PART_ID, "conn": "\n".join(conns), "bus": "\n".join(buses),
                  "props": "\n".join(props)}


def write_fzpz(path, p):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("part.%s.fzp" % PART_ID, fzp_text(p).encode("utf-8"))
        z.writestr("svg.breadboard.%s_breadboard.svg" % PART_ID, svg_body(p, "breadboard").encode("utf-8"))
        z.writestr("svg.icon.%s_icon.svg" % PART_ID, svg_body(p, "icon").encode("utf-8"))
    print("fzpz:", path)


def inst_block(mi):
    conns = {
        "connector0": [(0, J3_MI)], "connector1": [(1, J3_MI)], "connector2": [(2, J3_MI)],
        "connector3": [(0, NJ1_MI)], "connector4": [(1, NJ1_MI)], "connector5": [(2, NJ1_MI)],
    }
    blocks = []
    for cid in ("connector0", "connector1", "connector2", "connector3", "connector4", "connector5"):
        links = "\n".join(
            '    <connect connectorId="connector%d" modelIndex="%s" layer="breadboard"/>' % (tc, tm)
            for tc, tm in conns[cid])
        blocks.append(
            '<connector connectorId="%s" layer="breadboard">\n'
            '    <geometry x="0" y="0"/>\n'
            '    <connects>\n%s\n    </connects>\n'
            '   </connector>' % (cid, links))
    return ('<instance moduleIdRef="%s" modelIndex="%d" path="C:/Users/huaru/Documents/Fritzing/parts/user/%s.fzp">\n'
            '  <title>W_CABLE</title>\n'
            '  <views>\n'
            '   <breadboardView layer="breadboard">\n'
            '    <geometry z="3.6" x="393" y="41"/>\n'
            '    <connectors>\n%s\n    </connectors>\n'
            '   </breadboardView>\n'
            '  </views>\n'
            ' </instance>') % (PART_ID, mi, PART_ID, "\n   ".join(blocks))


def main(argv):
    src, out = argv[0], argv[1]
    write_fzpz(os.path.join(LIB_FZPZ, PART_ID + ".fzpz"), PARAMS)
    z = zipfile.ZipFile(src)
    fzname = [n for n in z.namelist() if n.endswith(".fz")][0]
    t = z.read(fzname).decode("utf-8")

    # ① 删旧的三根手画线（9 段）
    for mi in OLD_WIRES:
        m = re.search(r'<instance\b[^>]*modelIndex="%s"[^>]*>.*?</instance>\s*' % mi, t, re.S)
        if not m:
            raise SystemExit("找不到旧线 %s" % mi)
        t = t[:m.start()] + t[m.end():]
        t = re.sub(r'\n?\s*<connect connectorId="connector\d" modelIndex="%s"[^>]*?/>' % mi, "", t)

    # ② 新元件 modelIndex
    new_mi = None
    for cand in range(200000060, 200000200):
        if 'modelIndex="%d"' % cand not in t:
            new_mi = cand
            break

    # ③ 加实例
    k = t.rfind("</instance>") + len("</instance>")
    t = t[:k] + "\n  " + inst_block(new_mi) + t[k:]

    # ④ 反过来：J3 / N_J1 的 connector0..2 里各追一条「接到线」
    for host_mi in (J3_MI, NJ1_MI):
        m = re.search(r'<instance\b[^>]*modelIndex="%s"[^>]*>.*?</instance>' % host_mi, t, re.S)
        blk = m.group(0)
        nb = blk
        for i in range(3):
            pat = re.compile(r'(<connector connectorId="connector%d"[^>]*>\s*<geometry[^>]*/>\s*<connects>)(.*?)(</connects>)' % i, re.S)
            mm = pat.search(nb)
            if not mm:
                raise SystemExit("找不到 %s 的 connector%d" % (host_mi, i))
            cable_cid = i if host_mi == J3_MI else i + 3
            nb = (nb[:mm.end(2)] +
                  '\n    <connect connectorId="connector%d" modelIndex="%d" layer="breadboard"/>' % (cable_cid, new_mi) +
                  nb[mm.end(2):])
        t = t.replace(blk, nb, 1)

    zo = zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED)
    for n in z.namelist():
        if n == fzname:
            zo.writestr(n, t.encode("utf-8"))
        else:
            zo.writestr(n, z.read(n))
    zo.close()
    print("写出", out, "（线元件 modelIndex=%d）" % new_mi)


if __name__ == "__main__":
    main(sys.argv[1:])