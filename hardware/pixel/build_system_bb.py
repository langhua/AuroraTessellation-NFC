# -*- coding: utf-8 -*-
r"""**像素链系统总图** —— `pixel-system-breadboard.fzz`

★ 2026-12-18 用户要：**把三块面包板合到一个 Fritzing 文件里**（尽量与实物场景一致）：
  · 配电板（830，4 路）        ← `pixel-power-breadboard.fzz` 整套搬过来
  · T 节点小板 **×4**（SYB-170）← `pixel-tnode-breadboard.fzz` 搬 4 份
  · 像素台架 **×4**（830）      ← `pixel-breadboard116.fzz` 的**面包板视图**搬 4 份
  · 跨板线束按实物画出来（2 芯线 / 3P 线，颜色随网）

拓扑（`power-board.md` §0.3b；本图按 **1:1**：一路一 T 板一像素台架）：

```
   主控（烧录板，830）── 3P 线 ──▶ T1.PIG
   配电板 (830) ── 2 芯线 ──▶ Tk.X2      （4 路各一根：Jk → Tk.X2）
   T1 ──3P──▶ P1 ──3P──▶ T2 ──3P──▶ P2 ──▶ T3 ─▶ P3 ─▶ T4 ─▶ P4
```
（`Pk.J2` → `T(k+1).PIG` 是链上那三根 3P 线；链头 = 主控的 `J3`（链首 3P 座）→ `T1.PIG`。）

摆位（草图单位；9 单位 = 2.54 mm）：

| 块 | 源 | 位置 |
|---|---|---|
| 配电板 | `pixel-power-breadboard.fzz` | (0, 0)，内容 x −4.6…590、y 0…91 |
| **主控（烧录板）** | `pixel-master-breadboard.fzz` | (700, 0)，内容 x 695…1240、y 0…180 |
| T 节点 ×4 | `pixel-tnode-breadboard.fzz` | x = 195 + 600(k−1)、y = 290 |
| 像素台架 ×4 | `pixel-breadboard116.fzz` | x = 0 + 600(k−1)、y = 720 |

合并的三条硬规矩（都是踩过才知道的 ✓）：
1. **件名加板号前缀**（`T1_X1`／`P2_J1`），配电板那块不加 ⇒ `bb_probe` 按件名对 `EXPECT`
   才不会把 4 块板上的 `J1` 认成同一个件 ✓；前缀用**下划线**（`bb_probe` 按第一个点切件名 ✗ 不许带点）。
2. **modelIndex 每块子图 +1e8**（源稿最大 < 1e8 ✓）＋ 连 `connect` 里的引用一起挪 ⇒ 4 份
   `Breadboard1` 不会互相串 ✓。
3. 子图的**图例/脚注文字（`BreadboardLogoText`）一律不带进来**（各板自己那张图里看），
   整张系统图只留**一条总脚注 + 一张图例**。

闸门：
  · `bb_probe.py pixel-system-breadboard.fzz --nets=system-nets.py` —— 核**跨板线束**那 6 张网
    （`bb_probe` 自 2026-12-18 起支持多块板：孔按板实例 modelIndex 分命名空间 ✓）；
  · 每块子图自己的网表仍由各自那张图核（`--nets=power-board-nets.py` / `tnode-nets.py` /
    `pixel_bench_nets.py`）—— 本脚本另外**逐块自检「子图内部原来的连通一条没丢」** ✓。

用法: `py -3.13 -X utf8 build_system_bb.py`
      ⇒ `render_bb.py pixel-system-breadboard.fzz pixel-system-breadboard_preview.png`
      ⇒ `bb_probe.py … --nets=system-nets.py`
"""
import copy
import importlib.util
import re
import shutil
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_chain_iap_breadboard1 as B1                                     # noqa: E402

SRC_PB = HERE / "pixel-power-breadboard.fzz"
SRC_MS = HERE / "pixel-master-breadboard.fzz"      # ★ 主控（烧录板）＝ 链首那块（2026-12-18 补）
SRC_TN = HERE / "pixel-tnode-breadboard.fzz"
SRC_PX = HERE / "pixel-breadboard116.fzz"
OUT = HERE / "pixel-system-breadboard.fzz"
FZ_NAME = "pixel-system-breadboard.fz"
BUILD = HERE / "_work" / "_build_system_bb.fzz"
TOOLS = B1.TOOLS
LEGEND_ARGS = ["1900", "30", "12", "22", "-3"]
UI = "C:/Users/huaru/Documents/Fritzing/parts/user/"

MI_STEP = 100_000_000           # 每块子图的 modelIndex 偏移（源稿都 < 1e8 ✓）
WIRE_MI0 = 700_000_000          # 跨板线束的 modelIndex 起号

N = 4
PITCH = 600.0                   # 像素台架 / T 节点的列距
T_Y, T_DX = 290.0, 195.0        # ★ 往下挪了 100（给「主控板」那一排留出走线带 ✓）
P_Y = 720.0
PB_XY = (0.0, 0.0)              # 配电板：左上
MS_XY = (700.0, 0.0)            # 主控板（烧录板）：跟配电板同一排、在它右边 ✓

COL = {"5V": "#cc1414", "GND": "#404040", "DATA": "#418dd9"}     # 与 power-board-nets 一致 ✓

NOTES = [
    "★ 像素链**系统总图**（2026-12-18）：**主控（烧录板）** ＋ 配电板 ＋ T 节点小板 ×4 ＋ 像素台架 ×4，按**实物场景**摆在一起",
    "① 上排左 = 配电板（830，4 路）：5V_IN → 470µF+100nF → 4×0.5A PPTC → J1…J4（2P 座，1=5V、2=GND）",
    "① 上排右 = **主控/烧录板**（830）：U2 nanoCH32V203（USB-C 进 5V、USB 直连手机）→ U1 CH32V003（5V 线驱动）→ J3 链首 3P；J1/J2 是两路备用 5V 输出",
    "② 中排 = T 节点小板 ×4（SYB-170，17 列）：PIG 3P 尾线焊盘、X1 下游 3P 座、X2 回配电板的 2P 座",
    "③ 下排 = 像素台架 ×4（830）：每块 J1（3P 进）、J2（3P 出），板内 5V 经 CH213 隔离（J1.1↔J2.1 只是直通）",
    "④ 线束：主控 J3 ── 3P 线 ──▶ T1.PIG ｜ 配电板 Jk ── 2 芯线 ──▶ Tk.X2 ｜ Tk.X1 ── 3P 线 ──▶ Pk.J1 ｜ Pk.J2 ── 3P 线 ──▶ T(k+1).PIG",
    "⑤ 链尾 P4.J2 接下一段（或空着）；主控 J1/J2（备用 5V 输出）本图没接",
    "⚠ 5V 贯通：台架 J1.1↔J2.1 直通 ＋ 主控 J3.1 也是进链的 5V ⇒ 图上 4 路 5V 出线 ＋ 主控 USB-C 的 5V 全在**同一张网**（4 颗 PPTC 输出并在了一起）—— 见 power-board.md §0.3b 待定项",
    "⑥ 图例颜色只分 3 类（5V 红 / GND 黑 / DATA 蓝）；判据 system-nets.py（跨板线束 6 张网），各块子图自己的网表仍按各自那张图核",
]


def num(v):
    return ("%.4f" % v).rstrip("0").rstrip(".")


def _nets():
    spec = importlib.util.spec_from_file_location("sys_nets", str(HERE / "system-nets.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_src(path):
    z = zipfile.ZipFile(path)
    fz = [n for n in z.namelist() if n.endswith(".fz")][0]
    return ET.fromstring(z.read(fz)), z


def add_block(out_insts, bundle, src, dx, dy, prefix, mioff):
    """把一张子图的**面包板视图**整套搬进来（件 + 导线 + 板子），标题加前缀、modelIndex 挪号 ✓"""
    root, z = load_src(src)
    for n in z.namelist():
        if not n.endswith(".fz"):
            bundle[n] = z.read(n)
    sys.path.insert(0, str(TOOLS))
    import bb_legend3 as LG                                              # noqa: E402
    keep = []
    for inst in root.find("instances"):
        mid = inst.get("moduleIdRef") or ""
        if "LogoText" in mid:                       # 各板自己的图例/脚注 ⇒ 不带（整图只留一条 ✓）
            continue
        if LG.is_deco_stub(inst):                   # 各板自己图例那几根**色条**也一并去掉 ✓
            continue
        v = inst.find("views")
        if v is None or v.find("breadboardView") is None:
            continue
        keep.append(inst)
    kept_mi = {inst.get("modelIndex") for inst in keep}
    titles = {}
    for inst in keep:
        e = copy.deepcopy(inst)
        v = e.find("views")
        for c in list(v):
            if c.tag != "breadboardView":
                v.remove(c)
        t = e.find("title")
        old = (t.text or "").strip()
        t.text = prefix + old
        geo = v.find("breadboardView").find("geometry")
        geo.set("x", num(float(geo.get("x") or 0) + dx))
        geo.set("y", num(float(geo.get("y") or 0) + dy))
        e.set("modelIndex", str(int(e.get("modelIndex")) + mioff))
        for c in e.iter("connect"):
            m = c.get("modelIndex")
            if m is not None and m in kept_mi:
                c.set("modelIndex", str(int(m) + mioff))
        out_insts.append(e)
        titles[old] = e
    return titles


def _anchors(fzp_path):
    sys.path.insert(0, str(TOOLS))
    import bb_precheck as BPC                                            # noqa: E402
    return BPC.anchors(fzp_path)


def cpos(inst, cid):
    """一只脚的**绝对坐标**（草图单位）：局部锚点 → 实例 `<transform>` → 加 `<geometry>` 平移 ✓"""
    sys.path.insert(0, str(TOOLS))
    import part_box as pbox                                              # noqa: E402
    geo = inst.find("views/breadboardView").find("geometry")
    gx, gy = float(geo.get("x") or 0), float(geo.get("y") or 0)
    m = pbox.tf_of(geo)
    anc = _anchors(pbox.localize_fzp(inst.get("path")))[cid]
    ax, ay = pbox.apply(m, anc[0], anc[1])
    return (gx + ax, gy + ay)


def rev(inst, conn_id, wire_mi, wire_conn):
    """在零件的这只脚上补一条「我接了这根线」的反向 `<connect>` ✓（Fritzing 双向存 ✓）"""
    for cm in inst.find("views/breadboardView").iter("connector"):
        if cm.get("connectorId") == conn_id:
            cs = cm.find("connects")
            if cs is None:
                cs = ET.SubElement(cm, "connects")
            ET.SubElement(cs, "connect", {"connectorId": wire_conn,
                                          "modelIndex": str(wire_mi),
                                          "layer": "breadboardWire"})
            return
    raise SystemExit("✗ 找不到 connector %s（%s）" % (conn_id, inst.findtext("title")))


def add_wire(insts, mi0, pts, color, a, b):
    """折线：`pts` 各段首尾相接；两端分别落在 `a` / `b` = (connectorId, 件 instance) 上 ✓"""
    last = len(pts) - 2
    for i in range(len(pts) - 1):
        c0 = (a[0], a[1].get("modelIndex"), "breadboard") if i == 0 else \
             ("connector1", mi0 + i - 1, "breadboardWire")
        c1 = (b[0], b[1].get("modelIndex"), "breadboard") if i == last else \
             ("connector0", mi0 + i + 1, "breadboardWire")
        insts.append(ET.fromstring(B1.wire_seg(mi0 + i, pts[i], pts[i + 1], color, c0, c1)))
    rev(a[1], a[0], mi0, "connector0")
    rev(b[1], b[0], mi0 + last, "connector1")
    return mi0 + last + 1


def _groups(path):
    """这张草图里「哪些脚是连通的」—— 自备的小并查集 ✓（口径同 `bb_probe`：只看 `<connect>`
    ＋ 板子 `<buses>`，不看几何；孔按板实例 modelIndex 分命名空间 ✓）
    ⇒ {根: [脚名…]}（只收零件脚 `件名.connectorN` ✓）
    """
    sys.path.insert(0, str(TOOLS))
    import part_box as pbox                                              # noqa: E402
    with zipfile.ZipFile(path) as z:
        fz = [n for n in z.namelist() if n.endswith(".fz")][0]
        root = ET.fromstring(z.read(fz))

    par = {}

    def find(a):
        par.setdefault(a, a)
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a

    def uni(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            par[rb] = ra

    boards, by_mi, wire_mis = {}, {}, set()
    for inst in root.iter("instance"):
        bv = inst.find("views/breadboardView")
        if bv is None:
            continue
        mi = inst.get("modelIndex")
        mid = inst.get("moduleIdRef") or ""
        if mid.startswith("Wire"):
            wire_mis.add(mi)
        elif mid.endswith("BreadboardLogoTextModuleID"):
            continue
        elif "breadboard" in mid.lower():
            boards[mi] = inst
        else:
            by_mi[mi] = inst
    for mi, inst in boards.items():
        br = ET.parse(pbox.localize_fzp(inst.get("path"))).getroot()
        holes = {c.get("id") for c in br.iter("connector")
                 if (c.get("id") or "").startswith("pin")}
        for h in holes:
            find("H:%s:%s" % (mi, h))
        for bus in br.iter("bus"):
            mem = set()
            for d in bus.iter():
                if d is bus:
                    continue
                for k, v in d.attrib.items():
                    if k in ("id", "connectorId", "connector", "member") and v in holes:
                        mem.add(v)
            mem = sorted(mem)
            for h in mem[1:]:
                uni("H:%s:%s" % (mi, mem[0]), "H:%s:%s" % (mi, h))
    for inst in root.iter("instance"):
        bv = inst.find("views/breadboardView")
        if bv is None:
            continue
        mi = inst.get("modelIndex")
        mid = inst.get("moduleIdRef") or ""
        for cm in bv.iter("connector"):
            cid = cm.get("connectorId")
            if mi in boards:
                me = "H:%s:%s" % (mi, cid)
            elif mid.startswith("Wire"):
                me = "W:%s" % mi
            elif mid.endswith("BreadboardLogoTextModuleID"):
                continue
            else:
                me = "P:%s.%s" % ((inst.findtext("title") or "").strip(), cid)
            find(me)
            for c in cm.iter("connect"):
                tm, tc = c.get("modelIndex"), c.get("connectorId")
                if tm in boards:
                    tg = "H:%s:%s" % (tm, tc)
                elif tm in wire_mis:
                    tg = "W:%s" % tm
                elif tm in by_mi:
                    tg = "P:%s.%s" % ((by_mi[tm].findtext("title") or "").strip(), tc)
                else:
                    continue
                uni(me, tg)
    out = {}
    for node in list(par):
        if node.startswith("P:"):
            out.setdefault(find(node), []).append(node[2:])
    return out


def selfcheck():
    """逐块自检：**子图内部原来连通的脚，合并后仍然连通**（一条都不许断 ✓）
    —— 用各自那张子图（源稿）算一遍"哪些脚是一片"，再在合并图里逐对验 ✓。"""
    merged = _groups(OUT)
    root_of = {}
    for r, pins in merged.items():
        for p in pins:
            root_of[p] = r

    bad, n_ok = [], 0
    for block, src, prefix in ([("PB", SRC_PB, "")] + [("MS", SRC_MS, "M_")] +
                               [("T%d" % k, SRC_TN, "T%d_" % k) for k in range(1, N + 1)] +
                               [("P%d" % k, SRC_PX, "P%d_" % k) for k in range(1, N + 1)]):
        for pins in _groups(src).values():
            if len(pins) < 2:
                continue
            roots = {root_of.get(prefix + p) for p in pins}
            if len(roots) != 1 or None in roots:
                bad.append("%s：%s 原来是一片、合并后不在一起了 ✗" % (block, ", ".join(sorted(pins)[:4])))
            else:
                n_ok += 1
    if bad:
        print("\n".join("✗ " + b for b in bad[:8]))
        raise SystemExit("✗ 子图连通性自检不过（%d 处）" % len(bad))
    print("自检：10 块子图的内部连通 **%d 片全都还在** ✓（一片都没断）" % n_ok)
    return 0


def main():
    z = zipfile.ZipFile(SRC_PB)
    fz = [n for n in z.namelist() if n.endswith(".fz")][0]
    head = z.read(fz).decode("utf-8")
    head = head[:head.index("<instances>") + len("<instances>")]
    head = re.sub(r"\s*<boards>.*?</boards>", "", head, flags=re.S)

    blocks = {}
    insts = []
    bundle = {}

    blocks["PB"] = add_block(insts, bundle, SRC_PB, PB_XY[0], PB_XY[1], "", 0)
    blocks["MS"] = add_block(insts, bundle, SRC_MS, MS_XY[0], MS_XY[1], "M_", 1 * MI_STEP)
    for k in range(1, N + 1):
        blocks["T%d" % k] = add_block(insts, bundle, SRC_TN,
                                      (k - 1) * PITCH + T_DX, T_Y, "T%d_" % k,
                                      (1 + k) * MI_STEP)
    for k in range(1, N + 1):
        blocks["P%d" % k] = add_block(insts, bundle, SRC_PX,
                                      (k - 1) * PITCH, P_Y, "P%d_" % k, (1 + N + k) * MI_STEP)

    def find(block, title):
        return blocks[block][title]

    col = _nets().COLOR
    c5, cg, cd = col["CHAIN_5V"], col["CHAIN_GND"], col["CHAIN_DATA"]
    mi = WIRE_MI0
    n_wire = 0

    # ① 配电板 Jk → T_k.X2（2 芯线：5V / GND）—— 走「配电板 ↔ T 板」那条空带
    for k in range(1, N + 1):
        j = find("PB", "J%d" % k)
        x2 = find("T%d" % k, "X2")
        for jj, (cid, color) in enumerate((("connector0", c5), ("connector1", cg))):
            pa, pb = cpos(j, cid), cpos(x2, cid)
            lane = 232.0 + 7.0 * (2 * (k - 1) + jj)     # 走「配电板/主控」下面那条带（180..290）✓
            mi = add_wire(insts, mi, [pa, (pa[0], lane), (pb[0], lane), pb], color,
                          (cid, j), (cid, x2))
            n_wire += 3

    # ② T_k.X1（下游 3P 座）→ P_k.J1（像素台架 3P 进）—— 3 根平行直连 ✓
    for k in range(1, N + 1):
        x1 = find("T%d" % k, "X1")
        pj1 = find("P%d" % k, "J1")
        for cid, color in (("connector0", c5), ("connector1", cg), ("connector2", cd)):
            mi = add_wire(insts, mi, [cpos(x1, cid), cpos(pj1, cid)], color,
                          (cid, x1), (cid, pj1))
            n_wire += 1

    # ③ P_k.J2 → T_{k+1}.PIG（链上那根 3P 线）—— 借 P_k / P_{k+1} 之间的过道绕上去
    for k in range(1, N):
        pj2 = find("P%d" % k, "J2")
        pig = find("T%d" % (k + 1), "PIG")
        for jj, (cid, color) in enumerate((("connector0", c5), ("connector1", cg),
                                           ("connector2", cd))):
            pa, pb = cpos(pj2, cid), cpos(pig, cid)
            ybot = 980.0 + 11.0 * jj
            corridor = (k - 1) * PITCH + 545.0 + 11.0 * jj
            lane = 445.0 + 11.0 * jj
            pts = [pa, (pa[0], ybot), (corridor, ybot), (corridor, lane), (pb[0], lane), pb]
            mi = add_wire(insts, mi, pts, color, (cid, pj2), (cid, pig))
            n_wire += 5

    # ④ 主控板 J3（链首 3P 座）→ T1.PIG（3P 尾线焊盘）—— 链头那根 3P 线 ✓
    mj3 = find("MS", "J3")
    t1pig = find("T1", "PIG")
    for jj, (cid, color) in enumerate((("connector0", c5), ("connector1", cg),
                                       ("connector2", cd))):
        pa, pb = cpos(mj3, cid), cpos(t1pig, cid)
        lane = 195.0 + 12.0 * jj                 # 主控排下面、配电板那组线上面 ✓
        mi = add_wire(insts, mi, [pa, (pa[0], lane), (pb[0], lane), pb], color,
                      (cid, mj3), (cid, t1pig))
        n_wire += 3

    body = (head + "\n" + "".join(ET.tostring(e, encoding="unicode") for e in insts)
            + "\n    </instances>\n</module>\n")

    BUILD.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(BUILD, "w", zipfile.ZIP_DEFLATED) as zo:
        zo.writestr(FZ_NAME, body.encode("utf-8"))
        for n_, data in sorted(bundle.items()):
            zo.writestr(n_, data)

    print("块：主控 1 ＋ 配电板 1 ＋ T 节点 %d ＋ 像素台架 %d｜实例 %d 个｜跨板线束 %d 段｜包头文件 %d 个"
          % (N, N, len(insts), n_wire, len(bundle)))

    shutil.copyfile(BUILD, OUT)
    add_legend(OUT, col)
    B1.add_notes(OUT, NOTES, y0=1050.0)
    print("wrote %s" % OUT)
    selfcheck()
    return 0

def add_legend(path, colors):
    """图例（3 行）：借 `bb_legend3` 的 `make_text` / `make_stub` 画 ✓

    ★ 不走 `bb_legend3` 那个"删旧图例/装饰色条"的步骤 —— 它靠"导线有没有 connectors"认装饰，
      而 `pixel-breadboard116.fzz` 里有 **200 根只在 schematicView 声明 connectors** 的导线，
      搬进本图（只留面包板视图）之后就成了"没 connectors 的导线" ⇒ 会被当装饰删掉 ✗✗
      （实测丢了 818 段）。本图是**新建**的，没有旧图例要清 ⇒ 只画新的就完事 ✓。
    """
    sys.path.insert(0, str(TOOLS))
    import bb_legend3 as LG                                              # noqa: E402
    with zipfile.ZipFile(path) as z:
        files = {n: z.read(n) for n in z.namelist()}     # ★ 先全读进内存：下面要用同一个路径重写 ✓
    name = [n for n in files if n.endswith(".fz")][0]
    root = ET.fromstring(files[name])
    host = root.find("instances")
    zt = zipfile.ZipFile(SRC_PB)
    nt = [n for n in zt.namelist() if n.endswith(".fz")][0]
    rt = ET.fromstring(zt.read(nt))
    tmpl_txt = next(e for e in rt.iter("instance")
                    if (e.get("moduleIdRef") or "").endswith("BreadboardLogoTextModuleID"))
    tmpl_stub = next(e for e in rt.iter("instance")
                     if (e.get("moduleIdRef") or "").startswith("Wire")
                     and e.find("views/breadboardView") is not None)
    x0, y0, dy, tgap, tdy = [float(v) for v in LEGEND_ARGS]
    next_mi = max(int(i.get("modelIndex")) for i in root.iter("instance")) + 1
    xt = x0 + LG.STUB + LG.GAP
    host.append(LG.make_text(tmpl_txt, next_mi, "图例：", "#333333", xt, y0,
                             LG.W_CJK * 3, LG.H_TITLE, LG.FONT_ROW))
    next_mi += 1
    for i, (net, color) in enumerate(colors.items(), start=1):
        y = y0 + tgap + (i - 1) * dy
        host.append(LG.make_stub(tmpl_stub, next_mi, color, x0, y))
        next_mi += 1
        host.append(LG.make_text(tmpl_txt, next_mi, net, color, xt, y + tdy,
                                 LG.W_CHAR * len(net), LG.H_ROW, LG.FONT_ROW))
        next_mi += 1
    body = b'<?xml version="1.0" encoding="utf-8"?>\n' + ET.tostring(root, encoding="utf-8")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as o:
        for n, data in files.items():
            o.writestr(n, body if n == name else data)
    print("图例 %d 行 ✓（位置 x0=%.0f y0=%.0f）" % (len(colors), x0, y0))


if __name__ == "__main__":
    raise SystemExit(main())
