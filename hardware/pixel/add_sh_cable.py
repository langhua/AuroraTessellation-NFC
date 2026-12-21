# -*- coding: utf-8 -*-
r"""建 **SH1.0-3P 双头端子线**元件（fzpz）＋ 把主板 `J3` ↔ 节点 `N_J1` 的三根手画线换成一个「线」元件。

用法: `py -X utf8 add_sh_cable.py <in.fzz> <out.fzz>`

- 元件 `SH1.0-3P-cable`：6 个脚 = 插头 A 的 1/2/3（connector0..2）＋ 插头 B 的 1/2/3（connector3..5），
  fzp 里用 `<buses>` 把 A_i 和 B_i 内部连起来（= 现实里就是一根线 ✓）
- 图上：电连接点（connector 锚点，看不见）= J3 的三个脚（(423,81)(432,81)(441,81)）、
  N_J1 的三个脚（(497,483)(506,483)(515,483)）⇒ 实例 geometry = (393, 41)
  （SVG 里 A 锚点在 (30,40)(39,40)(48,40)、B 锚点在 (104,442)(113,442)(122,442)）
- ★ 2026-12-21 18:0x（用户）：**插头要插在插座上**（J3 / N_J1 那颗 `SH-1.0-3P-V` 的白色卡座），
  不是压在排线孔上 ⇒ 插头图形挪到插座那儿：A 在 svg (26..53, 4..26)、B 在 (100..127, 406..428)，
  锚点留在脚位上（透明小圆）
- 把旧的三根手画线（`Wire200000000..008` 共 9 段）删掉、`<connect>` 清干净
"""
import io, os, re, sys, zipfile

PART_ID = "SH1.0-3P-cable"
LIB_FZPZ = r"F:\git\fritzing-parts-langhua\fzpz"
W, H = 150, 470                 # sketch 单位（1 单位 = 1/90 in = 0.282222 mm）
MMU = 25.4 / 90.0
OLD_WIRES = ["20000000%d" % i for i in range(9)]
J3_MI, NJ1_MI = "90024005", "190012715"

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

CONN = """  <connector id="connector%(i)d" name="%(nm)s" type="female">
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
  <path d="M33,18 C33,190 107,250 107,410" fill="none" stroke="#e03030" stroke-width="2.2" stroke-linecap="round"/>
  <path d="M39.5,18 C39.5,190 113.5,250 113.5,410" fill="none" stroke="#1a1a1a" stroke-width="2.2" stroke-linecap="round"/>
  <path d="M46,18 C46,190 120,250 120,410" fill="none" stroke="#f0d000" stroke-width="2.2" stroke-linecap="round"/>
  <rect x="30" y="8.5" width="19" height="9.5" rx="2.2" fill="#f4f4ef" stroke="#8a8a8a" stroke-width="1"/>
  <rect x="32.5" y="10.8" width="14" height="5" rx="1.4" fill="#e6e2d2" stroke="#b9b3a0" stroke-width="0.6"/>
  <circle cx="34.5" cy="13.3" r="1.3" fill="#c9a227"/>
  <circle cx="39.5" cy="13.3" r="1.3" fill="#c9a227"/>
  <circle cx="44.5" cy="13.3" r="1.3" fill="#c9a227"/>
  <rect x="103.5" y="410.5" width="19" height="9.5" rx="2.2" fill="#f4f4ef" stroke="#8a8a8a" stroke-width="1"/>
  <rect x="106" y="412.8" width="14" height="5" rx="1.4" fill="#e6e2d2" stroke="#b9b3a0" stroke-width="0.6"/>
  <circle cx="108" cy="415.3" r="1.3" fill="#c9a227"/>
  <circle cx="113" cy="415.3" r="1.3" fill="#c9a227"/>
  <circle cx="118" cy="415.3" r="1.3" fill="#c9a227"/>
  <circle id="connector0pin" cx="30" cy="40" r="1" fill="none" stroke="none"/>
  <circle id="connector1pin" cx="39" cy="40" r="1" fill="none" stroke="none"/>
  <circle id="connector2pin" cx="48" cy="40" r="1" fill="none" stroke="none"/>
  <circle id="connector3pin" cx="104" cy="442" r="1" fill="none" stroke="none"/>
  <circle id="connector4pin" cx="113" cy="442" r="1" fill="none" stroke="none"/>
  <circle id="connector5pin" cx="122" cy="442" r="1" fill="none" stroke="none"/>
 </g>
</svg>
"""


def fzp_text():
    conns, buses = [], []
    for i in range(6):
        plug, num = ("A", i + 1) if i < 3 else ("B", i - 2)
        conns.append(CONN % {"i": i, "nm": "%d%s" % (num, plug),
                             "desc": "plug %s pin %d" % (plug, num)})
    for i in range(3):
        buses.append(BUS % {"i": i, "b": i + 3})
    return FZP % {"id": PART_ID, "conn": "\n".join(conns), "bus": "\n".join(buses)}


def svg_text(layer):
    return SVG % {"w": W * MMU, "h": H * MMU, "W": W, "H": H, "layer": layer}


def write_fzpz(path):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("part.%s.fzp" % PART_ID, fzp_text().encode("utf-8"))
        z.writestr("svg.breadboard.%s_breadboard.svg" % PART_ID, svg_text("breadboard").encode("utf-8"))
        z.writestr("svg.icon.%s_icon.svg" % PART_ID, svg_text("icon").encode("utf-8"))
    print("fzpz:", path)


def inst_block(mi):
    # 插头 A（connector0..2）→ J3 的 connector0..2；插头 B（connector3..5）→ N_J1 的 connector0..2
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
    write_fzpz(os.path.join(LIB_FZPZ, PART_ID + ".fzpz"))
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