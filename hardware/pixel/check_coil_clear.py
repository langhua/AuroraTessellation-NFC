# -*- coding: utf-8 -*-
r"""线圈**铜型** ↔ 板上走线/过孔的**最小净距**（换线圈件之后必须跑一遍 ✓）

用法: py -3.13 check_coil_clear.py <pcb.fzz> [--clear=0.15] [--part=NFC_Coil]

**为什么**（2027-01-02 踩到 ✓）：`pcb_check` 的 ①–⑥ **看不出这件事** ✗ ——
它按 `pcb_pads` 的**焊盘**算净距，而线圈的螺旋是 `<line>` 画在 `copper1` 里的**铜型**、
不是连接器盘 ⇒ 换线圈（`NFC-Coil-6T-I10p6` → 紧绕版：匝距 0.783 → 0.400）之后
**它一声不响** ✗。实测 v202：LED_DIN 有一根**顶层**走线（`Wire91100376/377/378`，
y≈23.8…23.9，从 x=21.9 直穿到 x=5.0）**正好钻在旧线圈最外两匝之间的缝里**
（旧缝 0.583 ⇒ 净距 0.297 ✓）；缝一收到 0.2（0.2 的线 + 两边各 0.15 = 需要 0.5）
⇒ 净距变 **−0.053 mm**（压铜 ✗）。**这类冲突只有按铜型算才看得见** ⇒ 做成闸门 ✓。
（定案 `NFC-Coil-6T-I14p7` 把外径从 ⌀20 收到 ⌀19.5 ⇒ 实测净距 **0.250 mm** ✓。）

口径（与 `pcb_check` 同）：
  ① 线圈件 = `<instance moduleIdRef="NFC_Coil…">` 的 `pcbView`（θ 层 `copper1`）；
     它的铜型从内嵌的 `svg.pcb.<件号>_pcb.svg` 的 `<g id="copper1">` / `<g id="copper0">` 读
     （`<line>` 按 `stroke-width/2` 放宽 ✓；`<circle>` 按 `r + stroke-width/2` 当实心圆 ✓ 保守）。
  ② 板上铜 = 所有 `Wire*`（`pcbView layer="copperNtrace"`，线宽取 `<wireExtras mils>`）＋
     所有 `Via*`（盘半径 = 钻孔/2 + 环宽，取 `<property name="hole size">`）。
  ③ svg 用户单位 → mm：`width` ÷ `viewBox` 宽（本库件 = 1 mm/单位 ✓）；
     板坐标 = 实例 `geometry`（sketch 单位 → mm）＋ (svg 坐标 − viewBox 最小角) × 缩放。
  ④ 判据：**铜到铜** 的净距 ≥ `--clear`（缺省 0.15 mm，与 `pcb_check` 同）。
"""
import math
import re
import sys
import zipfile

import toolpaths                                                  # noqa: F401
import part_box as PB                                             # noqa: E402

MM_PER_UNIT = 25.4 / 90.0          # sketch 单位 → mm


def fz_name(z):
    for n in z.namelist():
        if n.endswith(".fz"):
            return n
    raise SystemExit("✗ 这份 fzz 里没有 .fz ✗")


def instances(fz):
    """[(moduleIdRef, modelIndex, body)] —— 只读 `<instance …>…</instance>` ✓"""
    out = []
    for m in re.finditer(r'<instance moduleIdRef="([^"]+)" modelIndex="(\d+)"'
                         r'[^>]*>(.*?)</instance>', fz, re.S):
        out.append(m.groups())
    return out


def attr(s, key, default=None):
    m = re.search(r'\b' + key + r'="([-\d.eE+]+)"', s)
    return float(m.group(1)) if m else default


def pcb_geometry(body):
    """pcbView 的 `<geometry>` 字符串 ＋ 层名（没有 pcbView 就 None）"""
    m = re.search(r'<pcbView layer="([^"]+)"[^>]*>(.*?)</pcbView>', body, re.S)
    if not m:
        return None, None
    g = re.search(r'<geometry[^>]*/>', m.group(2))
    return m.group(1), (g.group(0) if g else "")


def title(body, fallback):
    m = re.search(r'<title>([^<]*)</title>', body)
    return m.group(1) if m else fallback


def d_pt_seg(p, a, b):
    vx, vy = b[0] - a[0], b[1] - a[1]
    wx, wy = p[0] - a[0], p[1] - a[1]
    l2 = vx * vx + vy * vy
    t = 0.0 if l2 == 0 else max(0.0, min(1.0, (wx * vx + wy * vy) / l2))
    return math.hypot(wx - t * vx, wy - t * vy)


def d_seg_seg(a, b, c, d):
    """线段↔线段（端点到线段取最小即可 —— 相交时必有一端命中 ✓）"""
    return min(d_pt_seg(a, c, d), d_pt_seg(b, c, d),
               d_pt_seg(c, a, b), d_pt_seg(d, a, b))


def coil_shapes(z, mod_id):
    """线圈的 copper1 / copper0 铜型：[(lay, ('seg', a, b, 半宽) | ('disc', c, r))]"""
    name = "svg.pcb.%s_pcb.svg" % mod_id
    names = z.namelist()
    if name not in names:
        cand = [n for n in names if n.startswith("svg.pcb.") and mod_id in n
                and n.endswith("_pcb.svg")]
        if not cand:
            raise SystemExit("✗ 这份 fzz 里没有 %s 的内嵌 PCB svg ✗" % mod_id)
        name = cand[0]
    svg = z.read(name).decode("utf-8")
    i0 = svg.index("<svg")
    head = svg[i0:svg.index(">", i0) + 1]
    w_mm = float(re.search(r'width="([\d.]+)mm"', head).group(1))
    vb = [float(v) for v in re.search(
        r'viewBox="([-\d.\s]+)"', head).group(1).split()]
    scale = w_mm / vb[2]
    shapes = []
    for lay in ("copper1", "copper0"):
        m = re.search(r'<g id="%s">(.*?)</g>' % lay, svg, re.S)
        if not m:
            continue
        for ln in re.finditer(r'<line x1="([-\d.]+)" y1="([-\d.]+)" '
                              r'x2="([-\d.]+)" y2="([-\d.]+)"[^>]*'
                              r'stroke-width="([\d.]+)"', m.group(1)):
            x1, y1, x2, y2, w = (float(v) for v in ln.groups())
            shapes.append((lay, ("seg", (x1, y1), (x2, y2), w / 2.0 * scale)))
        for ci in re.finditer(r'<circle cx="([-\d.]+)" cy="([-\d.]+)" '
                              r'r="([-\d.]+)"[^>]*stroke-width="([\d.]+)"',
                              m.group(1)):
            cx, cy, r, sw = (float(v) for v in ci.groups())
            shapes.append((lay, ("disc", (cx, cy), (r + sw / 2.0) * scale)))
    return shapes, (vb[0], vb[1]), scale


def to_board(shapes, off, scale, inst_mm):
    """svg 坐标 → 板坐标（mm）"""
    out = []
    for lay, s in shapes:
        if s[0] == "seg":
            _, a, b, hw = s
            pa = (inst_mm[0] + (a[0] - off[0]) * scale,
                  inst_mm[1] + (a[1] - off[1]) * scale)
            pb = (inst_mm[0] + (b[0] - off[0]) * scale,
                  inst_mm[1] + (b[1] - off[1]) * scale)
            out.append((lay, ("seg", pa, pb, hw)))
        else:
            _, c, r = s
            out.append((lay, ("disc",
                              (inst_mm[0] + (c[0] - off[0]) * scale,
                               inst_mm[1] + (c[1] - off[1]) * scale), r)))
    return out


def same_net(insts, coil_mis):
    """线圈自己那两张网（`<connects>` 顺着走 ✓）里的 modelIndex 集合 —— 这些压着线圈盘是对的 ✓"""
    conn = {}
    for mid, mi, body in insts:
        for cm in re.finditer(r'<connector connectorId="([^"]+)"[^>]*>(.*?)</connector>',
                              body, re.S):
            cid, cb = cm.groups()
            conn[(mi, cid)] = [(x.group(1), x.group(2)) for x in re.finditer(
                r'<connect connectorId="([^"]+)" modelIndex="(\d+)"', cb)]
    parent = {}

    def find(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for (mi, cid), vs in conn.items():
        for c2, m2 in vs:
            parent[find((mi, cid))] = find((m2, c2))
    roots = {find((mi, "connector%d" % k)) for mi in coil_mis for k in (0, 1)
             if (mi, "connector%d" % k) in parent}
    out = set()
    for (mi, cid) in list(parent):
        if find((mi, cid)) in roots:
            out.add(mi)
    return out


def main(argv):
    if not argv or argv[0].startswith("-"):
        raise SystemExit(__doc__)
    path = argv[0]
    clear = 0.15
    part = "NFC_Coil"
    for a in argv[1:]:
        if a.startswith("--clear="):
            clear = float(a.split("=", 1)[1])
        elif a.startswith("--part="):
            part = a.split("=", 1)[1]

    z = zipfile.ZipFile(path)
    fz = z.read(fz_name(z)).decode("utf-8")
    insts = instances(fz)

    coils = []
    for mid, mi, body in insts:
        if not mid.startswith(part):
            continue
        lay, geo = pcb_geometry(body)
        if lay is None:
            continue                            # 只在原理图里出现 ⇒ 不算
        inst_mm = (attr(geo, "x") * MM_PER_UNIT, attr(geo, "y") * MM_PER_UNIT)
        shapes, off, scale = coil_shapes(z, mid)
        coils.append((title(body, mid), mid, mi, lay,
                      to_board(shapes, off, scale, inst_mm)))
    if not coils:
        raise SystemExit("✗ 没找到 %s* 的 PCB 实例 ✗" % part)

    wires = []                                  # (件号, 件名, 层, 端点a, 端点b, 半宽)
    vias = []                                   # (件号, 件名, 圆心, 半径)
    exempt = ()                                 # 线圈自己的网（压着盘是对的，不算）
    for mid, mi, body in insts:
        lay, geo = pcb_geometry(body)
        if lay is None:
            continue
        name = title(body, mid)
        if "Wire" in mid and lay.endswith("trace"):
            a = (attr(geo, "x") * MM_PER_UNIT, attr(geo, "y") * MM_PER_UNIT)
            b = (a[0] + (attr(geo, "x1", 0) + attr(geo, "x2", 0)) * MM_PER_UNIT,
                 a[1] + (attr(geo, "y1", 0) + attr(geo, "y2", 0)) * MM_PER_UNIT)
            w = re.search(r'<wireExtras[^>]*mils="([\d.]+)"', body)
            hw = (float(w.group(1)) * 0.0254 / 2.0) if w else 0.1
            wires.append((mi, name, lay, a, b, hw))
        elif "Via" in mid:
            p = re.search(r'<property name="hole size" value="([\d.]+)mm,([\d.]+)mm"',
                          body)
            hole, ring = ((float(p.group(1)), float(p.group(2))) if p
                          else (0.3, 0.15))
            # ★ 过孔的 `<geometry>` 是**画布原点**、不是铜心 ✓（偏移见 part_box.ring_off_mm）
            off_ = PB.ring_off_mm(hole, ring)
            vias.append((mi, name, (attr(geo, "x") * MM_PER_UNIT + off_,
                                    attr(geo, "y") * MM_PER_UNIT + off_),
                         hole / 2 + ring))

    exempt = same_net(insts, [c[2] for c in coils])
    print("线圈件：%s" % "、".join("%s（%s）" % (c[0], c[1]) for c in coils))
    print("板上铜：导线 %d 根 ｜ 过孔 %d 个 ｜ 判据 铜到铜 ≥ %.3f mm"
          % (len(wires), len(vias), clear))
    bad = []
    for cname, cmid, cmi, clay, shapes in coils:
        for clayer, s in shapes:
            # 顶层走线/过孔只在铜型也在顶层时才可能撞；过孔是通孔 ⇒ 两层都比 ✓
            for wmi, wname, wlay, a, b, hw in wires:
                if wmi in exempt:
                    continue
                if clayer == "copper1" and wlay != "copper1trace":
                    continue
                if clayer == "copper0" and wlay != "copper0trace":
                    continue
                if s[0] == "seg":
                    d = d_seg_seg(a, b, s[1], s[2]) - hw - s[3]
                else:
                    d = d_pt_seg(s[1], a, b) - hw - s[2]
                if d < clear:
                    bad.append((d, cname, wname, wlay, a, b))
            for vmi, vname, p, r in vias:
                if vmi in exempt:
                    continue
                if s[0] == "seg":
                    d = d_pt_seg(p, s[1], s[2]) - r - s[3]
                else:
                    d = math.hypot(p[0] - s[1][0], p[1] - s[1][1]) - r - s[2]
                if d < clear:
                    bad.append((d, cname, vname, "via", p, p))
    if not bad:
        print("✓ 线圈铜型 ↔ 走线/过孔：全部 ≥ %.3f mm ✓" % clear)
        return 0
    bad.sort()
    seen = set()
    print("✗ 太近/压铜 %d 处 ✗：" % len(bad))
    for d, cname, name, lay, a, b in bad:
        key = (cname, name)
        if key in seen:
            continue
        seen.add(key)
        print("  · %-14s ↔ %-14s %-13s (%.2f,%.2f)->(%.2f,%.2f) 净距 %+.3f mm"
              % (cname, name, lay, a[0], a[1], b[0], b[1], d))
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
