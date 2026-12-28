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
if len(sys.argv) > 1 and sys.argv[1] in ("v200", "v201"):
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
    "TP1":  ("bottom", 0, "center", 13.08, 30.20),
    "TP2":  ("bottom", 0, "center", 10.54, 30.20),
    "TP3":  ("bottom", 0, "center",  8.00, 30.20),
}
if VER == "v200":
    # v200 是 TSSOP20（`CH32V006F8P7`）⇒ 沿用老摆位（左上角定位、rot 270）
    PLACE["U1"] = ("bottom", 270, "tl", 26.5, 8.0)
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
        return (U(x - 12.0), U(y - 12.0))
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

    # 同面框重叠（粗检，0.25 mm 净空）
    ts = [t for t in boxes if boxes[t] and t not in ("L1", "LED2")]
    for i in range(len(ts)):
        for j in range(i + 1, len(ts)):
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
