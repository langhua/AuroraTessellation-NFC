# -*- coding: utf-8 -*-
r"""**「主控（烧录板）＋ 配电（4 路）」合并板**（同为一块 830）——
`pixel-power-master-breadboard.fzz`

★ 2026-12-18 用户：「感觉系统板和电源板可以合并？」⇒ 定：**合成一块 830**，
  **5V 并成一根、由主控 USB-C 供**（`JIN` 端子只当备用/监测，外面不接 5V）。

为什么不能直接叠到一块板上（踩点）：
  · 配电板 row F 占了列 3…49 的一串列 ⇒ 主控的 `U1` 转接板（原 col 35…44，跨 C/G 两行）
    的 G 行脚正好落在 37/39/40/42 列 ⇒ 和 `F3`、`J3`、`F4` 的脚**同一个 F–J 铜片 = 短路** ✗；
    `J1`(46/47) 撞 `F4`、`J2`(48/49) 撞 `J4`，轨 `W` 上 col 33 两边也要用。
  ⇒ **配电板一个字不动**，只把主控那半边挪到空列里：
    `U1` → **col 53…62**（配电板够不到的右端，A–E / F–J 两边都空）；
    `M_J1` → 34F/35F；`M_J2` → 16F/17F；`M_J3` → 48E/49E/50E（A–E 半区 row E）（都是配电板没占的列）；
    `M_U2`（nanoCH32V203，本来就悬空）→ 浮放在**板子下面**。
  ⇒ 主控那 **35 根线全部重布**（配电板那 18 根原样不动 ✓）。

摆位（草图单位；9 单位 = 2.54 mm）：

| 件 | 孔 | 备注 |
|---|---|---|
| 配电板 11 件 | **row J**（线在 row F），列 3…49 | 与 `pixel-power-breadboard.fzz` **完全一致** ✓ |
| `M_U1` `CH32V003F4U6` | col 51…60（C 行 10 脚 ＋ G 行 10 脚）| 原 col 35…44 **右移 16 列**（dx=+144）|
| `M_J1` `PinHeader-1x2` | 34F / 35F（线在 34J/35J）| 原 46F/47F（dx=−108）|
| `M_J2` `PinHeader-1x2` | 16F / 17F（线在 16J/17J）| 原 48F/49F（dx=−288）|
| `M_J3` `SH-1.0-3P-V` | 48E / 49E / 50E（线在 48D/49D/50D）| **链首**（A–E 半区 row E；body 76.5…112.5 往上长）|
| `M_U2` `CH32V203C8T6` | 悬空（浮放在**板子右边** x≈600…784）| 4 根杜邦线：G→(61,X)、5V→(59,W)、A9→(62,C)、A10→(61,C) |

线（新加的 10 根直跳线 ＋ 5 根折线）：
  主控的 5V/GND 一律先跳上 **`Y`/`Z`**（`M_U1`、`M_J1`、`M_J2`、`M_J3` 各两根短竖线），
  再用 `58W↔58Y`、`60X↔60Z` 两根并进配电板的 **`W`/`X`** ✓（原来 master 那张稿就是这么干的）。

用法: `py -3.13 -X utf8 build_power_master_bb.py`
      ⇒ `render_bb.py … pixel-power-master-breadboard_preview.png`
      ⇒ `bb_probe.py … --nets=power-master-nets.py` ／ `bb_precheck.py …`
"""
import copy
import importlib.util
import re
import subprocess
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_chain_iap_breadboard1 as B1                                     # noqa: E402

SRC_PB = HERE / "pixel-power-breadboard.fzz"
SRC_MS = HERE / "pixel-master-breadboard.fzz"
OUT = HERE / "pixel-power-master-breadboard.fzz"
FZ_NAME = "pixel-power-master-breadboard.fz"
BUILD = HERE / "_work" / "_build_power_master_bb.fzz"
TOOLS = B1.TOOLS
LEGEND_ARGS = ["850", "12", "12", "19", "-3"]
UI = "C:/Users/huaru/Documents/Fritzing/parts/user/"

MI_WIRE0 = 90026101          # 新加的导线起号（两块源稿最大 90024139 / 90023129 ⇒ 不撞 ✓）

# ── 主控零件的新孔位（connector 顺序 = .fzp 连接器号 ✓）──────────────────────────
MOVE = {
    #  U1 原 col 35…44：c0…c9 在 G 行（44→35）、c10…c19 在 C 行（35→44）；c20 = EPAD 不插孔
    #  ★ 两处按 `bb_precheck` ⑨（本体不重叠）挪出来的：U1 右移到 col 53…62（原来 51…60 时
    #    左边压着 `J4` 1.27 mm ✗）；`M_J3` 干脆放到 **A–E 半区 row A 45/46/47**
    #    （原来放 row J 时压着 `C_BULK` 1.47 mm ✗，而且 DATA 脚那一列下面全是 PPTC 本体）
    "U1": ("M_U1", ["pin%dG" % (62 - i) for i in range(10)] +
                   ["pin%dC" % (53 + i) for i in range(10)]),      # 20 脚（EPAD 不在面包板视图里）
    # ★★ 2026-12-19「一孔一样东西」：
    #   M_J1/M_J2 的线是接**上轨** Y/Z（在脚上面）⇒ 脚插 **row F**、线插同列 **row J** ✓；
    #   M_J3 放 **A–E 半区 row E**（body 76.5…112.5，往**上**长）⇒ 线插同列 **row D**，
    #   再往下接 W/X 轨（不跨过自己的脚孔 ✓）。
    "J1": ("M_J1", ["pin34F", "pin35F"]),
    "J2": ("M_J2", ["pin16F", "pin17F"]),
    "J3": ("M_J3", ["pin48E", "pin49E", "pin50E"]),
}
#  U2 = nanoCH32V203：整块悬空 ⇒ 只挪位置（原来 (83.342, 38.342)）
U2_XY = (600.0, 38.342)     # ★ 浮放在板子**右边**（放板子下面时，系统总图里那些跨板线会压着它 ✗）

# ── 新加的直跳线（孔↔孔）─────────────────────────────────────────────────────
HOLE_WIRES = [
    ("5V_IN", "pin57J", "pin57Y"),      # M_U1 VDD（脚在 57G）
    ("GND",   "pin59J", "pin59Z"),      # M_U1 VSS（脚在 59G）
    ("5V_IN", "pin34J", "pin34Y"),      # M_J1.1（脚在 34F）
    ("GND",   "pin35J", "pin35Z"),      # M_J1.2（脚在 35F）
    ("5V_IN", "pin16J", "pin16Y"),      # M_J2.1（脚在 16F）
    ("GND",   "pin17J", "pin17Z"),      # M_J2.2（脚在 17F）
    ("5V_IN", "pin48D", "pin48W"),      # M_J3.1 → W 轨（脚在 48E）
    ("GND",   "pin49D", "pin49X"),      # M_J3.2 → X 轨（脚在 49E）
    # ★ 轨并线挪到 col 51 / 52（`J4` 与 `M_U1` 之间那条空列 ✓）：原来放 58/60 列时，
    #   这两根竖线正好从 `M_U1`（col 53…62）的脚上穿过去 ⇒ `bb_compare` 报「遮挡接线孔」✗。
    ("5V_IN", "pin51W", "pin51Y"),      # 轨并线 W↔Y（主控 5V → 配电板 W）
    ("GND",   "pin52X", "pin52Z"),      # 轨并线 X↔Z
]

NOTES = [
    "★ 主控（烧录板）＋ 配电（4 路）**合并板**（2026-12-18 用户定）：一块 830 装下两块 —— 配电板那一半**一个字没动**，主控挪列",
    "① 配电板：件脚插 row J（col 3…49）、导线插同列 row F；5V_IN → 470µF+100nF → 4×0.5A PPTC → J1…J4（2P 座，1=CHk_5V、2=GND）",
    "② 主控：M_U2 nanoCH32V203（浮放在板右边，4 根杜邦线）→ M_U1 CH32V003（col 53…62，5V 线驱动）→ M_J3 链首 3P（脚 48E/49E/50E）",
    "③ 主控 5V/GND 上轨 Y/Z：M_U1 脚 57G/59G → 线 57J/59J；M_J1 脚 34F/35F → 线 34J/35J；M_J2 脚 16F/17F → 线 16J/17J；再 51W-51Y、52X-52Z 并进 W/X",
    "④ 5V 由主控 USB-C 供（用户定）：主控 5V 与配电板 5V_IN 是同一张网；JIN 端子只当备用/监测，**外面不接 5V**",
    "⑤ M_U2 杜邦线：G→(61,X) ｜ 5V→(59,W) ｜ A9→(62,B) ｜ A10→(61,B)（同片孔，脚在 C 行）｜ M_J3.3 线孔(50D)→(58,B)（链 DATA）",
    "⑥ 原来的两块板（pixel-power-breadboard / pixel-master-breadboard）仍单独留着；网表见 power-master-nets.py",
]


def num(v):
    return B1.num(v)


def _nets():
    spec = importlib.util.spec_from_file_location("pm_nets", str(HERE / "power-master-nets.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load(path):
    z = zipfile.ZipFile(path)
    fz = [n for n in z.namelist() if n.endswith(".fz")][0]
    return ET.fromstring(z.read(fz)), z


def strip_views_keep_bb(inst):
    v = inst.find("views")
    for c in list(v):
        if c.tag != "breadboardView":
            v.remove(c)


def clear_connects(inst):
    for cm in inst.find("views/breadboardView").iter("connector"):
        cs = cm.find("connects")
        if cs is not None:
            for c in list(cs):
                cs.remove(c)


def set_hole(inst, conn_id, hole):
    """给某只脚加「我插在这颗孔上」的 `<connect>`（没有 `connects` 就新建 ✓）"""
    for cm in inst.find("views/breadboardView").iter("connector"):
        if cm.get("connectorId") != conn_id:
            continue
        cs = cm.find("connects")
        if cs is None:
            cs = ET.SubElement(cm, "connects")
        if hole:
            ET.SubElement(cs, "connect", {"connectorId": hole, "modelIndex": B1.BOARD_MI,
                                          "layer": "breadboardbreadboard"})
        return cm
    raise SystemExit("✗ %s 没有 %s" % (inst.findtext("title"), conn_id))


def conn_of(inst, conn_id):
    for cm in inst.find("views/breadboardView").iter("connector"):
        if cm.get("connectorId") == conn_id:
            return cm
    raise SystemExit("✗ %s 没有 %s" % (inst.findtext("title"), conn_id))


def add_wire_ref(inst, conn_id, wire_mi, wire_conn):
    cm = conn_of(inst, conn_id)
    cs = cm.find("connects")
    if cs is None:
        cs = ET.SubElement(cm, "connects")
    ET.SubElement(cs, "connect", {"connectorId": wire_conn, "modelIndex": str(wire_mi),
                                  "layer": "breadboardWire"})


def anchors(path):
    sys.path.insert(0, str(TOOLS))
    import bb_precheck as BPC                                            # noqa: E402
    import part_box as pbox                                              # noqa: E402
    return BPC.anchors(pbox.localize_fzp(path))


def pin_xy(inst, conn_id):
    sys.path.insert(0, str(TOOLS))
    import part_box as pbox                                              # noqa: E402
    geo = inst.find("views/breadboardView").find("geometry")
    gx, gy = float(geo.get("x") or 0), float(geo.get("y") or 0)
    m = pbox.tf_of(geo)
    ax, ay = anchors(inst.get("path"))[conn_id]
    px, py = pbox.apply(m, ax, ay)
    return (gx + px, gy + py)


def wire_holes(insts, mi, net, a, b, color):
    """孔↔孔 的直跳线（两段都落在孔上 ✓）"""
    xml = B1.wire_block(mi, a, b, color)
    e = ET.fromstring(xml)
    insts.append(e)
    return mi + 1


def wire_path(insts, mi0, pts, color, pa, pb):
    """折线：`pa` / `pb` = (connectorId, 件 instance)；两端落在件脚上、中间 wire↔wire ✓"""
    last = len(pts) - 2
    for i in range(len(pts) - 1):
        c0 = (pa[0], pa[1].get("modelIndex"), "breadboard") if i == 0 else \
             ("connector1", mi0 + i - 1, "breadboardWire")
        c1 = (pb[0], pb[1].get("modelIndex"), "breadboard") if i == last else \
             ("connector0", mi0 + i + 1, "breadboardWire")
        insts.append(ET.fromstring(B1.wire_seg(mi0 + i, pts[i], pts[i + 1], color, c0, c1)))
    add_wire_ref(pa[1], pa[0], mi0, "connector0")
    add_wire_ref(pb[1], pb[0], mi0 + last, "connector1")
    return mi0 + last + 1


def wire_holes_path(insts, mi0, pts, color, hole_a, hole_b):
    """折线：**两端都落在孔上**（孔↔孔）✓ —— 让 `bb_compare` 认得出「这根线的两头在哪两颗孔」"""
    last = len(pts) - 2
    for i in range(len(pts) - 1):
        c0 = (hole_a, B1.BOARD_MI, "breadboardbreadboard") if i == 0 else \
             ("connector1", mi0 + i - 1, "breadboardWire")
        c1 = (hole_b, B1.BOARD_MI, "breadboardbreadboard") if i == last else \
             ("connector0", mi0 + i + 1, "breadboardWire")
        insts.append(ET.fromstring(B1.wire_seg(mi0 + i, pts[i], pts[i + 1], color, c0, c1)))
    return mi0 + last + 1


def wire_to_hole(insts, mi0, pts, color, pa, hole):
    """折线：起点在件脚上、终点落在孔上（`pin{n}{r}`）✓"""
    last = len(pts) - 2
    for i in range(len(pts) - 1):
        c0 = (pa[0], pa[1].get("modelIndex"), "breadboard") if i == 0 else \
             ("connector1", mi0 + i - 1, "breadboardWire")
        c1 = (hole, B1.BOARD_MI, "breadboardbreadboard") if i == last else \
             ("connector0", mi0 + i + 1, "breadboardWire")
        insts.append(ET.fromstring(B1.wire_seg(mi0 + i, pts[i], pts[i + 1], color, c0, c1)))
    add_wire_ref(pa[1], pa[0], mi0, "connector0")
    return mi0 + last + 1


def rebuild_board(insts, board):
    """按「谁声明插在哪颗孔上」重建板子实例的孔表（双向一一对应 ✓）—— `bb_precheck` ⑧ 要它。"""
    peers = {}
    for inst in insts:
        if inst is board:
            continue
        bv = inst.find("views/breadboardView")
        if bv is None:
            continue
        mid = inst.get("moduleIdRef") or ""
        layer = "breadboardWire" if mid.startswith("Wire") else "breadboard"
        mi = inst.get("modelIndex")
        for cm in bv.iter("connector"):
            cid = cm.get("connectorId")
            cs = cm.find("connects")
            if cs is None:
                continue
            for c in cs:
                if c.get("modelIndex") == B1.BOARD_MI and c.get("layer") == "breadboardbreadboard":
                    peers.setdefault(c.get("connectorId"), []).append((cid, mi, layer))
    bv = board.find("views/breadboardView")
    old = bv.find("connectors")
    if old is not None:
        bv.remove(old)
    bx = ET.SubElement(bv, "connectors")
    for hole in sorted(peers, key=lambda h: (B1.ROW_Y[re.fullmatch(r"pin(\d+)([A-Z])", h).group(2)],
                                             int(re.fullmatch(r"pin(\d+)([A-Z])", h).group(1)))):
        cm = ET.SubElement(bx, "connector", {"connectorId": hole, "layer": "breadboardbreadboard"})
        ET.SubElement(cm, "geometry", {"x": "0", "y": "0"})
        cs = ET.SubElement(cm, "connects")
        for cid, mi, layer in peers[hole]:
            ET.SubElement(cs, "connect", {"connectorId": cid, "modelIndex": mi, "layer": layer})
    return len(peers)


def main():
    z = zipfile.ZipFile(SRC_PB)
    fz = [n for n in z.namelist() if n.endswith(".fz")][0]
    head = z.read(fz).decode("utf-8")
    head = head[:head.index("<instances>") + len("<instances>")]
    head = re.sub(r"\s*<boards>.*?</boards>", "", head, flags=re.S)

    sys.path.insert(0, str(TOOLS))
    import bb_legend3 as LG                                              # noqa: E402

    bundle = {}
    insts = []
    board = None

    # ── ① 配电板那一半：整套搬（板子 + 11 件 + 18 根导线）；图例/脚注/色条不带 ✓ ──
    root, zz = load(SRC_PB)
    for n in zz.namelist():
        if not n.endswith(".fz"):
            bundle[n] = zz.read(n)
    for inst in root.find("instances"):
        mid = inst.get("moduleIdRef") or ""
        if "LogoText" in mid or LG.is_deco_stub(inst):
            continue
        e = copy.deepcopy(inst)
        strip_views_keep_bb(e)
        if "breadboard" in mid.lower() and board is None:
            board = e
        insts.append(e)

    # ── ② 主控那一半：五个件搬过来、改名 M_*、挪位；导线全部重布 ✓ ──────────────
    root, zm = load(SRC_MS)
    for n in zm.namelist():
        if not n.endswith(".fz"):
            bundle[n] = zm.read(n)
    ms_parts, ms_old = {}, {}
    for inst in root.find("instances"):
        t = (inst.findtext("title") or "").strip()
        mid = inst.get("moduleIdRef") or ""
        if mid.startswith("Wire") or "breadboard" in mid.lower():
            continue
        if t not in ("U1", "U2", "J1", "J2", "J3"):
            continue
        e = copy.deepcopy(inst)
        strip_views_keep_bb(e)
        old = {}
        for cm in e.find("views/breadboardView").iter("connector"):
            cs = cm.find("connects")
            if cs is None:
                continue
            for cc in cs:
                if cc.get("modelIndex") == B1.BOARD_MI:
                    old[cm.get("connectorId")] = cc.get("connectorId")
        clear_connects(e)
        ms_parts[t] = e
        ms_old[t] = old
    if set(ms_parts) != {"U1", "U2", "J1", "J2", "J3"}:
        raise SystemExit("✗ 主控那张稿里的件不全：%s" % sorted(ms_parts))

    for key, (new_title, holes) in MOVE.items():
        e = ms_parts[key]
        old = ms_old[key]
        dx = dy = None
        for i, h in enumerate(holes):
            cid = "connector%d" % i
            if h and old.get(cid):
                ox, oy = B1.hole_xy(old[cid])
                nx, ny = B1.hole_xy(h)
                dx, dy = nx - ox, ny - oy
                break
        if dx is None:
            raise SystemExit("✗ %s 算不出平移量（旧孔对不上新孔）" % key)
        geo = e.find("views/breadboardView").find("geometry")
        geo.set("x", num(float(geo.get("x") or 0) + dx))
        geo.set("y", num(float(geo.get("y") or 0) + dy))
        e.find("title").text = new_title
        for i, h in enumerate(holes):
            set_hole(e, "connector%d" % i, h)
        insts.append(e)
        ms_parts[key] = e

    u2 = ms_parts["U2"]
    u2.find("title").text = "M_U2"
    g2 = u2.find("views/breadboardView").find("geometry")
    g2.set("x", num(U2_XY[0]))
    g2.set("y", num(U2_XY[1]))
    insts.append(u2)

    col = _nets().COLOR
    mi = MI_WIRE0
    n_wire = 0
    for net, a, b in HOLE_WIRES:
        mi = wire_holes(insts, mi, net, a, b, col[net])
        n_wire += 1

    u1 = ms_parts["U1"]
    j3 = ms_parts["J3"]
    a9, a10 = pin_xy(u2, "connector29"), pin_xy(u2, "connector30")
    p5v, pgnd = pin_xy(u2, "connector49"), pin_xy(u2, "connector46")
    # ★ 2026-12-19「一孔一样东西」：M_U1 的 C 行脚（53C…62C）⇒ 导线插**同列 row B**
    #   （`58B` 等）—— 同一 5 孔铜片 ✓（原来直接插在 58C 的脚孔上 ✗）
    pd2 = B1.hole_xy("pin58B")        # M_U1.PD2 那一列（58）的 row B

    # 链 DATA：M_J3.3 的线孔 (50D) → M_U1.PD2 那列的 58B。
    #   ★ 两头都声明成**孔**（不是件脚）⇒ `bb_compare` 才认得出两头在哪两颗孔 ✓
    h50d = B1.hole_xy("pin50D")
    mi = wire_holes_path(insts, mi, [h50d, (h50d[0], 140.0), (pd2[0], 140.0), pd2],
                         col["CHAIN_DATA"], "pin50D", "pin58B")
    n_wire += 3
    # U2 的 4 根杜邦线：脚 → 下去 → 横走 → 竖着上去 → 目标
    mi = wire_to_hole(insts, mi, [pgnd, (pgnd[0], 170.0), (549.0, 170.0), B1.hole_xy("pin61X")],
                      col["GND"], ("connector46", u2), "pin61X")
    n_wire += 3
    mi = wire_to_hole(insts, mi, [p5v, (p5v[0], 196.0), (531.0, 196.0), B1.hole_xy("pin59W")],
                      col["5V_IN"], ("connector49", u2), "pin59W")
    n_wire += 3
    p62b, p61b = B1.hole_xy("pin62B"), B1.hole_xy("pin61B")   # PD6 那列(62)/PD5 那列(61) 的 row B
    mi = wire_to_hole(insts, mi, [a9, (a9[0], 150.0), (p62b[0], 150.0), p62b], col["UA"],
                      ("connector29", u2), "pin62B")
    n_wire += 3
    mi = wire_to_hole(insts, mi, [a10, (a10[0], 162.0), (p61b[0], 162.0), p61b], col["UB"],
                      ("connector30", u2), "pin61B")
    n_wire += 3

    nholes = rebuild_board(insts, board)

    body = (head + "\n" + "".join(ET.tostring(e, encoding="unicode") for e in insts)
            + "\n    </instances>\n</module>\n")
    BUILD.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(BUILD, "w", zipfile.ZIP_DEFLATED) as zo:
        zo.writestr(FZ_NAME, body.encode("utf-8"))
        for n_, data in sorted(bundle.items()):
            zo.writestr(n_, data)
    print("件 %d 个（配电 11 ＋ 主控 5 ＋ 板 1）｜总线束 %d 段｜用到孔 %d 颗｜包头文件 %d 个"
          % (len(insts) - n_wire, n_wire, nholes, len(bundle)))

    tmpl = str(SRC_PB)
    cmd = [sys.executable, "-W", "ignore", str(TOOLS / "bb_legend3.py"),
           str(BUILD), str(OUT)] + LEGEND_ARGS + [tmpl,
                                                  "--nets=%s" % (HERE / "power-master-nets.py")]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    print("图例:", res.stdout.strip().splitlines()[-1] if res.stdout else res.stderr.strip())
    B1.add_notes(OUT, NOTES, y0=230.0)
    print("wrote %s" % OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
