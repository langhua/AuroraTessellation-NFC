# -*- coding: utf-8 -*-
r"""**主控 ＋ 1.9″ 屏点亮台架**的面包板图 —— `pixel-display-breadboard.fzz`

★ 2026-12-19 用户定：主控就用 **nanoCH32V203**（`CH32V203C8T6` 开发板）当未来的主控板，
  屏用**手头那块 1.9″ 170×320 ST7789，8 脚 2.54 排针**（`GND VCC SCL SDA RES DC CS BLK`）
  —— 库仓已有件 **`TFTSPI1.9in`**（"8Pin 1.9inch TFT LCD"，8 脚在**短边**顶排 ✓）
  ⇒ 直接插 830 面包板 ＋ 8 根杜邦线到 nano 的排针（**不走 J4 那个 12P FPC 口** ✓）。

摆位（草图单位；9 单位 = 2.54 mm）：

| 件 | 孔 | 备注 |
|---|---|---|
| `LCD1` `TFTSPI1.9in` | **`3F…10F`**（`connector0…7` 左→右）| GND / VCC / SCL / SDA / RES / DC / CS / BLK；本体往**下**甩到板外 |
| `U2` `CH32V203C8T6` | 悬空（浮放在板子右边 x≈600…784）| 8 根杜邦线（脚 → 孔）|

★ **一孔一样东西**（2026-12-19 用户：「面包板的每个孔，只允许接一根线」✓）：
  屏脚插 **row F**，导线插**同列 row J**（`3J…10J`）—— 同列 F–J 是一条 5 孔铜片 ⇒ 电气还是同一张网 ✓，
  但**没有哪个孔插了两样** ✓（`bb_precheck` ⑩ 就是查这个：`pin3F` 是 LCD1 的脚、`pin3J` 是导线端点）。
  ✗ 不能像原来那样把线和脚都放 `3J`（一个孔只有一根弹片，实物插不进去）。

脚位（`U2` 的 connector 号 → 板上排针，见 `.fzp` 的 40 只排针）：
  `connector22` = J5-20（GND）｜`connector23` = J5-2（3V3）｜`connector25` = J6-17（PB13）
  `connector27` = J6-15（PB15）｜`connector21` = J5-18（PB11）｜`connector20` = J5-17（PB10）
  `connector24` = J6-18（PB12）｜`connector45` = J5-3（PB9）
⇒ 和 WCH 官方 `SPI_LCD` 例程的 `LCD_LED=PB9, DC=PB10, RST=PB11, CS=PB12, SCK=PB13,
   MOSI=PB15` **逐脚一致** ✓。

走线：8 根线各自一条**横道**（`lane` = 19.5…34.2，全在板子顶边以**上**、nano 顶边之上）
  · `U2` 第一排脚（y=45）⇒ 从脚往上到 lane → 左 → 下落进导线的孔（row J）✓（3 段）
  · `U2` 第二排脚（y=137.9）⇒ 先**往下**出模块（y=`ky` = 150/156/162）→ 左到 x=K → 上到 lane
    → 左 → 下落（5 段）（★ 不往上穿：往上会横穿 nano 的板面 ✗；三条 `ky` 必须各不相同 ✓）

用法: `py -3.13 -X utf8 build_display_bb.py`
      ⇒ `render_bb.py pixel-display-breadboard.fzz pixel-display-breadboard_preview.png`
      ⇒ `bb_probe.py … --nets=display-nets.py` ／ `bb_precheck.py …` ／ `bb_compare.py …`
"""
import copy
import re
import subprocess
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_chain_iap_breadboard1 as B1                                     # noqa: E402
import build_power_master_bb as PM                                          # noqa: E402

SRC = HERE / "pixel-breadboard115.fzz"          # 只借 `<module>` 头
SRC_MS = HERE / "pixel-master-breadboard.fzz"   # 借 `U2`（nanoCH32V203）那件
TMPL = HERE / "pixel-power-master-breadboard.fzz"   # 图例/脚注文字件的模板（带 BreadboardLogoText）
OUT = HERE / "pixel-display-breadboard.fzz"
FZ_NAME = "pixel-display-breadboard.fz"
BUILD = HERE / "_work" / "_build_display_bb.fzz"
TOOLS = B1.TOOLS
UI = "C:/Users/huaru/Documents/Fritzing/parts/user/"
LEGEND_ARGS = ["850", "12", "12", "19", "-3"]        # nano 浮在 600…784 ⇒ 图例挪到 850 ✓

LCD_MOD = "TFTSPI1.9in_27347880dd6cf106f04d9a1fdcbc32e8_1"
LCD_TITLE = "LCD1"
U2_MOD = "CH32V203C8T6"
U2_XY = (600.0, 38.342)
MI = {"LCD": 90027101, "U2": 90027102}
MI_WIRE0 = 90027201

# 屏的 8 只脚 → 孔（**row F**，col 3…10）；导线接**同列 row J** 的孔（同一 5 孔铜片 ✓）
#   ★ 2026-12-19 用户：「面包板的每个孔，只允许接一根线」—— 一个孔只能插**一样**东西 ✓
#   ⇒ 屏脚插 row F、本体往**下**甩到板外（row J 那些孔在它上面、没被压住 ✓）；
#     导线插同列 row J 的孔（F–J 是一条铜片 ⇒ 电气上还是同一张网 ✓）。
LCD_COL0 = 3
LCD_HOLES = ["pin%dF" % (LCD_COL0 + i) for i in range(8)]
WIRE_HOLES = ["pin%dJ" % (LCD_COL0 + i) for i in range(8)]

# (网, 屏的 connector, U2 的 connector, 横道 y, 绕行 x, 绕行 y（第一排脚 = None, None）)
#   ★ 三根第二排脚的「绕行 y」必须各不相同：同一条 y 上三段共线 ⇒ `bb_compare` 报「重叠」✗
#     （nano 身子底边 = 144.6 ⇒ 都取在它下面 ✓）
WIRES = [
    ("GND",   0, "connector22", 19.5, None, None),        # J5-20  GND
    ("3V3",   1, "connector23", 21.6, None, None),        # J5-2   3V3
    ("SCK",   2, "connector25", 25.8, 520.0, 160.0),      # J6-17  PB13
    ("MOSI",  3, "connector27", 27.9, 500.0, 164.0),      # J6-15  PB15
    ("RESET", 4, "connector21", 30.0, None, None),        # J5-18  PB11
    ("DC",    5, "connector20", 23.7, None, None),        # J5-17  PB10
    ("CS",    6, "connector24", 34.2, 540.0, 152.0),      # J6-18  PB12
    ("BLK",   7, "connector45", 32.1, None, None),        # J5-3   PB9
]
# ★ 上面这几个数（横道 y / 绕行 x / 绕行 y）是**搜出来的**：8 根线各自的横道顺序不是
#   按列号排的 —— 按列号排会多出 6 个交叉（22 → 16）✓

NOTES = [
    "★ 主控 + 1.9 寸屏点亮台架（2026-12-19）：屏 = 库仓件 TFTSPI1.9in（ST7789、170x320、8 脚 2.54 排针、脚在短边）",
    "① 屏脚插 row F 的 col 3…10（左→右 = GND VCC SCL SDA RES DC CS BLK = connector0…7），本体往下甩到板子外",
    "② 主控 U2 = nanoCH32V203（浮放在板子右边）：GND→J5-20、3V3→J5-2、PB13→J6-17、PB15→J6-15、PB11→J5-18、PB10→J5-17、PB12→J6-18、PB9→J5-3",
    "③ 8 根杜邦线接**同列 row J** 的孔（3J…10J）—— 同列 F–J 是一条 5 孔铜片；一个孔只插一样东西",
    "④ 脚位：GND(22)、3V3(23)、SCK(25)、MOSI(27)、RESET(21)、DC(20)、CS(24)、BLK(45) = WCH 官方 SPI_LCD 例程那套",
    "⑤ BLK 接 PB9 可 PWM 调光；VCC 只接 3V3（别接 5V_USB）；屏逻辑 3.3V；走线各自一条横道 y=19.5…34.2（在板子上方）",
    "⑥ 170x320 初始化：CASET 列 35…204（0x23…0xCC）、RASET 行 0…319；横屏换个向就是 Y 偏移 35",
]


def num(v):
    return B1.num(v)


def _nets():
    import importlib.util
    spec = importlib.util.spec_from_file_location("disp_nets", str(HERE / "display-nets.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def ensure_conn(inst, cid):
    """给 `inst` 的面包板视图补一只 `<connector>`（没有就新建 ✓）"""
    bv = inst.find("views/breadboardView")
    cs = bv.find("connectors")
    if cs is None:
        cs = ET.SubElement(bv, "connectors")
    for cm in cs:
        if cm.get("connectorId") == cid:
            return cm
    cm = ET.SubElement(cs, "connector", {"connectorId": cid, "layer": "breadboard"})
    ET.SubElement(cm, "geometry", {"x": "0", "y": "0"})
    ET.SubElement(cm, "connects")
    return cm


def lcd_instance(xy, holes):
    """屏（库件 `TFTSPI1.9in`）的实例：8 只脚各插一颗孔 ✓"""
    conns = []
    for i, h in enumerate(holes):
        conns.append(
            '                        <connector connectorId="connector%d" layer="breadboard">\n'
            '                            <geometry x="0" y="0"/>\n'
            '                            <connects>\n'
            '                                <connect connectorId="%s" modelIndex="%s" '
            'layer="breadboardbreadboard"/>\n'
            '                            </connects>\n'
            '                        </connector>' % (i, h, B1.BOARD_MI))
    return ('        <instance moduleIdRef="%s" modelIndex="%d" path="%s%s.fzp">\n'
            '            <title>%s</title>\n'
            '            <views>\n'
            '                <breadboardView layer="breadboard">\n'
            '                    <geometry z="2.50446" x="%s" y="%s"/>\n'
            '                    <connectors>\n%s\n'
            '                    </connectors>\n'
            '                </breadboardView>\n'
            '            </views>\n'
            '        </instance>\n'
            % (LCD_MOD, MI["LCD"], UI, LCD_MOD, LCD_TITLE,
               num(xy[0]), num(xy[1]), "\n".join(conns)))


def main():
    z = zipfile.ZipFile(SRC)
    fz = [n for n in z.namelist() if n.endswith(".fz")][0]
    head = z.read(fz).decode("utf-8")
    head = head[:head.index("<instances>") + len("<instances>")]
    head = re.sub(r"\s*<boards>.*?</boards>", "", head, flags=re.S)
    # 板子的 fzp 路径（core 件）——照 115 里写的那条 ✓
    B1.BOARD_PATH = "F:/Program Files/Fritzing/fritzing-parts/core/breadboard2.fzp"

    # ── ① 屏（库件）──────────────────────────────────────────────────────────
    anc = PM.anchors(UI + LCD_MOD + ".fzp")
    if len(anc) < 8:
        raise SystemExit("✗ TFTSPI1.9in 量到的脚不足 8 只（先跑库仓 check_deploy --fix）")
    h0 = B1.hole_xy(LCD_HOLES[0])
    a0 = anc["connector0"]
    xy = (h0[0] - a0[0], h0[1] - a0[1])
    for i, h in enumerate(LCD_HOLES):
        ax, ay = anc["connector%d" % i]
        got = (xy[0] + ax, xy[1] + ay)
        want = B1.hole_xy(h)
        if abs(got[0] - want[0]) > 0.6 or abs(got[1] - want[1]) > 0.6:
            raise SystemExit("✗ LCD connector%d 落不到 %s（算得 %s）" % (i, h, got))

    # ── ② 主控 U2（从主控那张稿里原样搬过来、改 modelIndex/几何/脚表）────────
    root, _zm = PM.load(SRC_MS)
    u2 = None
    for inst in root.find("instances"):
        if (inst.get("moduleIdRef") or "") == U2_MOD:
            u2 = inst
            break
    if u2 is None:
        raise SystemExit("✗ 主控那张稿里找不到 %s" % U2_MOD)
    u2 = copy.deepcopy(u2)
    PM.strip_views_keep_bb(u2)
    PM.clear_connects(u2)
    u2.set("modelIndex", str(MI["U2"]))
    u2.find("title").text = "U2"
    geo = u2.find("views/breadboardView").find("geometry")
    geo.set("x", num(U2_XY[0]))
    geo.set("y", num(U2_XY[1]))
    bv = u2.find("views/breadboardView")
    need = {c for _n, _i, c, _l, _k, _ky in WIRES}
    for cm in list(bv.find("connectors")):
        if cm.get("connectorId") not in need:
            bv.find("connectors").remove(cm)
    for cid in sorted(need):
        ensure_conn(u2, cid)

    # ── ③ 导线（脚 → 孔）＋ 板孔表 ──────────────────────────────────────────
    col = _nets().COLOR
    peers = {}
    for i, h in enumerate(LCD_HOLES):
        peers.setdefault(h, []).append(("connector%d" % i, MI["LCD"], "breadboard"))

    wire_xml = []
    mi = MI_WIRE0
    nseg = 0
    for net, lcd_i, u2_cid, lane, kx, ky in WIRES:
        hole = WIRE_HOLES[lcd_i]             # ★ 导线插的孔（同列 row J）；屏脚在 row F（同一铜片 ✓）
        hp = B1.hole_xy(hole)
        px, py = PM.pin_xy(u2, u2_cid)
        pts = [(px, py)]
        if kx is None:
            pts.append((px, lane))
        else:
            pts += [(px, ky), (kx, ky), (kx, lane)]
        pts += [(hp[0], lane), hp]
        last = len(pts) - 2
        for i in range(len(pts) - 1):
            c0 = (u2_cid, str(MI["U2"]), "breadboard") if i == 0 else \
                 ("connector1", str(mi + i - 1), "breadboardWire")
            c1 = (hole, B1.BOARD_MI, "breadboardbreadboard") if i == last else \
                 ("connector0", str(mi + i + 1), "breadboardWire")
            wire_xml.append(B1.wire_seg(mi + i, pts[i], pts[i + 1], col[net], c0, c1))
        PM.add_wire_ref(u2, u2_cid, mi, "connector0")
        peers.setdefault(hole, []).append(("connector1", mi + last, "breadboardWire"))
        mi += last + 1
        nseg += last + 1

    parts = lcd_instance(xy, LCD_HOLES)
    body = (head + "\n" + B1.board_block(peers) + parts
            + ET.tostring(u2, encoding="unicode") + "".join(wire_xml)
            + "\n    </instances>\n</module>\n")

    # ── ④ 包里的件：屏（库仓件）＋ nano（借 115 那套的 svg 名）───────────────
    part_files = []
    d = (TOOLS.parent / "svg" / "TFTSPI1.9in")
    fzp = d / ("part.%s.fzp" % LCD_MOD)
    if not fzp.is_file():
        raise SystemExit("✗ 库仓缺 %s" % fzp)
    part_files.append(("part.%s.fzp" % LCD_MOD, fzp.read_bytes()))
    for pat in ("svg.breadboard.%s_*" % LCD_MOD, "svg.icon.%s_*" % LCD_MOD):
        for p in d.glob(pat):
            part_files.append((p.name, p.read_bytes()))
    zm = zipfile.ZipFile(SRC_MS)
    for n in zm.namelist():
        if n.endswith(".fz"):
            continue
        if "CH32V203C8T6" in n:
            part_files.append((n, zm.read(n)))

    BUILD.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(BUILD, "w", zipfile.ZIP_DEFLATED) as zo:
        zo.writestr(FZ_NAME, body.encode("utf-8"))
        for n_, data in part_files:
            zo.writestr(n_, data)

    print("件 3 个（板 1 + 屏 1 + 主控 1）｜导线 8 根 / %d 段｜用到孔 %d 颗"
          % (nseg, len(peers)))
    for net, lcd_i, u2_cid, lane, kx, ky in WIRES:
        print("   %-6s LCD1.connector%d（脚 %s）← 线在 %s ← U2.%s（横道 y=%g%s）"
              % (net, lcd_i, LCD_HOLES[lcd_i], WIRE_HOLES[lcd_i], u2_cid, lane,
                 "，绕行 x=%g / y=%g" % (kx, ky) if kx else ""))

    cmd = [sys.executable, "-W", "ignore", str(TOOLS / "bb_legend3.py"),
           str(BUILD), str(OUT)] + LEGEND_ARGS + \
          [str(TMPL), "--nets=%s" % (HERE / "display-nets.py")]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    lines = res.stdout.strip().splitlines()
    print("图例:", lines[0] if lines else res.stderr.strip())
    if res.returncode != 0:
        raise SystemExit("✗ bb_legend3 失败 rc=%d\n%s%s" % (res.returncode, res.stdout, res.stderr))
    B1.add_notes(OUT, NOTES, y0=306.0)      # 屏本体下沿 ≈ y=295（插 row F 往板外甩）⇒ 脚注从 306 起 ✓
    print("wrote %s" % OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
