# -*- coding: utf-8 -*-
r"""**「链上 IAP」4 块接力**的面包板图（主控 → 节点 1 → 节点 2 → 节点 3）

★ 第 2 张接力图（3 块那版在 `build_chain_iap_breadboard1.py` 的 `relay` 版本 ✓）：多一颗节点，
  所以**换了摆位**（3 块那套的位置塞不下第 4 颗 + 第 3 颗灯 ✗）。

| 件 | 列 | 说明 |
|---|---|---|
| `LINK1` WCH-LinkE（竖插）| 3…7 | 5V0 = `(3,J)`→`(3,Y)`；GND = `(5,J)`→`(5,Z)`（**台架的电从这来**）|
| `U2` 主控 | 9…18 | `chain-master.hex` |
| `LED1` | 19/21 | 报 `U1` 的进度 |
| `U1` 节点1 | 23…32 | `chain-node.hex`；SWIO 备用孔 `(27,B)` |
| `LED2` | 33/35 | 报 `U3` 的进度 |
| `U3` 节点2 | 37…46 | `chain-node.hex`；SWIO 备用孔 `(41,B)` |
| `LED3` | 47/49 | 报 `U4` 的进度 |
| `U4` 节点3 | 51…60 | `chain-node.hex`；SWIO 备用孔 `(55,B)` |

★ 为什么**没有** 10 kΩ 上拉（3 块那版有）：63 列被「4 块转接板 ×10 ＋ 3 颗灯 ×3 ＋ LinkE ×5」吃满，
  摆不下电阻的 5V 腿（每颗电阻要 4 列、还要有一列能上 Y 轨）。**不需要它**：
  上游的 `PD2` 是推挽输出、空闲一直拉高 ⇒ 线不会浮空（3 块版保留上拉只是历史原因 ✓）。

用法: `py -3.13 -X utf8 build_chain_iap_breadboard4.py`
      ⇒ `render_bb.py pixel-chain-iap-breadboard4_4node.fzz  …_preview.png`
      ⇒ `bb_probe.py  … --nets=pixel_iap_nets4.py` ／ `bb_precheck.py …`
"""
import os
import re
import subprocess
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_chain_iap_breadboard1 as B1                                     # noqa: E402

SRC = HERE / "pixel-breadboard115.fzz"
OUT = HERE / "pixel-chain-iap-breadboard4_4node.fzz"
FZ_NAME = "pixel-chain-iap-breadboard4_4node.fz"
BUILD = HERE / "_work" / "_build_iap_bb4.fzz"
TOOLS = B1.TOOLS
LEGEND_ARGS = B1.LEGEND_ARGS

# ── 摆位（列号）────────────────────────────────────────────────────────────────
LINK_COL0 = 3
U2_COL0, U1_COL0, U3_COL0, U4_COL0 = 11, 25, 39, 53
LED1_COL, LED2_COL, LED3_COL = 21, 35, 49

MI = {"U2": 90022001, "U1": 90022002, "U3": 90022003, "U4": 90022004,
      "R100": 90022005, "R100b": 90022006, "R100c": 90022007,
      "LED1": 90022008, "LED2": 90022009, "LED3": 90022010,
      "LINK1": 90022011}
MI_WIRE0 = 90022101


def pin_hole(col0, pin):
    """转接板 pin（1..20）落在哪颗孔（与 `build_chain_iap_breadboard1` 同一套 ✓）"""
    if pin <= 10:
        return "pin%dG" % (col0 + 10 - pin)
    return "pin%dC" % (col0 + pin - 11)


def col_of(hole):
    return int(re.fullmatch(r"pin(\d+)([A-Z])", hole).group(1))


# ── 网 → 颜色（只列**这台架上真有跳线**的网 ✓；与 `pixel_iap_nets4.py` 同一套）──────
COLOR = {"GND": "#404040", "5V": "#cc1414", "DATA_B": "#418dd9", "DATA_C": "#ef6100",
         "DATA_D": "#a37911", "LED_DIN": "#25cc35", "LED_DIN2": "#fa50e6",
         "LED_DIN3": "#8c3b00", "RELAY": "#33ffc5", "RELAY2": "#999999"}

NOTES = [
    "★ 本图 = 4 块接力（主控 U2 - 节点1 U1 - 节点2 U3 - 节点3 U4）：同一幅镜像串过整串，4 颗各自写自己的 Flash",
    "① 每颗：VDD(pin6) -> Y 轨 ｜ VSS(pin4) -> Z 轨 ｜ R100/R100b/R100c(100) 串在每段 DATA 上（row A）",
    "② 本版不装 10 kΩ 上拉：上游 PD2 推挽、空闲时一直拉高（63 列被 4 板+3 灯+LinkE 吃满，摆不下）",
    "③ 三颗灯 LED1/LED2/LED3 = U1/U3/U4 的 PC6（各报自己的进度）；LED_DIN 跳线走 row B",
    "④ 烧录：一次只接一颗的 SWIO —— U2 (%d,B) ｜ U1 (%d,B) ｜ U3 (%d,B) ｜ U4 (%d,B)；运行/复核时 DIO 拔掉"
    % (col_of(pin_hole(U2_COL0, 15)), col_of(pin_hole(U1_COL0, 15)),
       col_of(pin_hole(U3_COL0, 15)), col_of(pin_hole(U4_COL0, 15))),
    "⑤ 某颗收不到帧：把 DATA 再并到它的 PC0/PC2/PC3/PC4/PC5 孔（固件自动换脚；闪黄次数 = 脚号+1）",
    "⑥ 供电：LinkE 5V0 (3,J)->(3,Y) ｜ GND (5,J)->(5,Z) ｜ 下轨并上轨 (61,X)->(61,Z)",
    "⑦ 4 块要一起上电（节点一跳进 app 就不再转发）",
]


def main():
    os.environ["CHAIN_IAP_VARIANT"] = "relay4"
    import pixel_iap_nets4 as N4
    net_color = N4.COLOR

    z = zipfile.ZipFile(SRC)
    fz = [n for n in z.namelist() if n.endswith(".fz")][0]
    text = z.read(fz).decode("utf-8")
    blocks = B1.src_blocks(text)

    bb_geo = re.search(r'<geometry z="[-\d.]+" x="([-\d.]+)" y="([-\d.]+)"', blocks["Breadboard1"])
    B1.BOFF = (B1.CANON_BOARD_XY[0] - float(bb_geo.group(1)),
               B1.CANON_BOARD_XY[1] - float(bb_geo.group(2)))

    geo = re.search(r'<geometry z="[-\d.]+" x="([-\d.]+)" y="([-\d.]+)">', blocks["U1"])
    B1.SRC_ADAPTER_XY = (float(geo.group(1)), float(geo.group(2)))
    B1.SRC_ADAPTER_COL0 = 21

    geo = re.search(r'<geometry z="[-\d.]+" x="([-\d.]+)" y="([-\d.]+)"', blocks["LED2"])
    B1.SRC_LED_XY = (float(geo.group(1)), float(geo.group(2)))
    B1.SRC_LED_COL0 = 38

    B1.LINKE_FZP = re.sub(r"WCH-LinkE\.fzp$", B1.LINKE_MODULE + ".fzp",
                          re.search(r'path="([^"]+)"', blocks["LINK1"]).group(1))
    B1.RES_PATH = re.search(r'path="([^"]+)"', blocks["R5"]).group(1)
    B1.BOARD_PATH = re.search(r'path="([^"]+)"', blocks["Breadboard1"]).group(1)
    B1.LINK_COL0 = LINK_COL0

    u1_src, led_src, link_src = blocks["U1"], blocks["LED2"], blocks["LINK1"]
    peers = {}

    def plug(hole, cid, mi, layer):
        peers.setdefault(hole, []).append((cid, mi, layer))

    parts, wires = [], []

    # ── 4 颗转接板 ────────────────────────────────────────────────────────────
    for ttl, col0 in (("U2", U2_COL0), ("U1", U1_COL0), ("U3", U3_COL0), ("U4", U4_COL0)):
        parts.append(B1.adapter_block(u1_src, ttl, MI[ttl], col0))
        for i in range(20):
            plug(B1.adapter_pin_hole(col0, i), "connector%d" % i, MI[ttl], "breadboard")

    # ── 3 只 100 Ω ＋ 3 颗灯 ＋ LinkE ─────────────────────────────────────────
    resistors = []
    for ttl, tcol0 in (("R100", U2_COL0), ("R100b", U1_COL0), ("R100c", U3_COL0)):
        pdz = col_of(pin_hole(tcol0, 16))          # 这一颗的 PD2 列
        resistors.append((ttl, ("pin%dA" % pdz, "pin%dA" % (pdz + 4))))
    for ttl, holes in resistors:
        parts.append(B1.resistor_block(ttl, MI[ttl], holes, 100))
        for i, h in enumerate(holes):
            plug(h, "connector%d" % i, MI[ttl], "breadboard")

    for ttl, c in (("LED1", LED1_COL), ("LED2", LED2_COL), ("LED3", LED3_COL)):
        parts.append(B1.led_block(led_src, ttl, MI[ttl], c))
        for i, h in enumerate(B1.led_holes(c)):
            plug(h, "connector%d" % i, MI[ttl], "breadboard")

    parts.append(B1.linke_block(link_src, "LINK1", MI["LINK1"]))
    for c in range(5, 10):
        plug("pin%dF" % (LINK_COL0 + (9 - c)), "connector%d" % c, MI["LINK1"], "breadboard")

    # ── 直跳线 ────────────────────────────────────────────────────────────────
    simple = []
    for ttl, tcol0 in (("U2", U2_COL0), ("U1", U1_COL0), ("U3", U3_COL0), ("U4", U4_COL0)):
        simple.append(("5V", "pin%dI" % col_of(pin_hole(tcol0, 6)),
                       "pin%dY" % col_of(pin_hole(tcol0, 6))))
        simple.append(("GND", "pin%dI" % col_of(pin_hole(tcol0, 4)),
                       "pin%dZ" % col_of(pin_hole(tcol0, 4))))
    for ttl, c in (("LED1", LED1_COL), ("LED2", LED2_COL), ("LED3", LED3_COL)):
        simple.append(("GND", "pin%dA" % c, "pin%dX" % c))
        simple.append(("5V", "pin%dJ" % (c + 2), "pin%dY" % (c + 2)))
    simple += [
        ("5V",  "pin%dJ" % LINK_COL0, "pin%dY" % LINK_COL0),
        ("GND", "pin%dJ" % (LINK_COL0 + 2), "pin%dZ" % (LINK_COL0 + 2)),
        ("GND", "pin61X", "pin61Z"),                      # 下轨并上轨（X 与 Z 是两条 bus ✓）
    ]
    # LED_DIN：节点 PC6 那条（下半条）→ 灯 DI 那条（走 row B ✓ 短）
    for ttl, tcol0, ledc in (("U1", U1_COL0, LED1_COL), ("U3", U3_COL0, LED2_COL),
                             ("U4", U4_COL0, LED3_COL)):
        net = "LED_DIN" if ttl == "U1" else ("LED_DIN2" if ttl == "U3" else "LED_DIN3")
        simple.append((net, "pin%dB" % col_of(pin_hole(tcol0, 13)), "pin%dB" % (ledc + 2)))

    k = 0
    for net, a, b in simple:
        mi = MI_WIRE0 + k
        k += 1
        wires.append(B1.wire_block(mi, a, b, net_color[net]))
        plug(a, "connector0", mi, "breadboardWire")
        plug(b, "connector1", mi, "breadboardWire")

    # ── 3 根 DATA 弯线（每段从 R100 的右腿那条 → 下一颗的 PC1 那条）─────────────
    bent = []
    idx = 0
    for src_col0, dst_col0, net in ((U2_COL0, U1_COL0, "DATA_B"),
                                    (U1_COL0, U3_COL0, "DATA_C"),
                                    (U3_COL0, U4_COL0, "DATA_D")):
        data_col = col_of(pin_hole(src_col0, 16)) + 4         # R100 右腿那条
        pc1_col = col_of(pin_hole(dst_col0, 8))               # 下一颗的 PC1 那条
        x_ch = 9.0 * (data_col + 0.5)                         # 走列间的竖通道
        bent.append((net, "pin%dC" % data_col,
                     [(x_ch, 126.0), (x_ch, 49.5), (9.0 * pc1_col, 49.5)], "pin%dJ" % pc1_col))

    mi = MI_WIRE0 + k
    for net, a, bends, b in bent:
        xml, n = B1.bent_wire(mi, a, bends, b, net_color[net])
        wires.append(xml)
        plug(a, "connector0", mi, "breadboardWire")
        plug(b, "connector1", mi + n - 1, "breadboardWire")
        mi += n

    # ── 组装 .fz ──────────────────────────────────────────────────────────────
    head = text[:text.index("<instances>") + len("<instances>")]
    head = re.sub(r"\s*<boards>.*?</boards>", "", head, flags=re.S)
    body = (head + "\n" + B1.board_block(peers) + "".join(parts) + "".join(wires)
            + "\n    </instances>\n</module>\n")

    keep = ("CH32V003F4U6", "R0603_36137a0f26fc46e91e48eb74468f61a7_1-5BandResistorModuleID",
            "WS2812B_1010_1")
    embed = [B1.LINKE_MODULE]
    part_files = []
    for mod in embed:
        newpart = TOOLS.parent / "svg" / mod
        part_files += [(newpart / n, n) for n in
                       ("part.%s.fzp" % mod, "svg.breadboard.%s_breadboard.svg" % mod,
                        "svg.icon.%s_icon.svg" % mod)]
    BUILD.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(BUILD, "w", zipfile.ZIP_DEFLATED) as zo:
        zo.writestr(FZ_NAME, body.encode("utf-8"))
        for n in z.namelist():
            if n.endswith(".fz"):
                continue
            if any(kk in n for kk in keep):
                zo.writestr(n, z.read(n))
        for p_, n_ in part_files:
            zo.writestr(n_, p_.read_bytes())

    print("零件 %d 个（板子 1 + 件 %d）｜导线 %d 段｜用到的孔 %d 颗"
          % (len(parts) + 1, len(parts), len(wires), len(peers)))
    for net, a, b in simple:
        print("   %-9s %s → %s" % (net, a, b))
    for net, a, bends, b in bent:
        print("   %-9s %s →（拐弯）→ %s" % (net, a, b))

    # ── 图例（`bb_legend3` ＝ 库仓工具 ✓）────────────────────────────────────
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
        except Exception:                                                   # noqa: BLE001
            continue
    if not tmpl:
        raise SystemExit("✗ 找不到带 `BreadboardLogoText` 的模板稿 ✗")
    cmd = [sys.executable, "-W", "ignore", str(TOOLS / "bb_legend3.py"),
           str(BUILD), str(OUT)] + LEGEND_ARGS + \
          [tmpl, "--nets=%s" % (HERE / "pixel_iap_nets4.py")]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                         env=dict(os.environ, CHAIN_IAP_VARIANT="relay4"))
    print("图例:", res.stdout.strip().splitlines()[-1] if res.stdout else res.stderr.strip())
    B1.add_notes(OUT, NOTES, y0=250.0)
    print("wrote %s" % OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
