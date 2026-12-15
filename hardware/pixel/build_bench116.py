# -*- coding: utf-8 -*-
r"""台架 116 = **「链上 IAP」台架的面包板图**（2 颗 CH32V003 ＋ 100 Ω ＋ 10 kΩ ＋ 1 颗 WS2812B）

用法: py -3.13 -X utf8 build_bench116.py

要回答的事（[`bus-protocol.md`](bus-protocol.md) §9.8 ✓）：把两颗 pixel 的 MCU 接起来，
能不能「发镜像 → 收 → 写 Flash → 跳过去跑」⇒ 固件与判据在
[`firmware/chain-iap/README.md`](firmware/chain-iap/README.md)。

★ 为什么从 `115` 出发（而不是手搓一个 .fz）✗✓：
  `115` 里**已经嵌着**这件台架要用的全部元件（`CH32V003F4U6` QFN20 转接板、`R0603` 5 环电阻、
  `WS2812B-1010`），连**板位偏移**都实测过 ✓ ⇒ 只做三件事：
  1. 留 `Breadboard1` + 两颗 MCU + 两只电阻 + 一颗灯；其余件一律不抄（115 的线圈/TVS/LinkE 等）✗
  2. 元件**只平移列号**（列距 9 单位 ✓、`<transform>` 一字不动 ✓）⇒ 脚位仍落在孔上 ✓
     （`render_bb` 的「脚位自检」逐脚量 Δ 会当场说话 ✓）
  3. 面包板挪到**基准板位** `(-4.6484, 0)` ⇒ 孔坐标就是 `(9*列, ROW_Y[行])` ✓（`bb_compare` 那套）

★★ 孔位规矩（照 SYB-118 / breadboard2 ✓；也是 `firmware/chain-iap/README.md` §2.1 的同一套）：
  · 行 `J…F` = 上半个（5 孔一条）、`E…A` = 下半个；**上轨 `Z`=GND / `Y`=+5V**、下轨 `X`=GND / `W`=+5V
  · 转接板跨 `row G … row C`（本体 20.3×27.9 mm）⇒ **它会盖住 G/F/E/D/C 这几行的孔** ✗
    ⇒ 能插线的只有露出来的：上半条 `J / I / H`、下半条 `B / A` ✓（本图一律只用 `I` 和 `A` ✓）
  · 一条 5 孔铜片只能属于**一张网** ✓ ⇒ 每根跳线两端都必须落在**不同**的 5 孔条上 ✓
  · 电源轨的孔是**每 4 列一组、隔列空**（`3…7 / 9…13 / 15…19 / 21…25 / 27…31`）⇒
    `col 8` **没有轨孔** ✗（主控 VSS 的跳线因此落到 `pin9Z` ✓）
"""
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "pixel-breadboard115.fzz"
OUT = HERE / "pixel-breadboard116.fzz"
BUILD = HERE / "_work" / "_build116.fzz"          # 还没加图例的中间件 ✓（`_work/` 不入库）
FZ_NAME = "pixel-breadboard116.fz"
TOOLS = Path(os.environ.get("FRITZING_TOOLS", r"F:\git\fritzing-parts-langhua\tools"))
LEGEND_ARGS = ["590", "12", "12", "19", "-3"]     # ★ 与 pixel 那套同参数 ✓（见 README §五十六）

BOARD_MI = "5785"
CANON_BOARD_XY = (-4.6484, 0.0)          # bb_compare.CANON_BOARD ✓ ⇒ 孔坐标 = (9*列, ROW_Y[行])
ROW_Y = {"Z": 9.0, "Y": 18.0, "J": 45.0, "I": 54.0, "H": 63.0, "G": 72.0, "F": 81.0,
         "E": 108.0, "D": 117.0, "C": 126.0, "B": 135.0, "A": 144.0, "X": 171.0, "W": 180.0}

C_GND, C_5V, C_DATA, C_LED = "#404040", "#cc1414", "#418dd9", "#25cc35"

# ── 布置（列号）────────────────────────────────────────────────────────────────
# 转接板 pin p（1..10）在 row G、从右往左；pin p（11..20）在 row C、从左往右 ✓（= 115 里 U1 的朝向 ✓）
U2_COL0 = 2      # 主控 A：col 2..11   （= 115 的 U1 左移 19 列 ✓）
U1_COL0 = 17     # 节点 B：col 17..26  （= 左移 4 列 ✓）
LED_COL0 = 29    # 灯：col 29/31（1 列 + 1 列，跨中缝 row E/F）  （= 115 的 LED2 左移 9 列 ✓）

# 电阻（400 mil 件 = 4 列，两只脚必须隔 4 列 ✓）
#   ★ 都只能走 **row A / row B**：转接板本体 10.5 列 × 7 行（col 1..11.5 / row G..C）
#     ⇒ `col 11` 的 `row E/C/D` **都在 U2 的身子底下** ✗（`bb_precheck` ⑨ 抓过：U2 × R10k 叠 1.55×2.40 mm）
R100_HOLES = ("pin7A", "pin11A")         # 左腿 = A.PD2 那条、右腿 = DATA_B 那条
R10K_HOLES = ("pin11B", "pin15B")        # 左腿 = DATA_B 那条（row B 露在板外 ✓）、右腿 = 5V 那条

# 跳线：(网, 起孔, 止孔) —— 颜色按网取
WIRES = [
    ("5V",       "pin6I",  "pin6Y"),     # 主控 VDD → Y 轨（col 6 有轨孔 ✓）
    ("GND",      "pin8I",  "pin9Z"),     # 主控 VSS → Z 轨（★ col 8 没有轨孔 ✗ ⇒ 用 col 9）
    ("5V",       "pin21I", "pin21Y"),    # 节点 VDD → Y 轨
    ("GND",      "pin23I", "pin23Z"),    # 节点 VSS → Z 轨
    ("5V",       "pin15C", "pin15Y"),    # 10 kΩ 上拉 → Y 轨
    ("DATA_B",   "pin11C", "pin19J"),    # DATA_B → 节点 PC1(pin8) 那条（上半条露 row J ✓）
    ("LED_DIN",  "pin19A", "pin31A"),    # 节点 PC6(pin13) 那条 → 灯的 DI 那条（下半条露 row A ✓）
    ("5V",       "pin31J", "pin31Y"),    # 灯 VDD（上半条）→ Y 轨
    ("GND",      "pin29A", "pin29X"),    # 灯 GND（下半条）→ X 轨（下轨 GND ✓）
    ("GND",      "pin33X", "pin33Z"),    # ★ 把下轨 GND（X）并到上轨 GND（Z）：两条轨是**各自独立的 bus** ✗
]

MI = {"U2": 90021001, "U1": 90021002, "R100": 90021003, "R10k": 90021004,
      "LED1": 90021005}
MI_WIRE0 = 90021101

# 导线颜色只有一个出处 ✓ = 项目数据的 `COLOR`（`bb_legend3` 读同一份 ✓）
sys.path.insert(0, str(HERE))
from pixel_iap_nets import COLOR as NET_COLOR                              # noqa: E402


def hole_xy(hid):
    m = re.fullmatch(r"pin(\d+)([A-Z])", hid)
    if not m or m.group(2) not in ROW_Y:
        raise SystemExit("✗ 不是孔 id：%r" % hid)
    return (9.0 * int(m.group(1)), ROW_Y[m.group(2)])


def num(v):
    return ("%.6f" % v).rstrip("0").rstrip(".")


def adapter_pin_hole(col0, conn_idx):
    """转接板 connectorN（connector0 = pin1 ✓）在 col0 起头时落在哪颗孔。"""
    p = conn_idx + 1
    if p <= 10:
        return "pin%dG" % (col0 + 10 - p)
    return "pin%dC" % (col0 + p - 11)


# ── 从 115 取「零件块」的原样文本 ✓（属性/transform/svg 引用都照抄 ✓）──────────────
def src_blocks(text):
    out = {}
    for m in re.finditer(r'<instance\b.*?</instance>', text, re.S):
        blk = m.group(0)
        head = blk[:blk.index(">") + 1]
        mi = re.search(r'modelIndex="([^"]*)"', head)
        ttl = re.search(r"<title>([^<]*)</title>", blk)
        if mi and ttl:
            out[ttl.group(1)] = blk
    return out


def rehead(blk, title, mi, xy):
    head = blk[:blk.index("<views>")]
    head = re.sub(r"<title>[^<]*</title>", "<title>%s</title>" % title, head, count=1)
    head = re.sub(r'modelIndex="[^"]*"', 'modelIndex="%d"' % mi, head, count=1)
    bv = blk[blk.index("<breadboardView"):]
    bv = bv[:bv.index("</breadboardView>")]
    geo = bv[:bv.index("<connectors>")]
    geo = re.sub(r'(<geometry z="[-\d.]+" x=")[-\d.]+(" y=")[-\d.]+(")',
                 lambda mo: mo.group(1) + num(xy[0]) + mo.group(2) + num(xy[1]) + mo.group(3),
                 geo, count=1)
    return head, geo


def conn_block(conn_id, layer, hole, mi_self, legs=None):
    """一个 `<connector>`：先写腿（如果有 ✓ 电阻），再写它插进的那颗孔。"""
    out = ['                        <connector connectorId="%s" layer="%s">' % (conn_id, layer)]
    if legs is None:
        out.append('                            <geometry x="0" y="0"/>')
    else:
        gx, gy, lgx, lgy = legs
        out.append('                            <geometry x="%s" y="%s"/>' % (num(gx), num(gy)))
        out.append('                            <leg><point x="0" y="0"/><bezier/>'
                   '<point x="%s" y="%s"/><bezier/></leg>' % (num(lgx), num(lgy)))
    if hole:
        out.append('                            <connects>')
        out.append('                                <connect connectorId="%s" modelIndex="%s" '
                   'layer="breadboardbreadboard"/>' % (hole, BOARD_MI))
        out.append('                            </connects>')
    out.append('                        </connector>')
    return "\n".join(out)


def adapter_block(src, title, mi, col0):
    x, y = SRC_ADAPTER_XY
    dx = 9.0 * (col0 - SRC_ADAPTER_COL0)
    head, geo = rehead(src, title, mi, (x + dx + BOFF[0], y + BOFF[1]))
    conns = [conn_block("connector%d" % i, "breadboard",
                        adapter_pin_hole(col0, i), BOARD_MI)
             for i in range(20)]
    return (head + "            <views>\n                " + geo + "<connectors>\n"
            + "\n".join(conns)
            + "\n                    </connectors>\n                </breadboardView>\n"
              "            </views>\n        </instance>\n")


def led_block(src, title, mi):
    x, y = SRC_LED_XY
    head, geo = rehead(src, title, mi,
                       (x - 9.0 * (SRC_LED_COL0 - LED_COL0) + BOFF[0], y + BOFF[1]))
    # 115 的 LED2：connector0=DO@(38F) 1=GND@(38E) 2=DI@(40E) 3=VDD@(40F)
    holes = {0: "pin%dF" % LED_COL0, 1: "pin%dE" % LED_COL0,
             2: "pin%dE" % (LED_COL0 + 2), 3: "pin%dF" % (LED_COL0 + 2)}
    conns = [conn_block("connector%d" % i, "breadboard", holes[i], BOARD_MI) for i in range(4)]
    return (head + "            <views>\n                " + geo + "<connectors>\n"
            + "\n".join(conns)
            + "\n                    </connectors>\n                </breadboardView>\n"
              "            </views>\n        </instance>\n")


def resistor_block(title, mi, holes, ohms):
    """照 `build_bench106.py` 的 `R5` 模板（脚距 36 单位 = 4 列 ✓、无 transform ✓）。"""
    (ax, ay) = hole_xy(holes[0])
    locx, locy = ax - (2.63167 - 1.29830), ay - 4.5405
    return (
        '        <instance moduleIdRef="R0603_36137a0f26fc46e91e48eb74468f61a7_1'
        '-5BandResistorModuleID" modelIndex="%d" path="%s">\n'
        '            <property name="tolerance" value="±1%%"/>\n'
        '            <property name="power" value="1/10W"/>\n'
        '            <property name="resistance" value="%d"/>\n'
        '            <property name="pin spacing" value="400 mil"/>\n'
        '            <title>%s</title>\n'
        '            <views>\n'
        '                <breadboardView layer="breadboard">\n'
        '                    <geometry z="2.50503" x="%s" y="%s"/>\n'
        '                    <connectors>\n'
        '%s\n%s\n'
        '                    </connectors>\n'
        '                </breadboardView>\n'
        '            </views>\n'
        '        </instance>\n'
        % (mi, RES_PATH, ohms, title, num(locx), num(locy),
           conn_block("connector0", "breadboard", holes[0], BOARD_MI,
                      legs=(2.63167, 4.5405, -1.2983, 0)),
           conn_block("connector1", "breadboard", holes[1], BOARD_MI,
                      legs=(36.0026, 4.5405, 1.3307, 0))))


def wire_block(mi, a, b, color):
    ax, ay = hole_xy(a)
    bx, by = hole_xy(b)
    return (
        '        <instance moduleIdRef="WireModuleID" modelIndex="%d" '
        'path=":/resources/parts/core/wire.fzp">\n'
        '            <title>Wire%d</title>\n'
        '            <views>\n'
        '                <breadboardView layer="breadboardWire">\n'
        '                    <geometry z="3.50103" x="%s" y="%s" x1="0" y1="0" x2="%s" y2="%s" '
        'wireFlags="64"/>\n'
        '                    <wireExtras mils="22.2222" color="%s" opacity="1" banded="0"/>\n'
        '                    <connectors>\n'
        '                        <connector connectorId="connector0" layer="breadboardWire">\n'
        '                            <geometry x="0" y="0"/>\n'
        '                            <connects><connect connectorId="%s" modelIndex="%s" '
        'layer="breadboardbreadboard"/></connects>\n'
        '                        </connector>\n'
        '                        <connector connectorId="connector1" layer="breadboardWire">\n'
        '                            <geometry x="0" y="0"/>\n'
        '                            <connects><connect connectorId="%s" modelIndex="%s" '
        'layer="breadboardbreadboard"/></connects>\n'
        '                        </connector>\n'
        '                    </connectors>\n'
        '                </breadboardView>\n'
        '            </views>\n'
        '        </instance>\n'
        % (mi, mi, num(ax), num(ay), num(bx - ax), num(by - ay), color,
           a, BOARD_MI, b, BOARD_MI))


def board_block(peers):
    """面包板：只写**用到的**孔（Fritzing 也是这么存的 ✓ 没连的孔不写 ✓）。"""
    out = ['        <instance moduleIdRef="Breadboard-RSR03MB102-ModuleID" modelIndex="%s" '
           'path="%s">' % (BOARD_MI, BOARD_PATH),
           '            <title>Breadboard1</title>',
           '            <views>',
           '                <breadboardView layer="breadboardbreadboard">',
           '                    <geometry z="1.50497" x="%s" y="%s"/>'
           % (num(CANON_BOARD_XY[0]), num(CANON_BOARD_XY[1])),
           '                    <connectors>']
    for hole in sorted(peers, key=hole_key):
        out.append('                        <connector connectorId="%s" '
                   'layer="breadboardbreadboard">' % hole)
        out.append('                            <geometry x="0" y="0"/>')
        out.append('                            <connects>')
        for cid, mi, layer in peers[hole]:
            out.append('                                <connect connectorId="%s" '
                       'modelIndex="%s" layer="%s"/>' % (cid, mi, layer))
        out.append('                            </connects>')
        out.append('                        </connector>')
    out += ['                    </connectors>',
            '                </breadboardView>',
            '            </views>',
            '        </instance>']
    return "\n".join(out) + "\n"


def hole_key(hid):
    m = re.fullmatch(r"pin(\d+)([A-Z])", hid)
    return (ROW_Y[m.group(2)], int(m.group(1)))


def main():
    z = zipfile.ZipFile(SRC)
    fz = [n for n in z.namelist() if n.endswith(".fz")][0]
    text = z.read(fz).decode("utf-8")
    blocks = src_blocks(text)

    global SRC_ADAPTER_XY, SRC_ADAPTER_COL0, SRC_LED_XY, SRC_LED_COL0
    global RES_PATH, BOARD_PATH, BOFF
    bb_geo = re.search(r'<geometry z="[-\d.]+" x="([-\d.]+)" y="([-\d.]+)"',
                       blocks["Breadboard1"])
    BOFF = (CANON_BOARD_XY[0] - float(bb_geo.group(1)),
            CANON_BOARD_XY[1] - float(bb_geo.group(2)))    # 115 的板位 → 基准板位 ✓
    u1_src = blocks["U1"]
    geo = re.search(r'<geometry z="[-\d.]+" x="([-\d.]+)" y="([-\d.]+)">', u1_src)
    SRC_ADAPTER_XY = (float(geo.group(1)), float(geo.group(2)))
    SRC_ADAPTER_COL0 = 21                 # 115 的 U1 占 col 21..30 ✓
    led_src = blocks["LED2"]
    geo = re.search(r'<geometry z="[-\d.]+" x="([-\d.]+)" y="([-\d.]+)"', led_src)
    SRC_LED_XY = (float(geo.group(1)), float(geo.group(2)))
    SRC_LED_COL0 = 38                     # 115 的 LED2 占 col 38/40 ✓
    RES_PATH = re.search(r'path="([^"]+)"', blocks["R5"]).group(1)
    BOARD_PATH = re.search(r'path="([^"]+)"', blocks["Breadboard1"]).group(1)

    # ── 孔 → 谁插在上面（给面包板写反向记录 ✓）──────────────────────────────
    peers = {}

    def plug(hole, cid, mi, layer):
        peers.setdefault(hole, []).append((cid, mi, layer))

    parts = []
    parts.append(adapter_block(u1_src, "U2", MI["U2"], U2_COL0))
    parts.append(adapter_block(u1_src, "U1", MI["U1"], U1_COL0))
    for i in range(20):
        plug(adapter_pin_hole(U2_COL0, i), "connector%d" % i, MI["U2"], "breadboard")
        plug(adapter_pin_hole(U1_COL0, i), "connector%d" % i, MI["U1"], "breadboard")
    parts.append(resistor_block("R100", MI["R100"], R100_HOLES, 100))
    parts.append(resistor_block("R10k", MI["R10k"], R10K_HOLES, 10000))
    for ttl, holes in (("R100", R100_HOLES), ("R10k", R10K_HOLES)):
        for i, h in enumerate(holes):
            plug(h, "connector%d" % i, MI[ttl], "breadboard")
    parts.append(led_block(led_src, "LED1", MI["LED1"]))
    for i, h in enumerate(("pin%dF" % LED_COL0, "pin%dE" % LED_COL0,
                           "pin%dE" % (LED_COL0 + 2), "pin%dF" % (LED_COL0 + 2))):
        plug(h, "connector%d" % i, MI["LED1"], "breadboard")

    wires = []
    for k, (net, a, b) in enumerate(WIRES):
        mi = MI_WIRE0 + k
        wires.append(wire_block(mi, a, b, NET_COLOR[net]))
        plug(a, "connector0", mi, "breadboardWire")
        plug(b, "connector1", mi, "breadboardWire")

    # ── 文件头（照 115 抄 ✓，只删掉 PCB 图那条 <boards> ✓）────────────────────────
    head = text[:text.index("<instances>") + len("<instances>")]
    head = re.sub(r"\s*<boards>.*?</boards>", "", head, flags=re.S)
    tail = "\n    </instances>\n</module>\n"
    body = (head + "\n" + board_block(peers) + "".join(parts) + "".join(wires) + tail)

    keep = ("CH32V003F4U6", "R0603_36137a0f26fc46e91e48eb74468f61a7_1-5BandResistorModuleID",
            "WS2812B_1010_1")
    BUILD.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(BUILD, "w", zipfile.ZIP_DEFLATED) as zo:
        zo.writestr(FZ_NAME, body.encode("utf-8"))
        for n in z.namelist():
            if n.endswith(".fz"):
                continue
            if any(k in n for k in keep):
                zo.writestr(n, z.read(n))

    print("零件 %d 个（板子 1 + 件 5 + 线 %d）｜用到的孔 %d 颗"
          % (len(parts) + 1, len(wires), len(peers)))
    for net, a, b in WIRES:
        print("   %-8s %s → %s" % (net, a, b))

    # ── 图例（`bb_legend3` ＝ 库仓工具 ✓；模板取**任一件**带 `BreadboardLogoText` 的稿 ✓）──
    legend = str(TOOLS / "bb_legend3.py")
    tmpl = None
    for cand in sorted(HERE.glob("pixel-breadboard*.fzz")):
        if cand.name == OUT.name:
            continue
        try:
            with zipfile.ZipFile(cand) as zc:
                n = [x for x in zc.namelist() if x.endswith(".fz")]
                if n and "BreadboardLogoTextModuleID" in zc.read(n[0]).decode("utf-8", "replace"):
                    tmpl = str(cand)
                    break
        except Exception:                                               # noqa: BLE001
            continue
    if tmpl:
        cmd = [sys.executable, "-W", "ignore", legend, str(BUILD), str(OUT)] + LEGEND_ARGS + \
              [tmpl, "--nets=%s" % (HERE / "pixel_iap_nets.py")]
        print("图例: %s" % subprocess.run(cmd, capture_output=True, text=True,
                                          encoding="utf-8").stdout.strip().splitlines()[-1])
    else:
        print("⚠ 找不到带 `BreadboardLogoText` 的模板稿 ⇒ 没加图例（%s 还是中间件 ✓）" % OUT)
        BUILD.replace(OUT)
    print("wrote %s" % OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
