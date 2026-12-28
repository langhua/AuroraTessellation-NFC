# -*- coding: utf-8 -*-
r"""`pixel-node-sch-v200.fzz` —— **节点板原理图**生成器（2026-12-26 新画，骨架版）

口径（用户 2026-12-26 定 ✓）：
  · 只画**节点板**（8×8 用的那块 NFC 场强节点）；**台架专用件不进图**
    ⇒ `LINK1`(WCH-LinkE) / `LA0`(nanoDLA) 丢掉 ✓
  · 4 颗 `TVS-Ada2P`（`PESD5V0S1BA` ×4 = D5..D8）⇒ **1 颗 `TPD4E05U06DQAR`**（D5，4 路共地阵列）
  · `U2` = **`CH213E`**（原来台架上是 `CH213D`；SOT23-3 同脚：1=GND / 2=VO- / 3=VI+）
  · `C4`（190 pF 转接板）⇒ **两颗并联电容 `C4` ＋ `C5`**（190 pF 是面包板上试出来的，PCB 要能配值）
  · `C3`（10 µF 电解）⇒ **PCB 改贴片 MLCC 1206（10 µF/25 V X5R）**（2026-12-28 用户定）；原理图符号同步换无极性 SMD 电容
  · `SWIO` 只留 `TP1` 焊盘（同现在）
  · 位号沿用台架：U1/U2/D3/D4/D5/LED2/L1/C1..C5/R1..R7/J1/J2/TP1..TP3

本文件只做**骨架**：从 `pixel-breadboard118.fzz` 抠出这些实例 → 只留 `schematicView` → 按 `POS` 摆位。
接线在 `route_node_sch.py`（或后续合并进来）。
"""
import copy
import os
import sys
import zipfile
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "pixel-breadboard118.fzz")
VER = sys.argv[1] if len(sys.argv) > 1 else "v201"     # `py make_node_sch.py v200` ⇒ 出 v200
OUT = os.path.join(HERE, "pixel-node-sch-%s.fzz" % VER)

KEEP = ["U1", "U2", "D3", "D4", "L1", "LED2", "C1", "C2", "C3",
        "R1", "R2", "R3", "R4", "R5", "R6", "R7", "J1", "J2", "TP1", "TP2", "TP3"]
CAP_MOD = "C0603_9f24e6d13a8b57c0e92d4f6a1b3c8e70_1-CapacitorModuleID"

# 新加的件：ref -> (moduleId, path, 属性覆盖)
_NEWCAP = (CAP_MOD, CAP_MOD + ".fzp", {"capacitance": "TBD", "voltage": "16V"})
NEW = {
    "C4": _NEWCAP,
    "C5": _NEWCAP,
    "D5": ("TPD4E05U06", "TPD4E05U06.fzp",
           {"part number": "TPD4E05U06DQAR", "package": "USON-10 2.5x1.0 mm"}),
    "SW1": ("MSK12C02", "MSK12C02.fzp",
            {"part number": "MSK12C02", "package": "SMD 8.0x2.85x1.4 mm"}),
    "R8": ("R0603_36137a0f26fc46e91e48eb74468f61a7_1-5BandResistorModuleID",
           "R0603_36137a0f26fc46e91e48eb74468f61a7_1-5BandResistorModuleID.fzp",
           {"resistance": "100", "tolerance": "±1%"}),
    "D9": ("BZT52B5V1", "BZT52B5V1.fzp", {}),
}
PROP_OVERRIDE = {"U2": {"part number": "CH213E"}}

# 2026-12-28：`C3` 在 PCB 改用贴片 MLCC（1206 10 µF/25 V）；原理图符号同步换成
# Fritzing core 的 SMD 多层陶瓷电容（无极性；原理图 svg 与 C0603 同形，pin 仍 c0=GND / c1=5V）。
SWAP = {
    "C3": ("1e1cbd15-a784-4e41-a3e7-fd0ce4380a2cCapacitorModuleID",
           "F:/Program Files/Fritzing/fritzing-parts/core/SMD_multilayer-capacitor_1206.fzp",
           {"family": "Capacitor [bidirectional]",
            "package": "1206 [SMD, multilayer]",
            "capacitance": "10 µF",
            "voltage": "25V",
            "dielectric": "X5R",
            "tolerance": "±20%"}),
    # ★★ 2026-12-28 v201（用户定）：
    #   U1 换 **QFN20**（`CH32V006F8U7`，3x3 mm / 0.4 mm 脚距 / EPAD=VSS）
    #   LED2 换 **WS2812C-2020**（库件 `WS2812B_2020_1`，2.0x2.0 mm；脚名与 1010 版相同 DO/GND/DI/VDD）
    "U1": ("CH32V006F8U7",
           "C:/Users/huaru/Documents/Fritzing/parts/user/CH32V006F8U7.fzp",
           {"family": "WCH RISC-V MCU", "chip": "CH32V006", "pins": "20",
            "part number": "CH32V006F8U7", "package": "QFN20"}),
    "LED2": ("WS2812B_2020_1",
             "C:/Users/huaru/Documents/Fritzing/parts/user/WS2812B_2020_1.fzp",
             {"family": "LED", "package": "WS2812B-2020 (2.0x2.0mm)",
              "part number": "WS2812B-2020"}),
}
# ★ v200（TSSOP20 `CH32V006F8P7` + LED2 1010）⇒ 不换 U1/LED2（沿用面包板 118 那两颗）
if VER != "v201":
    SWAP.pop("U1", None)
    SWAP.pop("LED2", None)

# 摆位（sketch 单位；原理图 1 单位 = 1/72 in，网格 7.2 = 0.1 in ✓）
#   主链（y≈0）：`J1` → `U1` → （`R5`/`LED2`）＋ `J2`
#   采集支路（左下）：`L1`（线圈）∥ `C4`/`C5` → `D3` → `R1` → `C1` → `RC` → `U1.PD5/PD6`
#   电源（左上）：`U2`(CH213E) → `C3`/`C2`；`D4` 钳位（RC/BR+ → 5V）居中
#   右上：`R4`/`R7`/`R5`/`R3` 四颗串阻一字排开（各自带网标签）；`TP1`/`TP2` 探针点在 `x=520`
#   右下：`D5` = TPD4E05U06（4 路阵列）
POS = {
    "U1":   (360.0, 0.0),
    "J1":   (0.0, 40.0),
    "J2":   (700.0, 40.0),
    "U2":   (110.0, -30.0),
    "C3":   (185.0, 40.0),
    "C2":   (230.0, 40.0),
    "R2":   (60.0, 100.0),
    "D4":   (240.09, 118.0),
    "L1":   (40.0, 190.0),
    "C4":   (70.0, 190.0),
    "C5":   (100.0, 190.0),
    "D3":   (160.0, 180.0),
    "R1":   (240.0, 188.13),
    "R6":   (240.0, 262.13),
    "C1":   (292.8, 220.0),
    "R4":   (540.0, 30.13),
    "R7":   (524.56, 190.0),
    "R8":   (470.56, 190.0),
    "D9":   (315.0, 250.0),
    "SW1":  (484.5, 207.21),
    "R5":   (540.0, 78.13),
    "R3":   (540.0, 158.13),
    "LED2": (640.0, 80.0),
    "TP1":  (544.65, 20.0),
    "TP2":  (529.65, 89.0),
    "TP3":  (400.0, 300.0),
    "D5":   (560.0, -40.0),
}

# 需要转 180° 的件（`<transform>`：绕本体盒心转 ✓）—— `J1` 的脚要朝右；`D4`（BAT54C）转过来才
# 让 RC 脚朝右（面向 RC 主干）／BR+ 脚朝左、5V 脚朝上 ✓
ROT180 = {"SW1": (63.0, 34.29, 63.0, 34.29),   # 开关转 180°：脚指向上 (待接的线从上面来)
          "J1": (15.3779, 40.2873, 15.3779, 40.2873),
          "D4": (0.35 + 57.95, 0.36 + 29.16, 0.35 + 57.95, 0.36 + 29.16)}
MI0 = 91000000          # 新 modelIndex 起点（实例 / 导线都从这里发号）


def _svg_dir():
    for root in (r"F:\git\fritzing-parts-langhua\svg", ):
        yield root


_INDEX = {}


def _index_lib():
    if _INDEX:
        return _INDEX
    base = r"F:\git\fritzing-parts-langhua\svg"
    for dd, _subdirs, files in os.walk(base):
        for fn in files:
            if not (fn.startswith("part.") and fn.endswith(".fzp")):
                continue
            p = os.path.join(dd, fn)
            try:
                root = ET.parse(p).getroot()
            except Exception:
                continue
            _INDEX[root.get("moduleId")] = (p, dd, root)
    return _INDEX


def find_part_svg(mod_id):
    """按 **moduleId** 在库仓里查（fzp 文件名不一定等于 moduleId ✓）
    ⇒ (fzp 路径, {视图: svg 路径})；库仓 svg 文件名是平铺的 `svg.<view>.<原名>.svg` ✓"""
    hit = _index_lib().get(mod_id)
    if not hit:
        return None, {}
    p, dd, root = hit
    svgs = {}
    for v in root.find("views"):
        lay = v.find("layers")
        if lay is not None and lay.get("image"):
            view = v.tag.replace("View", "")
            svgs[v.tag] = (os.path.join(dd, "svg.%s.%s" % (view, os.path.basename(lay.get("image")))),
                           "svg.%s.%s" % (view, os.path.basename(lay.get("image"))))
    return p, svgs


def clean_svg(raw_bytes):
    """把 Inkscape 的私有属性/命名空间去掉（`sodipodi:` / `inkscape:`）

    ★ 2026-12-26 踩到：`CH213_schematic.svg` 是 Inkscape 存的，带 `sodipodi:type="star"` 之类
      ⇒ `render_sch.py` 把这些件拼进一张 svg 时**丢了 xmlns 声明** ⇒ cairosvg 报
      `unbound prefix` ✗。这些纯属编辑器元数据（`d=` 里已经有路径了）⇒ 嵌进 fzz 前剔掉 ✓"""
    import re as _re
    s = raw_bytes.decode("utf-8")
    s = _re.sub(r"\s(sodipodi|inkscape|dc|cc|rdf):[A-Za-z0-9_.-]+\s*=\s*\"[^\"]*\"", "", s)
    s = _re.sub(r"<sodipodi:namedview[^>]*/>", "", s)
    s = _re.sub(r"<sodipodi:namedview.*?</sodipodi:namedview>", "", s, flags=_re.S)
    s = _re.sub(r"\sxmlns:(sodipodi|inkscape|dc|cc|rdf)\s*=\s*\"[^\"]*\"", "", s)
    return s.encode("utf-8")


def main():
    z = zipfile.ZipFile(SRC)
    fzname = [n for n in z.namelist() if n.endswith(".fz")][0]
    root = ET.fromstring(z.read(fzname))
    src_insts = {}
    for it in root.iter("instance"):
        t = it.find("title")
        if t is not None and t.text:
            src_insts[t.text.strip()] = it

    new_root = ET.Element("module", {
        "fritzingVersion": "1.0.3b.2024-05-30.CD-1995-0-a7811ba0", "icon": ".png"})
    pp = root.find("project_properties")
    if pp is not None:
        new_root.append(copy.deepcopy(pp))
    vw = ET.SubElement(new_root, "views")
    for v in root.find("views"):
        if v.get("name") == "schematicView":
            vw.append(copy.deepcopy(v))
    insts = ET.SubElement(new_root, "instances")

    mi = MI0
    used_mods = []
    for ref in KEEP + list(NEW):
        if ref in NEW:
            mod, path, props = NEW[ref]
            inst = ET.Element("instance", {"moduleIdRef": mod, "modelIndex": str(mi),
                                           "path": "C:/Users/huaru/Documents/Fritzing/parts/user/%s" % path})
            mi += 1
            for k, v in props.items():
                ET.SubElement(inst, "property", {"name": k, "value": v})
            ET.SubElement(inst, "title").text = ref
            ET.SubElement(inst, "views")
        else:
            inst = copy.deepcopy(src_insts[ref])
        sw = SWAP.get(ref)
        if sw:
            mod, path, props = sw
            inst.set("moduleIdRef", mod)
            inst.set("path", path)
            for p in list(inst.findall("property")):
                inst.remove(p)
            at = list(inst).index(inst.find("title"))
            for k, val in props.items():
                inst.insert(at, ET.Element("property", {"name": k, "value": val}))
                at += 1
        # 只留 schematicView
        v = inst.find("views")
        for child in list(v):
            if child.tag != "schematicView":
                v.remove(child)
        sv = v.find("schematicView")
        if sv is None:
            sv = ET.SubElement(v, "schematicView", {"layer": "schematic"})
        sv.set("layer", "schematic")
        g = sv.find("geometry")
        if g is None:
            g = ET.SubElement(sv, "geometry")
        x, y = POS[ref]
        g.set("x", "%.3f" % x)
        g.set("y", "%.3f" % y)
        # ★ 回默认朝向（去掉 `<transform>`）—— 台架图上 R3/R4 转过 90°、C1/C2 转过 180°
        #   ⇒ 摆位表按"R 全横、C 全竖（c1 上 / c0 下）"一套口径写 ✓
        for tr in list(g.findall("transform")):
            g.remove(tr)
        if ref in ROT180:
            m31, m32 = ROT180[ref][2], ROT180[ref][3]
            tr = ET.SubElement(g, "transform", {
                "m11": "-1", "m12": "0", "m13": "0",
                "m21": "0", "m22": "-1", "m23": "0",
                "m31": "%.4f" % m31, "m32": "%.4f" % m32, "m33": "1"})
        # 位号文字：放本体下方
        tg = sv.find("titleGeometry")
        if tg is not None:
            sv.remove(tg)
        # 清掉旧的连接（下一步写线）
        cn = sv.find("connectors")
        if cn is not None:
            sv.remove(cn)
        for k, val in (PROP_OVERRIDE.get(ref) or {}).items():
            hit = [p for p in inst.findall("property") if p.get("name") == k]
            if hit:
                hit[0].set("value", val)
            else:
                ET.SubElement(inst, "property", {"name": k, "value": val})
        insts.append(inst)
        used_mods.append(inst.get("moduleIdRef"))

    # ── 打包：嵌入用到的 fzp + 原理图 svg ✓ ──
    ET.indent(new_root, space="    ")
    body = ET.tostring(new_root, encoding="unicode")
    out = os.path.join(os.path.dirname(OUT), "_work", "_%s_canvas.fzz" % VER)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    seen = set()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
        zo.writestr("%s_canvas.fz" % VER, '<?xml version="1.0" encoding="UTF-8"?>\n' + body)
        for mod in used_mods:
            if mod in seen:
                continue
            seen.add(mod)
            p, svgs = find_part_svg(mod)
            if p is None:
                print("  ⚠ 库里找不到 %s（核心件？）⇒ 只嵌不进 fzp" % mod)
                continue
            zo.write(p, "part.%s.fzp" % mod)
            for tag, (sp, zname) in svgs.items():
                if tag in ("schematicView", "iconView"):
                    zo.writestr(zname, clean_svg(open(sp, "rb").read()))
    print("写出 %s（%d 件）" % (out, len(insts)))


if __name__ == "__main__":
    main()
