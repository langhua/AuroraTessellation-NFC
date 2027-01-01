# -*- coding: utf-8 -*-
r"""节点板 v200 PCB 摆位/外形生成器（从 `pixel-node-sch-v200.fzz` 出 PCB 基础稿）

用法:
  py -3.13 -X utf8 make_node_pcb.py [<in.fzz> [<out.fzz>]]

产物 = 带 `pcbView` 的底图（尚未布线），随后用 `gen_routes.py` 走线。
板 = 36 x 32 mm 圆角 R3.0；线圈中心 (14, 14) mm；顶面只放 L1 + LED2，
其余件在底层；H1/H2 = 2.2 mm 安装孔（右上 / 左下，孔心离两边 3.0 mm）。
"""
import glob
import html
import math
import os
import re
import sys
import zipfile
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = r"F:\git\fritzing-parts-langhua\svg"
CORE = r"F:\Program Files\Fritzing\fritzing-parts"
VER = "v201"
if len(sys.argv) > 1 and sys.argv[1] in ("v200", "v201", "v202"):
    VER = sys.argv.pop(1)
SRC = os.path.join(HERE, "pixel-node-sch-%s.fzz" % VER)
OUT = os.path.join(HERE, "_work", "_%s_pcb_base.fzz" % VER)

sys.path.insert(0, os.path.join(os.path.dirname(HERE), "..", "..",
                                "fritzing-parts-langhua", "tools"))
sys.path.insert(0, r"F:\git\fritzing-parts-langhua\tools")
import part_box as PB                                              # noqa: E402
import pcb_pads as PP                                              # noqa: E402

SK = PB.MM                         # 1 mm = 3.5433 sketch 单位
U = lambda mm: mm * SK
MM = lambda u: u / SK

BW, BH, BR = 36.0, 32.0, 3.0       # 板尺寸 / 圆角 (mm)
COIL_C = (14.0, 14.0)              # 线圈环心 (mm)

# side / rot / mode ('center' = 墨迹框中心; 'tl' = 墨迹框左上; 'ring' = L1 环心)
PLACE = {
    "L1":   ("top",    0, "ring",   COIL_C[0], COIL_C[1]),
    "LED2": ("top",    0, "center", 14.0, 14.0),
    "J1":   ("bottom", 0, "tl",      1.2,  1.2),
    "J2":   ("bottom", 90, "tl",    30.45, 25.46),
    # ★ v201：`U1` 换 QFN20（`CH32V006F8U7`，3x3 mm 本体、4.1 mm 焊盘框）→ 按**中心**摆
    #   ★ 坐标 29.725 / 11.625 是**对着 0.10 mm 栅格**挑的：0.4 mm 脚距在 0.15 栅格上量化不出
    #     可走行（±0.0968 mm 的合法带只有 1.29 格 ⇒ 5 只脚最多 2 只能出）；0.10 栅格 + 中心
    #     落在 0.25/0.75 格 ⇒ 每只脚正好留 1 排/列（实测 `_work/probe_v201.py`）。
    "U1":   ("bottom", 0, "center", 29.725, 11.625),
    "U2":   ("bottom", 90, "tl",     7.0,  0.5),
    "D3":   ("bottom", 0, "center", 16.2, 26.5),
    "D4":   ("bottom", 0, "tl",     27.9,  0.6),
    "D5":   ("bottom", 270, "tl",   21.94, 27.6),
    "D9":   ("bottom", 0, "tl",      6.5, 25.4),
    "C1":   ("bottom", 0, "center", 26.5,  5.7),
    "C2":   ("bottom", 0, "center", 32.0,  5.6),
    "C3":   ("bottom", 90, "center", 34.5,  9.8),
    "C4":   ("bottom", 0, "center", 18.9, 25.6),
    "C5":   ("bottom", 0, "center", 18.9, 27.3),
    "R1":   ("bottom", 0, "center", 26.5,  4.4),
    "R2":   ("bottom", 0, "center", 12.7,  1.6),
    "R3":   ("bottom", 0, "center", 28.9, 24.65),
    "R4":   ("bottom", 0, "center", 31.4, 22.8),
    "R5":   ("bottom", 0, "center", 26.4, 24.65),
    "R6":   ("bottom", 0, "center", 12.3, 25.8),
    "R7":   ("bottom", 0, "center", 26.4, 22.8),
    "R8":   ("bottom", 0, "center", 28.9, 22.8),
    "SW1":  ("bottom", 0, "tl",     26.5, 16.0),
    # ★ 2026-12-28 用户要求：三个 TP 排成一排、间距 **2.54 mm**（人工 / 探针治具都好下针）
    #   ★ 选**底边中段**（x 12.9…18.0）：`TP1`（`SWIO`）的另三只脚都在右侧（U1.`PD1` / `SW1` / `D5`），
    #     摆在 x=8 那一版 `SWIO` 要横穿整块板 ⇒ 右半的 `D5` 簇布不通（实测 15/16 卡在 `D5.connector3`）；
    #     再往东到 x=20 又会贴上 `D5` 左列焊盘的 0.55 mm 禁落圈（`--why`：`D5.connector0` 口袋被
    #     `盘:TP1.connector0` 封住）⇒ 折中到 x=18。
    "TP2":  ("bottom", 0, "center", 10.54, 30.20),
    "TP3":  ("bottom", 0, "center",  8.00, 30.20),
}
if VER == "v200":
    # v200 是 TSSOP20（`CH32V006F8P7`）⇒ 沿用老摆位（左上角定位、rot 270）
    PLACE["U1"] = ("bottom", 270, "tl", 26.5, 8.0)

# ★★ v202（2027-01-01，用户看打回来的板子提的 6 条）→ 只改摆位，不改别的：
#   ① `C2`/`C3` 贴近 `U1`：`C2` 挪到 U1 底边正下方 (30.60,14.80)、`C3` 挪到右侧 (33.50,11.80)
#      （v201 是 (32.0,5.6) / (34.5,9.8)：5V 盘离 U1.VDD 7.8 / 6.5 mm、GND 盘离 VSS 6.6 / 3.1 mm ⇒ 太远）；
#   ② `LED2` 移出线圈中心 → 用户定「**右侧、右下角附近**」⇒ (34.50,28.90) 顶面（实测那一带最空，
#      gap 2.05 mm；线圈心 (14,14) 距它 25.8 mm）；
#   ③/④/⑤ 4 个测试点 `TP1..TP4`（2027-01-01 用户定：改名 + **排成一行 2.54 mm 齿距** ⇒ 能焊 4 脚排针
#      插面包板；丝印印网名不印位号）：`TP1`=`LED_DIN`、`TP2`=`GND`、`TP3`=`SWIO`（出厂烧录）、
#      `TP4`=`DATA_IN`（`U1.8/9/10` 一张网 ⇒ 只要 1 个盘）。都放在左边竖排那列（见下面说明）。
#   ⑥（2027-01-01 追加 / 2027-01-02 晚改**紧绕**）`L1` = `NFC_Coil_6T_0p2_I14p7_1`
#      （6 匝 / 匝间 0.2 mm、节距 0.4 / 外径 ⌀20 不变 ⇒ 空心 ⌀15.2 / 焊盘 2.54 排针盘
#       ⌀2.0·孔 ⌀1.0 / 间距 7.62 = 3×2.54；焊盘没动 ⇒ 走线不变；见 `coil-spec.md`）。
#      ★ 只换件 —— 环心还是 (14,14)，摆位/走线一行没改；`pose_loc("ring")` 改成按件的画布半宽算
#        （新件画布 26 mm ⇒ 13.0，旧件 24 ⇒ 12.0）。
if VER == "v202":
    # ★ `C2` 竖放在 U1 右下（`VDD` 盘正右 1.4 mm）：v201 是 (32.0,5.6)，5V 盘离 VDD 7.81 mm ⇒ 太远；
    #   这里 (31.90,14.25) rot90：5V 盘 (31.90,13.53)、GND 盘 (31.90,14.98) —— 不挡 U1 底边/右边的出线道
    #   （底边 y=13.37 那排在 x≤30.62，C2 从 x=31.43 才起）。
    PLACE["C2"] = ("bottom", 90, "center", 32.10, 14.25)
    # ★ `C3`（1206）竖放在 U1 右上方 (34.30,10.20)：GND 盘 (34.30,11.75) 离 VSS 2.84 mm（v201 3.10），
    #   右边给 U1 右列留 1.9 mm 出线道（x 31.6–33.5）。
    PLACE["C3"] = ("bottom", 90, "center", 34.30, 10.20)
    PLACE["LED2"] = ("top", 0, "center", 34.20, 28.60)
    # ★★ 4 个测试点（2027-01-01 用户定：**改名 TP1..TP4 + 排成一行 2.54 mm 齿距** ⇒ 能焊 4 脚排针插面包板）：
    #   位置沿用上一版的**左边竖排**（x 由线圈定，线圈外、底层空地 —— 上一版试了 5 处，只有这里布得通）：
    #   `TP1`=`LED_DIN`、`TP2`=`GND`、`TP3`=`SWIO`、`TP4`=`DATA_IN`（丝印印网名，不印位号）。
    #   ★★ 2027-01-01 晚（用户「你确定这样画，板子能插在面包板上吗？」）⇒ 改为**和 L1 两脚同一张 2.54 网格**：
    #     x = 2.61（= 17.85 − 6×2.54，L1 内盘那条网格线）、y = 16.54/19.08/21.62/24.16
    #     （= 14.00 + 2.54k，L1 两脚所在那套 y 网格）⇒ 6 个脚的 y 恰好连成
    #     11.46 / 14.00 / 16.54 / 19.08 / 21.62 / 24.16 六个**连续列** ⇒ 顺着面包板长边插就各占
    #     一条 bus ✓（同列 5 孔是一条 bus，见 `docs/pcb-rules.md` §8）。
    PLACE["TP1"] = ("bottom", 0, "center", 2.61, 16.54)
    PLACE["TP2"] = ("bottom", 0, "center", 2.61, 19.08)
    PLACE["TP3"] = ("bottom", 0, "center", 2.61, 21.62)
    PLACE["TP4"] = ("bottom", 0, "center", 2.61, 24.16)
    # ★★ 2027-01-01 晚：`D3` 上排三只 0.65 mm 脚距的盘（BR+/BR+/COIL_A）与 `C4`/`C5` 只隔 0.9 mm
    #   ⇒ 连跑三版各卡一个网（`COIL_A`↔`C4.connector1`、`BR+`↔`D3.connector4`，用 `SEED_MM` 占道
    #   只是"换一张网卡" ）⇒ `C4`/`C5` 右移 0.5 mm，把那道缝放开到 1.4 mm。
    PLACE["C4"] = ("bottom", 0, "center", 19.40, 25.60)
    PLACE["C5"] = ("bottom", 0, "center", 19.40, 27.30)

    # ★ v202：`HS_U1` = U1 的散热盘底托（`ThermalPad-QFN20`，THT，**顶层**、正对 U1 的 EPAD 中心）
    #   ⇒ 双面散热铜（底层那份正好压在 EPAD 上，同 GND 网）+ 9 个 Ø0.20 通孔。
    PLACE["HS_U1"] = ("top", 0, "center", 29.725, 11.625)

# 只放 PCB、原理图上没有符号的件（v202 起 `HS_U1` 在原理图上有一只脚 ⇒ 走 PLACE，这里留空）
PCB_ADD = {}
HOLES = {
    "H1": (33.0, 3.0, "2.2mm,0.0mm"),
    "H2": (3.0, 29.0, "2.2mm,0.0mm"),
    # MSK12C02 locating pegs (SW1 body centre = (30.7, 17.425))
    "H3": (29.2, 17.425, "0.9mm,0.0mm"),
    "H4": (32.2, 17.425, "0.9mm,0.0mm"),
}
# 旧值（2 颗安装孔时的口径）保留作参考：H1/H2 的孔尺寸仍是 2.2mm
HOLE_SIZE = "2.2mm,0.0mm"


def find_part(mod):
    """模块 id → (fzp 路径, fzp root, pcb svg 路径)"""
    cands = []
    for root in (LIB, CORE):
        if root == LIB:
            cands += glob.glob(os.path.join(root, "**", "part.*.fzp"), recursive=True)
        else:
            cands += glob.glob(os.path.join(root, "core", "*.fzp"))
    for p in cands:
        try:
            r = ET.parse(p).getroot()
        except Exception:
            continue
        if r.get("moduleId") != mod:
            continue
        pv = r.find("views/pcbView/layers")
        image = pv.get("image") if pv is not None else None
        base = os.path.basename(image or "")
        svg = None
        for q in glob.glob(os.path.join(os.path.dirname(p), "svg.pcb.*.svg")):
            if base and os.path.basename(q).endswith(base):
                svg = q
                break
        if svg is None and base:
            for q in glob.glob(os.path.join(CORE, "svg", "**", base), recursive=True):
                svg = q
                break
        if svg is None and base:
            for q in glob.glob(os.path.join(LIB, "**", base), recursive=True):
                svg = q
                break
        if svg:
            return p, r, svg
    return None, None, None


def rot_matrix(rot, W, H):
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    c, d = -sa, ca
    cx, cy = W / 2.0, H / 2.0
    return (ca, sa, c, d, cx - (ca * cx + c * cy), cy - (sa * cx + d * cy))


def outline_path(w, h, r):
    return ("M %g 0 H %g A %g %g 0 0 1 %g %g V %g A %g %g 0 0 1 %g %g "
            "H %g A %g %g 0 0 1 0 %g V %g A %g %g 0 0 1 %g 0 Z"
            % (r, w - r, r, r, w, r, h - r, r, r, w - r, h,
               r, r, r, h - r, r, r, r, r))


def board_svg():
    d = outline_path(BW, BH, BR)
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="%gmm" height="%gmm" '
            'viewBox="0 0 %g %g">'
            '<g id="board"><path id="boardoutline" d="%s" fill="#FFFFFF" '
            'fill-opacity="0.5"/></g>'
            '<g id="silkscreen"><path d="%s" fill="none" stroke="#444444" '
            'stroke-width="0.15"/></g></svg>' % (BW, BH, BW, BH, d, d))


def part_geom(attrs):
    """按当前 `pcbView` 的 (side,rot) 量局部框/焊盘（loc=0）"""
    mod = attrs["moduleId"]
    fzp_path, fzp, svg_path = find_part(mod)
    if fzp is None:
        raise SystemExit("✗ 找不到库件 %s" % mod)
    svg_text = open(svg_path, encoding="utf-8").read()
    root = ET.fromstring(svg_text)
    wmm, hmm = PB.canvas_mm(root.attrib)
    W, H = U(wmm), U(hmm)
    rot = attrs["rot"]
    side = attrs["side"]
    M = rot_matrix(rot, W, H) if rot else (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
    conns = [c.get("id") for c in fzp.findall(".//connectors/connector")]
    names = {c.get("id"): (c.get("name") or "") for c in fzp.findall(".//connectors/connector")}
    decl = {}
    for c in fzp.findall(".//connectors/connector"):
        lays = [p.get("layer") for p in c.findall("./views/pcbView/p")
                if p.get("layer") in ("copper0", "copper1")]
        if lays:
            decl[c.get("id")] = lays
    part = dict(title="", moduleId=mod, fzp=fzp, mi="1", connectors=conns,
                names=names, decl=decl, buses=[], svg_text=svg_text, src=svg_path,
                loc=(0.0, 0.0), M=M,
                pv={"layer": "copper0" if side == "bottom" else "copper1",
                    **({"bottom": "true"} if side == "bottom" else {})})
    got, _ex, bad, _nt = PP.part_pads(part)
    body = PP.part_body(part)
    return dict(fzp_path=fzp_path, fzp=fzp, svg_path=svg_path, svg_text=svg_text,
                wmm=wmm, hmm=hmm, M=M, conns=conns, names=names, decl=decl,
                pads=got, body=body, W=W, H=H)


def pose_loc(attrs, geom):
    mode, x, y = attrs["mode"], attrs["x"], attrs["y"]
    if mode == "ring":
        # 线圈件的 svg 画布以环心居中 ⇒ 半画布 = 环心的局部坐标
        # （原来的 6 匝件画布 24 mm ⇒ 12.0；v202 的大空心件把外盘伸到 r=12.47 ⇒ 画布 26 mm ⇒ 13.0）
        return (U(x - geom["wmm"] / 2.0), U(y - geom["hmm"] / 2.0))
    bb = geom["body"] or tuple(min(q["absbox"][i] for q in geom["pads"].values())
                               for i in range(4))
    if bb is None:
        raise SystemExit("✗ 量不到 %s 的框" % attrs["title"])
    if mode == "center":
        return (U(x) - (bb[0] + bb[2]) / 2.0, U(y) - (bb[1] + bb[3]) / 2.0)
    return (U(x) - bb[0], U(y) - bb[1])


def pcb_xml(geom, attrs, loc):
    side, rot = attrs["side"], attrs["rot"]
    layer = "copper0" if side == "bottom" else "copper1"
    pv = ET.Element("pcbView", {"layer": layer})
    if side == "bottom":
        pv.set("bottom", "true")
    g = ET.SubElement(pv, "geometry", {"z": "5.5", "x": "%.6g" % loc[0],
                                       "y": "%.6g" % loc[1]})
    if rot:
        m11, m12, m21, m22, m31, m32 = geom["M"]
        ET.SubElement(g, "transform", {
            "m11": "%.6g" % m11, "m12": "%.6g" % m12, "m13": "0",
            "m21": "%.6g" % m21, "m22": "%.6g" % m22, "m23": "0",
            "m31": "%.6g" % m31, "m32": "%.6g" % m32, "m33": "1"})
    cn = ET.SubElement(pv, "connectors")
    for cid in geom["conns"]:
        c = ET.SubElement(cn, "connector", {"connectorId": cid, "layer": layer})
        ET.SubElement(c, "geometry", {"x": "0", "y": "0"})
        ET.SubElement(c, "connects")
    return pv


def hole_xml(title, mi, cx, cy, size=HOLE_SIZE):
    inner, outer = (float(x.replace("mm", "").strip()) for x in size.split(","))
    off = PB.draw_off_units("hole", (inner, outer))
    inst = ET.Element("instance", {
        "moduleIdRef": "HoleModuleID", "modelIndex": str(mi),
        "path": ":/resources/parts/core/hole.fzp"})
    ET.SubElement(inst, "property", {"name": "hole size", "value": size})
    ET.SubElement(inst, "title").text = title
    vw = ET.SubElement(inst, "views")
    pv = ET.SubElement(vw, "pcbView", {"layer": "copper0"})
    ET.SubElement(pv, "geometry", {"z": "5.5", "x": "%.6g" % (U(cx) - off),
                                   "y": "%.6g" % (U(cy) - off)})
    return inst


def check_box(title, box):
    """板内 + 不压线圈环（粗检；正式判据由 audit/pcb_check 跑）"""
    errs = []
    if box[0] < 0.3 or box[1] < 0.3 or box[2] > BW - 0.3 or box[3] > BH - 0.3:
        errs.append("出板边 %s" % (box,))
    if title not in ("L1", "LED2"):
        dx = max(box[0] - COIL_C[0], 0.0, COIL_C[0] - box[2])
        dy = max(box[1] - COIL_C[1], 0.0, COIL_C[1] - box[3])
        d = (dx * dx + dy * dy) ** 0.5
        if d < 10.2:
            errs.append("压线圈环（离环心最近 %.2f mm）" % d)
    return errs


def main(argv):
    src = argv[0] if argv else SRC
    out = argv[1] if len(argv) > 1 else OUT
    z = zipfile.ZipFile(src)
    fz_name = [n for n in z.namelist() if n.endswith(".fz")][0]
    root = ET.fromstring(z.read(fz_name))
    insts = root.find("instances")
    by_title = {}
    for it in insts.findall("instance"):
        t = it.findtext("title")
        if t:
            by_title[t.strip()] = it
    missing = [r for r in PLACE if r not in by_title]
    if missing:
        raise SystemExit("✗ 原理图里没有: %s" % ", ".join(missing))

    # 最大 modelIndex
    used = [int(x) for x in re.findall(r'modelIndex="(\d+)"', z.read(fz_name).decode("utf-8"))]
    nxt = max(used) + 1 if used else 90000000

    # ★ v202：只放 PCB 的件（`PCB_ADD`）—— 原理图上没有它们的实例，这里现造一个
    for title, (mod, spec) in PCB_ADD.items():
        if title in by_title:
            continue
        inst = ET.Element("instance", {
            "moduleIdRef": mod, "modelIndex": str(nxt),
            "path": "C:/Users/huaru/Documents/Fritzing/parts/user/%s.fzp" % mod})
        ET.SubElement(inst, "title").text = title
        ET.SubElement(inst, "views")
        insts.append(inst)
        by_title[title] = inst
        PLACE[title] = spec
        nxt += 1

    # 版图前先量/摆每件
    geom_cache = {}
    poses = {}
    boxes = {}
    for title, (side, rot, mode, x, y) in PLACE.items():
        attrs = dict(title=title, side=side, rot=rot, mode=mode, x=x, y=y)
        attrs["moduleId"] = by_title[title].get("moduleIdRef")
        geom = part_geom(attrs)
        loc = pose_loc(attrs, geom)
        attrs["loc"] = loc
        # 用文件同等口径重算（含 loc）
        part = dict(title=title, moduleId=attrs["moduleId"], fzp=geom["fzp"], mi="1",
                    connectors=geom["conns"], names=geom["names"], decl=geom["decl"],
                    buses=[], svg_text=geom["svg_text"], src=geom["svg_path"],
                    loc=loc, M=geom["M"],
                    pv={"layer": "copper0" if side == "bottom" else "copper1",
                        **({"bottom": "true"} if side == "bottom" else {})})
        got, _ex, _bad, _nt = PP.part_pads(part)
        body = PP.part_body(part)
        geom["pads"] = got
        geom["body"] = body
        geom_cache[title] = geom
        poses[title] = attrs
        box = tuple(round(MM(v), 3) for v in body) if body else None
        errs = check_box(title, box) if box else ["量不到墨迹框"]
        boxes[title] = box
        print("  %-5s %-6s rot=%-3d loc=(%7.2f,%7.2f) mm 框=(%5.2f,%5.2f)-(%5.2f,%5.2f)%s"
              % (title, side, rot, MM(loc[0]), MM(loc[1]),
                 box[0], box[1], box[2], box[3],
                 ("  ⚠ " + "; ".join(errs)) if errs else ""))

    # 同面框重叠（粗检，0.25 mm 净空）—— ★ 只比**同一面**的件（v202 起 `HS_U1` 在顶层、
    #   本来就正对底层的 `U1`，跨面不算重叠；以前没区分是因为碰巧没有跨面对齐的件）
    ts = [t for t in boxes if boxes[t] and t not in ("L1", "LED2")]
    for i in range(len(ts)):
        for j in range(i + 1, len(ts)):
            if poses[ts[i]]["side"] != poses[ts[j]]["side"]:
                continue
            a, b = boxes[ts[i]], boxes[ts[j]]
            if not (a[2] + 0.25 <= b[0] or b[2] + 0.25 <= a[0]
                    or a[3] + 0.25 <= b[1] or b[3] + 0.25 <= a[1]):
                print("  ⚠ 同面近/重叠: %s × %s" % (ts[i], ts[j]))

    # 写 pcbView
    for title, attrs in poses.items():
        it = by_title[title]
        vw = it.find("views")
        old = vw.find("pcbView")
        if old is not None:
            vw.remove(old)
        vw.append(pcb_xml(geom_cache[title], attrs, attrs["loc"]))

    # 板 / 视图 / PCB1 / 孔
    root.remove(root.find("boards")) if root.find("boards") is not None else None
    boards = ET.Element("boards")
    ET.SubElement(boards, "board", {
        "moduleId": "BoardLogoImageModuleID", "title": "Custom PCB Image",
        "instance": "PCB1", "width": "%gcm" % (BW / 10.0),
        "height": "%gcm" % (BH / 10.0)})
    root.insert(1, boards)
    vws = root.find("views")
    if vws.find("view[@name='pcbView']") is None:
        ET.SubElement(vws, "view", {
            "name": "pcbView", "backgroundColor": "#333333", "gridSize": "1mm",
            "showGrid": "1", "alignToGrid": "1", "viewFromBelow": "0",
            "autorouteTraceWidth": "24", "autorouteViaRingThickness": "0.3mm",
            "GPG_Keepout": "", "DRC_Keepout": "0.01in",
            "autorouteViaHoleSize": "0.4mm"})

    board = ET.Element("instance", {
        "moduleIdRef": "BoardLogoImageModuleID", "modelIndex": str(nxt),
        "path": ":/resources/parts/core/boardlogoimage.fzp"})
    nxt += 1
    for k, v in (("layers", "2"), ("width", "%g" % BW), ("height", "%g" % BH),
                 ("shape", board_svg()), ("lastfilename", ""),
                 ("aspectratio", ""), ("logo", ""),
                 ("originalWidth", "%g" % BW), ("originalHeight", "%g" % BH)):
        ET.SubElement(board, "property", {"name": k, "value": v})
    ET.SubElement(board, "title").text = "PCB1"
    vw = ET.SubElement(board, "views")
    pv = ET.SubElement(vw, "pcbView", {"layer": "board"})
    ET.SubElement(pv, "geometry", {"z": "1.5", "x": "0", "y": "0"})
    insts.insert(0, board)
    for hname, (hx, hy, hsize) in HOLES.items():
        insts.append(hole_xml(hname, nxt, hx, hy, hsize))
        nxt += 1

    # zip 写入 + 补内嵌件（pcb svg / 缺的 fzp + core C3）
    body = ('<?xml version="1.0" encoding="UTF-8"?>\n'
            + ET.tostring(root, encoding="unicode")).encode("utf-8")
    ET.fromstring(body)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    existing = set(z.namelist())
    extra = {}
    for title, geom in geom_cache.items():
        mod = by_title[title].get("moduleIdRef")
        fzp_name = "part.%s.fzp" % mod
        if fzp_name not in existing:
            fz = ET.tostring(geom["fzp"], encoding="unicode")
            extra[fzp_name] = ('<?xml version="1.0" encoding="UTF-8"?>\n' + fz).encode("utf-8")
        base = os.path.basename(geom["svg_path"])
        svg_name = "svg.pcb." + base
        if svg_name not in existing:
            extra[svg_name] = open(geom["svg_path"], "rb").read()
        # core C3 的其它视图也补进 zip（原理图/图标/面包板），免得换机器缺件
        if mod.startswith("1e1cbd15-"):
            fdir = os.path.dirname(geom["fzp_path"])
            for view, key in (("schematicView", "schematic"), ("iconView", "icon"),
                              ("breadboardView", "breadboard")):
                lay = geom["fzp"].find("views/%s/layers" % view)
                if lay is None:
                    continue
                bname = os.path.basename(lay.get("image") or "")
                for q in glob.glob(os.path.join(CORE, "svg", "core", "**", bname),
                                   recursive=True):
                    nm = "svg.%s.%s" % (key, bname)
                    if nm not in existing:
                        extra[nm] = open(q, "rb").read()
                    break
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
        for n in z.namelist():
            data = body if n == fz_name else z.read(n)
            if n == fz_name:
                n = os.path.splitext(os.path.basename(out))[0] + ".fz"
            zo.writestr(n, data)
        for n, data in extra.items():
            zo.writestr(n, data)
    print("写出 %s（补内嵌 %d 项）" % (out, len(extra)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
