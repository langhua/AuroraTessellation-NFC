# -*- coding: utf-8 -*-
r"""**主板**面包板图 —— `pixel-main-breadboard.fzz`（= 主控 + 配电 **＋ 1.9″ 屏**）

★ 2026-12-19 用户定：「下一步做啥？搭主板吧，当前的 `pixel-master-breadboard.fzz` ＋ 1.9 寸屏幕」
⇒ 就是把 [`pixel-master-breadboard.fzz`](pixel-master-breadboard.fzz) 那张（`U2` nanoCH32V203 →
`U1` CH32V003 线驱动 → `J3` 链首）**加上 1.9″ 屏**（`LCD1` = 库件 `TFTSPI1.9in`，ST7789 170×320）。

用户选的两条（`ask_user` ✓）：

**① 屏的 6 根信号脚全接 `U2` 的上排**（SPI1：`PA5`=SCK、`PA7`=MOSI；`PB0/PB1/PB10/PB11` 当
RES/DC/CS/BLK）——不是 WCH 官方 `SPI_LCD` 例程那组（`PB12/PB13/PB15` 在 nano **下排**，
在面包板上只能从 nano 底下绕出来再爬上去 ✗）。全走上排 ⇒ 8 根线都在板顶那条带子里（y=19.5…32.1）
**嵌套横道**走，**0 交叉** ✓。固件只是换几个 pin 定义（ST7789 驱动还没写 ✓）。

**② 新建一张图**（`pixel-master-breadboard.fzz` / `pixel-display-breadboard.fzz` 两张台架图原样留着）
＋ 顺手把老图里下面 4 根折线的 **9 处交叉**理顺成 0 ✓。

摆位（草图单位；9 单位 = 2.54 mm）：

| 件 | 位置 | 说明 |
|---|---|---|
| `LCD1` `TFTSPI1.9in` | **脚在 `2F…9F`**（`connector0…7` 左→右）| GND/VCC/SCL/SDA/RES/DC/CS/BLK；本体往**下**甩到板外；导线插**同列 `2J…9J`**（同一条 5 孔铜片 ✓、一个孔只插一样东西 ✓）|
| `U2` nanoCH32V203 | 浮放在 **x=110.3…294.5**（比 master 版右移 3 列，给屏让位）| 12 根杜邦线（下排 4 ＋ 上排 8）|
| `U1` CH32V003 转接板 | col 35…44 | 同 master ✔ |
| `J1`/`J2`、`J3` | col 46/47、48/49、51/52/53（row F）| 同 master ✔ |

★ 屏的 **GND 走 Z 轨**（不是接到 nano 的某只脚）：`(2,J)` → 上到 `y=13.5`（Z/Y 两轨之间那条缝）
→ 右一格 → `(3,Z)` = 上轨 Z（板地 ✓）。这样 `GND` 还是**同一张网** ✓。
★ 屏不放 5V（`VCC` 接 `3V3` = nano 的 `VDD_VIO_1`，屏逻辑 3.3 V ✓）。

★ 下面那条带子（y≈138…170）里，master 版那 4 根（5V/GND/UA/UB）原来有 9 处交叉 ⇒ 重排：
  每根从 nano 下排脚先**横挪半格**到列间缝（`112.5/121.5/175.5/184.5`，缝里没有孔）再下去，
  然后 5V/GND 就地进下轨（`16W` / `15X`，不再跑到 col 33/34 = 不再压 UA/UB 的长横线 ✓），
  UA/UB 各自一条横道（UB 浅、UA 深）→ 在 `382.5/391.5` 爬回 row B 的 `43B`/`44B` ✓ **0 交叉**。

用法: `py -3.13 -X utf8 build_main_bb.py`
      ⇒ `render_bb.py pixel-main-breadboard.fzz pixel-main-breadboard_preview.png`
      ⇒ `bb_probe.py … --nets=pixel_main_nets.py` ／ `bb_precheck.py …` ／ `bb_compare.py …`
"""
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_chain_iap_breadboard1 as B1                                     # noqa: E402
import build_master_bb as BM                                                # noqa: E402

SRC = HERE / "pixel-breadboard115.fzz"
OUT = HERE / "pixel-main-breadboard.fzz"
FZ_NAME = "pixel-main-breadboard.fz"
BUILD = HERE / "_work" / "_build_main_bb.fzz"
TOOLS = B1.TOOLS
LEGEND_ARGS = B1.LEGEND_ARGS
USER_PARTS = "C:/Users/huaru/Documents/Fritzing/parts/user/"

LCD_MOD = "TFTSPI1.9in_27347880dd6cf106f04d9a1fdcbc32e8_1"
LCD_TITLE = "LCD1"
LCD_COL0 = 2                                   # 屏脚 col 2…9（row F）；导线 col 2…9（row J）
LCD_HOLES = ["pin%dF" % (LCD_COL0 + i) for i in range(8)]
WIRE_HOLES = ["pin%dJ" % (LCD_COL0 + i) for i in range(8)]

U1_COL0 = 35
NANO_XY = (110.342, 38.342)                    # ★ 比 master 版右移 3 列（83.342 → 110.342）
J1_COL, J2_COL, J3_COL = 46, 48, 51

MI = {"U1": 90024001, "U2": 90024002, "J1": 90024003, "J2": 90024004,
      "J3": 90024005, "LCD": 90024006}
MI_WIRE0 = 90024101

# nano 上排要连的 8 只脚（+ 下排 4 只）
NANO_PINS = ("connector49", "connector46", "connector29", "connector30",      # 下排：5V G PA9 PA10
             "connector23", "connector14", "connector16", "connector17",      # 上排：3V3 SCK MOSI RESET
             "connector18", "connector20", "connector21")                     #       DC  CS   BLK

# ── 孔 → 孔 的直跳线（同 master ✓）────────────────────────────────────────────
HOLE_WIRES = [
    ("5V",  "pin46J", "pin46Y"),      # J1.1（J1 的脚在 46F）
    ("GND", "pin47J", "pin47Z"),      # J1.2（47F）
    ("5V",  "pin48J", "pin48Y"),      # J2.1
    ("GND", "pin49J", "pin49Z"),      # J2.2
    ("5V",  "pin51J", "pin51Y"),      # J3.1
    ("GND", "pin52J", "pin52Z"),      # J3.2
    ("5V",  "pin39J", "pin39Y"),      # U1 VDD（脚在 39G）
    ("GND", "pin41J", "pin41Z"),      # U1 VSS（脚在 41G）
    ("5V",  "pin58W", "pin58Y"),      # 5V 轨：下轨 W 并到上轨 Y
    ("GND", "pin60X", "pin60Z"),      # GND 轨：下轨 X 并到上轨 Z
]

# ── nano 下排（y=137.9）那 4 根：出脚先横挪到列间缝，再下去走横道 ─────────────────
#   (网, nano 的 connector, [拐点…], 终孔)
#   ★ 起点/终点都不在孔上（起点 = nano 的脚）⇒ 由 `poly_wire` 拼（起点 pin → 拐点… → 终孔）
NANO_BENT = [
    # 5V：脚 (conn49) → 缝 x=121.5 下行到 y=148.5 → 右到 col 16 → 下进 **16W**（下轨 W = 5V）
    ("5V", "connector49",
     [(121.5, 137.9), (121.5, 148.5), (144.0, 148.5)], "pin16W"),
    # GND：脚 (conn46) → 缝 x=112.5 下行到 y=156 → 右到 col 15 → 下进 **15X**（下轨 X = GND）
    ("GND", "connector46",
     [(112.5, 137.9), (112.5, 156.0), (135.0, 156.0)], "pin15X"),
    # UB = PA10 → U1.PD5（43B）：浅那道（y=150）→ 在 x=382.5 爬回 row B → 横到 43 列 → 上 4.5 进孔
    ("UB", "connector30",
     [(184.5, 137.9), (184.5, 150.0), (382.5, 150.0), (382.5, 139.5), (387.0, 139.5)], "pin43B"),
    # UA = PA9 → U1.PD6（44B）：深那道（y=162）→ 在 x=391.5 爬回 row B → 44 列 → 上 4.5 进孔
    ("UA", "connector29",
     [(175.5, 137.9), (175.5, 162.0), (391.5, 162.0), (391.5, 139.5), (396.0, 139.5)], "pin44B"),
]

# ── U2 上排（y=45） → 屏的 7 根：板顶那条带子（y=20.6…33.8）里的嵌套横道 ───────────
#   (网, nano 的 connector, 横道 y, 屏导线孔)
#   ★ 嵌套规则（0 交叉）：孔从左到右（3J…9J）↔ 脚从右到左（3V3@279 … BLK@135）✓
#   ★ 横道从 **20.6** 起（离 Y 轨 18 有 2.6 = 0.73 mm，不贴着轨线）到 33.8（离 nano 上沿 38.3 有 4.5）
NANO_TOP_BENT = [
    ("3V3",   "connector23", 20.6, WIRE_HOLES[1]),
    ("SCK",   "connector14", 22.8, WIRE_HOLES[2]),
    ("MOSI",  "connector16", 25.0, WIRE_HOLES[3]),
    ("RESET", "connector17", 27.2, WIRE_HOLES[4]),
    ("DC",    "connector18", 29.4, WIRE_HOLES[5]),
    ("CS",    "connector20", 31.6, WIRE_HOLES[6]),
    ("BLK",   "connector21", 33.8, WIRE_HOLES[7]),
]

# ── 其余孔 → 孔 折线 ────────────────────────────────────────────────────────
#   (网, 起孔, [拐点…], 终孔)
BENT_H2H = [
    # 屏 GND：2J → 上到 Y 轨那一行 →(45°)→ 3Z（上轨 Z = 板地）★ 库仓模型给的 1 拐最优（代价 53.6）
    ("GND", "pin2J", [(18.0, 18.0)], "pin3Z"),
    # CHAIN_DATA：J3.3（53F）的同列 53J → 绕到 U1.PD2 那列（col 40）的 row B（脚在 40C）
    #   ★★ 走法 = 库仓 `bb_autoroute.py --check` 的那个形状（代价 281.1，最优 275.6 ⇒ +5.5 在 tol 8 内 ✓）：
    #     53J →(45°)→ (481.5,49.5) → 沿 J3 右边下行 → (481.5,132) → 沿 U1 下沿往西 →(45°)→ 40B
    #   · 原来走 y=141（row B/A 之间）会跟 UA/UB 那两根"爬回 row B"的竖段（382.5 / 391.5）交叉 ✗
    #   · 起点那个 45° 是为了**不贴着 J3 的本体**（J3 右沿 481.5）✓ 落孔那个 45° 少一个拐弯 ✓
    #   · 横段取 **y=132** 不取模型那个 130.5：130.5 正好压在 U1 本体下沿上（图上像贴着板边 ✗）；
    #     132 = 板边下面 1.5（0.42 mm）＋ row B 孔中心上面 3（不遮挡 ✓）
    ("CHAIN_DATA", "pin53J",
     [(481.5, 49.5), (481.5, 132.0), (363.0, 132.0)], "pin40B"),
]

NOTES = [
    "★ 主板（2026-12-19）：U2 nanoCH32V203 → U1 CH32V003（5 V 线驱动）→ J3 链首；外加 1.9 寸屏 LCD1",
    "① 屏 LCD1（TFTSPI1.9in，ST7789 170x320）脚插 row F 的 col 2…9（左→右 GND VCC SCL SDA RES DC CS BLK）；导线接同列 row J（2J…9J）",
    "② 屏 GND（2J）→ 上行到两轨之间 → 3Z 进 Z 轨（板地）；其余 7 根走板顶横道 y=20.6…33.8 到 U2 上排",
    "③ 屏脚位（选 A，全走上排）：3V3→conn23（VDD_VIO_1）SCK→PA5（14）MOSI→PA7（16）RES→PB0（17）DC→PB1（18）CS→PB10（20）BLK→PB11（21）",
    "④ 5V：U2 的 5V（conn49）→ 16W（下轨 W，经 58W→58Y 并到 Y 轨）；GND：U2 的 G（conn46）→ 15X（经 60X→60Z 并到 Z 轨）",
    "⑤ U1 CH32V003 转接板（col 35…44）：VDD=(39,G)、VSS=(41,G)、PD2=(40,C)、PD5=(43,C)、PD6=(44,C)；SWIO 烧录孔 =(39,C)",
    "⑥ U2↔U1：PA9→PD6（44B）、PA10→PD5（43B）；U2 整块悬空（两排排针 26.25 mm 不是 2.54 的整数倍，插不进 830）",
    "⑦ J1/J2 = 2 路 5 V 输出（脚 46F/47F、48F/49F）；J3 = 链首（脚 51F/52F/53F；1=5V 2=GND 3=DATA）",
    "⑧ 屏逻辑 3.3 V：VCC 只接 3V3 别接 5V；BLK=PB11 可 PWM 调光；走 SPI1（PA5/PA7），不是官方例程的 SPI2（PB13/PB15 在下排）",
]


def num(v):
    return B1.num(v)


def hole_xy(hid):
    return B1.hole_xy(hid)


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
            % (LCD_MOD, MI["LCD"], USER_PARTS, LCD_MOD, LCD_TITLE,
               num(xy[0]), num(xy[1]), "\n".join(conns)))


def main():
    z = zipfile.ZipFile(SRC)
    fz = [n for n in z.namelist() if n.endswith(".fz")][0]
    text = z.read(fz).decode("utf-8")
    blocks = B1.src_blocks(text)

    geo = re.search(r'<geometry z="[-\d.]+" x="([-\d.]+)" y="([-\d.]+)"', blocks["Breadboard1"])
    B1.BOFF = (B1.CANON_BOARD_XY[0] - float(geo.group(1)),
               B1.CANON_BOARD_XY[1] - float(geo.group(2)))
    geo = re.search(r'<geometry z="[-\d.]+" x="([-\d.]+)" y="([-\d.]+)">', blocks["U1"])
    B1.SRC_ADAPTER_XY = (float(geo.group(1)), float(geo.group(2)))
    B1.SRC_ADAPTER_COL0 = 21
    B1.BOARD_PATH = re.search(r'path="([^"]+)"', blocks["Breadboard1"]).group(1)
    B1.RES_PATH = re.search(r'path="([^"]+)"', blocks["R5"]).group(1)

    anc_nano, anc_j2, anc_j3 = (BM.anchors("CH32V203C8T6"), BM.anchors("PinHeader-1x2"),
                                BM.anchors("SH-1.0-3P-V"))
    anc_lcd = BM.anchors(LCD_MOD)
    if len(anc_lcd) < 8:
        raise SystemExit("✗ TFTSPI1.9in 量到的脚不足 8 只（先跑库仓 check_deploy --fix）")

    peers = {}
    parts, wires = [], []

    def plug(hole, cid, mi, layer):
        peers.setdefault(hole, []).append((cid, mi, layer))

    # ── U1：CH32V003 转接板 ────────────────────────────────────────────────────
    parts.append(B1.adapter_block(blocks["U1"], "U1", MI["U1"], U1_COL0))
    for i in range(20):
        plug(B1.adapter_pin_hole(U1_COL0, i), "connector%d" % i, MI["U1"], "breadboard")

    # ── J1 / J2：PinHeader-1x2（转 90°）────────────────────────────────────────
    for ttl, col in (("J1", J1_COL), ("J2", J2_COL)):
        ax0, ay0 = anc_j2["connector0"]
        hx = 9.0 * col
        tf = ('m11="0" m12="-1" m13="0" m21="1" m22="0" m23="0" '
              'm31="%s" m32="%s" m33="1"' % (num(hx - ay0), num(81.0 + ax0)))
        h0, h1 = "pin%dF" % col, "pin%dF" % (col + 1)
        parts.append(BM.lib_part("PinHeader-1x2", ttl, MI[ttl], (0.0, 0.0),
                                 [("connector0", h0), ("connector1", h1)], transform=tf))
        plug(h0, "connector0", MI[ttl], "breadboard")
        plug(h1, "connector1", MI[ttl], "breadboard")

    # ── J3：SH-1.0-3P-V 链首 ────────────────────────────────────────────────────
    ax0, ay0 = anc_j3["connector0"]
    j3_xy = (9.0 * J3_COL - ax0, 81.0 - ay0)
    j3_conns = []
    for k in range(3):
        hole = "pin%dF" % (J3_COL + k)
        j3_conns.append(("connector%d" % k, hole))
        plug(hole, "connector%d" % k, MI["J3"], "breadboard")
    parts.append(BM.lib_part("SH-1.0-3P-V", "J3", MI["J3"], j3_xy, j3_conns))

    # ── LCD1：屏（脚在 row F，本体往板外垂下）────────────────────────────────────
    h0 = hole_xy(LCD_HOLES[0])
    a0 = anc_lcd["connector0"]
    lcd_xy = (h0[0] - a0[0], h0[1] - a0[1])
    for i, h in enumerate(LCD_HOLES):
        ax, ay = anc_lcd["connector%d" % i]
        got = (lcd_xy[0] + ax, lcd_xy[1] + ay)
        want = hole_xy(h)
        if abs(got[0] - want[0]) > 0.6 or abs(got[1] - want[1]) > 0.6:
            raise SystemExit("✗ LCD connector%d 落不到 %s（算得 %s）" % (i, h, got))
        plug(h, "connector%d" % i, MI["LCD"], "breadboard")
    parts.append(lcd_instance(lcd_xy, LCD_HOLES))

    # ── 孔 → 孔 直跳线 ─────────────────────────────────────────────────────────
    col = _color()
    mi = MI_WIRE0
    for net, a, b in HOLE_WIRES:
        wires.append(B1.wire_block(mi, a, b, col[net]))
        plug(a, "connector0", mi, "breadboardWire")
        plug(b, "connector1", mi, "breadboardWire")
        mi += 1

    # ── nano（U2）的脚 → 孔：下排 4 根（NAO_BENT）＋ 上排 7 根（板顶横道）─────────
    nx, ny = NANO_XY
    nano_links = {}

    def pin_xy(cid):
        ax, ay = anc_nano[cid]
        return (nx + ax, ny + ay)

    for net, cid, bends, end_hole in NANO_BENT:
        p0 = pin_xy(cid)
        pts = [p0] + list(bends) + [hole_xy(end_hole)]
        nano_links.setdefault(cid, []).append(("connector0", mi, "breadboardWire"))
        xml, nseg = BM.poly_wire(mi, pts, col[net], (cid, MI["U2"], "breadboard"),
                                 (end_hole, B1.BOARD_MI, "breadboardbreadboard"))
        wires.append(xml)
        plug(end_hole, "connector1", mi + nseg - 1, "breadboardWire")
        mi += nseg

    for net, cid, lane, wire_hole in NANO_TOP_BENT:
        p0 = pin_xy(cid)
        hp = hole_xy(wire_hole)
        pts = [p0, (p0[0], lane), (hp[0], lane), hp]
        nano_links.setdefault(cid, []).append(("connector0", mi, "breadboardWire"))
        xml, nseg = BM.poly_wire(mi, pts, col[net], (cid, MI["U2"], "breadboard"),
                                 (wire_hole, B1.BOARD_MI, "breadboardbreadboard"))
        wires.append(xml)
        plug(wire_hole, "connector1", mi + nseg - 1, "breadboardWire")
        mi += nseg

    # ── 孔 → 孔 折线（屏 GND 进 Z 轨；CHAIN_DATA）─────────────────────────────────
    for net, start_hole, bends, end_hole in BENT_H2H:
        pts = [hole_xy(start_hole)] + list(bends) + [hole_xy(end_hole)]
        xml, nseg = BM.poly_wire(mi, pts, col[net],
                                 (start_hole, B1.BOARD_MI, "breadboardbreadboard"),
                                 (end_hole, B1.BOARD_MI, "breadboardbreadboard"))
        wires.append(xml)
        plug(start_hole, "connector0", mi, "breadboardWire")
        plug(end_hole, "connector1", mi + nseg - 1, "breadboardWire")
        mi += nseg

    # ── U2：nanoCH32V203（整块悬空；下排 4 ＋ 上排 7 根杜邦线）──────────────────
    parts.append(BM.lib_part("CH32V203C8T6", "U2", MI["U2"], NANO_XY,
                             [(cid, None, nano_links[cid])
                              for cid in NANO_PINS if cid in nano_links]))

    # ── 组装 .fz ───────────────────────────────────────────────────────────────
    head = text[:text.index("<instances>") + len("<instances>")]
    head = re.sub(r"\s*<boards>.*?</boards>", "", head, flags=re.S)
    body = (head + "\n" + B1.board_block(peers) + "".join(parts) + "".join(wires)
            + "\n    </instances>\n</module>\n")

    keep = ("CH32V003F4U6",)
    embed = ("CH32V203C8T6", "PinHeader-1x2", "SH-1.0-3P-V")
    part_files = []
    for mod in embed:
        newpart = TOOLS.parent / "svg" / mod
        if not (newpart / ("part.%s.fzp" % mod)).exists():
            raise SystemExit("✗ 库仓里缺 part.%s.fzp" % mod)
        part_files.append((newpart / ("part.%s.fzp" % mod), "part.%s.fzp" % mod))
        for pat in ("svg.breadboard.%s_*" % mod, "svg.icon.%s_*" % mod):
            for p_ in newpart.glob(pat):
                if "byHand" in p_.name:
                    continue
                part_files.append((p_, p_.name))
    d = TOOLS.parent / "svg" / "TFTSPI1.9in"
    fzp = d / ("part.%s.fzp" % LCD_MOD)
    if not fzp.is_file():
        raise SystemExit("✗ 库仓缺 %s" % fzp)
    part_files.append((fzp, "part.%s.fzp" % LCD_MOD))
    for pat in ("svg.breadboard.%s_*" % LCD_MOD, "svg.icon.%s_*" % LCD_MOD):
        for p_ in d.glob(pat):
            part_files.append((p_, p_.name))

    BUILD.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(BUILD, "w", zipfile.ZIP_DEFLATED) as zo:
        zo.writestr(FZ_NAME, body.encode("utf-8"))
        for n in z.namelist():
            if n.endswith(".fz"):
                continue
            if any(k in n for k in keep):
                zo.writestr(n, z.read(n))
        for p_, n_ in part_files:
            zo.writestr(n_, p_.read_bytes())

    print("零件 %d 个（板子 1 + 件 %d）｜导线 %d 段｜用到的孔 %d 颗"
          % (len(parts) + 1, len(parts), len(wires), len(peers)))
    for net, cid, bends, end_hole in NANO_BENT:
        print("   %-10s U2.%s →（%d 拐）→ %s" % (net, cid, len(bends), end_hole))
    for net, cid, lane, wire_hole in NANO_TOP_BENT:
        print("   %-10s U2.%s →（横道 y=%g）→ %s" % (net, cid, lane, wire_hole))

    # ── 图例 + 脚注 ────────────────────────────────────────────────────────────
    tmpl = None
    for cand in sorted(HERE.glob("pixel-*.fzz")):
        if cand.name == OUT.name:
            continue
        try:
            with zipfile.ZipFile(cand) as zc:
                n = [x for x in zc.namelist() if x.endswith(".fz")]
                if n and "BreadboardLogoTextModuleID" in zc.read(n[0]).decode("utf-8", "replace"):
                    tmpl = str(cand)
                    break
        except Exception:                                                  # noqa: BLE001
            continue
    if not tmpl:
        raise SystemExit("✗ 找不到带 `BreadboardLogoText` 的模板稿")
    cmd = [sys.executable, "-W", "ignore", str(TOOLS / "bb_legend3.py"),
           str(BUILD), str(OUT)] + LEGEND_ARGS + \
          [tmpl, "--nets=%s" % (HERE / "pixel_main_nets.py")]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    print("图例:", res.stdout.strip().splitlines()[-1] if res.stdout else res.stderr.strip())
    B1.add_notes(OUT, NOTES, y0=306.0)      # 屏本体下沿 ≈ y=295（插 row F 往板外垂）⇒ 脚注从 306 起
    print("wrote %s" % OUT)
    return 0


def _color():
    import importlib.util
    spec = importlib.util.spec_from_file_location("main_nets", str(HERE / "pixel_main_nets.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.COLOR


if __name__ == "__main__":
    raise SystemExit(main())
