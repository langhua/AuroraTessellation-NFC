# -*- coding: utf-8 -*-
r"""**1010 灯珠电流测试台架**的面包板图 —— `pixel-led-test-breadboard.fzz`

★ 2026-12-25 用户：「4 个 003 转接板，可以用来测试 LED 电流」＋「请把测试 LED 电流画成面包板」
  ＋「面包板上加一个 USB 插头吧？烧录好以后，就不用 linke 了」⇒ 加 **USB1 = Type-C 4P 转接板**
  （丝印 `VCC D- D+ GND`，出处 = 用户 2026-12-25 给的 YVZD 原正达 商品页图）供 5 V；
  **已做成库件 `TypeC-4P-Adapter`**（fritzing-parts-langhua，4 视图齐 ✓）。
  ⇒ 一块剩下的 **`CH32V003F4U6` 转接板**（节点换 006 之后剩的 4 块之一）烧 `led-test-003.hex`
  （白→红→绿→蓝 各 2 s 满亮循环）＋ 一颗 `1010` ＋ 一个**电流口**，用来确认到货的
  `WS2812C-1010` 是不是「5 mA 版」（白 ≈15 mA vs 普通 ≈60 mA；★ 2026-12-25 实测 6 mA/通道、白 18 mA ⇒ 是 ✓）。

拓扑（5 张网 —— 判据 `pixel_led_test_nets.py` ✓）：

```
  USB1 = TypeC-4P-Adapter（库件 ✓）→ VCC 进 Y 轨、GND 进 Z 轨（烧完拔 LinkE 就靠它供电）
  LINK1 = WCH-LinkE-V（竖插）= 烧 led-test-003.hex：5V0→Y、GND→Z、DIO→U1.PD1(SWIO)
        ⚠ 5 V 只能一个来源：USB1 与 LINK1.5V0 都并到 Y 轨 ⇒ 接线时只插一个
  U1 = CH32V003F4U6（20 脚转接板，col 10..19）
       VDD → Y 轨｜VSS → Z 轨｜PC6 → LED1.DI（直连，不串电阻）
  LED1 = WS2812B-1010（col 24/26）: DI←PC6 ｜ DO 空着 ｜ GND→Z 轨 ｜ VDD → **J2.#1**
  J2 (2P) = **电流口**: #1 = LED 的 VDD ｜ #2 = Y 轨（5V）
       · 插跳线 ⇒ 正常亮（看白/红/绿/蓝 循环）
       · 拔跳线、万用表 mA 档跨两脚 ⇒ 读到**灯自己的**电流（不含 MCU 的 2–3 mA）
       · 或跨 **1 Ω**：示波器/万用表 mV 档 —— 1 mV = 1 mA
```

摆位（9 单位 = 2.54 mm；行 y：Z=9 Y=18 J=45 I=54 H=63 G=72 F=81 E=108 D=117 C=126 B=135 A=144）：

| 件 | 落孔 | 说明 |
|---|---|---|
| `U1` 转接板 | col 10…19：**上排 row G**（conn0→G19 … conn9→G10）／**下排 row C**（conn10→C10 … conn19→C19）| 转接板本体盖住 G…C ⇒ 能插线的只有上半条 `J/I/H` 与下半条 `B/A` ✓ |
| `LED1` | `24F`(DO) `24E`(GND) `26E`(DI) `26F`(VDD) | 与 `pixel-chain-iap-breadboard1` 同一个 `led_block` 摆法 ✓ |
| `USB1` | `pin3F`(VCC) `pin4F`(D-) `pin5F`(D+) `pin6F`(GND) | **`TypeC-4P-Adapter` 库件**（13.6×11.7 mm，Type-C 母座 ＋ 4 孔 2.54 mm）；孔排离板上沿 2 mm ⇒ 板身朝下盖 ⇒ 同 bus 的 row J/I/H/G 空孔仍可插线 ✓；`D-/D+` 空着 |
| `J2` | `pin30J`(#1=LED_VDD) `pin31J`(#2=5V) | 横插；`#2` 直上 31Y、`#1` 沿 row J 回 `26J`（LED 的 VDD 那条）|
| `LINK1` | `pin40F…pin44F` = `5V0 3V3 GND DIO CLK` | 竖插版库件 ✓（同 `pixel-chain-iap-breadboard1`）|

导线：**全部交给 `bb_route4`**（`--nets=pixel_led_test_nets.py`）⇒ 图例 `bb_legend3` ⇒ 脚注。

用法:
    py -3.13 -X utf8 build_led_test_bb.py
    ⇒ py -3.13 -X utf8 F:\git\fritzing-parts-langhua\tools\render_bb.py \
          pixel-led-test-breadboard.fzz pixel-led-test-breadboard_preview.png 1800
    ⇒ py -3.13 -X utf8 <库仓>\tools\bb_probe.py    pixel-led-test-breadboard.fzz --nets=pixel_led_test_nets.py
    ⇒ py -3.13 -X utf8 <库仓>\tools\bb_precheck.py pixel-led-test-breadboard.fzz --nets=pixel_led_test_nets.py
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
import build_master_bb as BM                                                 # noqa: E402

SRC = HERE / "pixel-breadboard115.fzz"
OUT = HERE / "pixel-led-test-breadboard.fzz"
FZ_NAME = "pixel-led-test-breadboard.fz"
BUILD = HERE / "_work" / "_build_ledtest_bb.fzz"
ROUTED = HERE / "_work" / "_build_ledtest_bb.routed.fzz"
ROUTED_SYNC = HERE / "_work" / "_build_ledtest_bb.sync.fzz"
TOOLS = B1.TOOLS
LEGEND_ARGS = B1.LEGEND_ARGS
USER_PARTS = "C:/Users/huaru/Documents/Fritzing/parts/user/"

MI = {"U1": 90026001, "LED1": 90026002, "USB1": 90026003, "J2": 90026004, "LINK1": 90026005}
MI_WIRE_DUMMY = 90026100

# ── 摆位 ────────────────────────────────────────────────────────────────────────
U1_COL0 = 10                      # 转接板 col 10…19（上排 row G、下排 row C）
LED_COL0 = 24                     # 灯：col 24（DO/GND）＋ col 26（DI/VDD）
USB1_COL0, USB1_ROW = 3, "F"      # USB1 = TypeC-4P-Adapter：4 孔落 row F 的 col 3…6（板身往下盖）
J2_COL = 30                       # J2 = 电流口（PinHeader-1x2，横插，落 row J）
HDR_ROW = "J"
LINK_COL0 = 40                    # WCH-LinkE-V：落 row F 的 col 40..44（5V0 3V3 GND DIO CLK）

NOTES = [
    "★ 1010 灯珠电流测试台架（2026-12-25）：用一块剩下的 CH32V003 转接板烧 led-test-003.hex（白→红→绿→蓝 各 2 s 满亮循环）",
    "① U1 = CH32V003F4U6 转接板（col 10…19，上排 row G / 下排 row C）；PC6(12C) → LED1.DI（直连，不串电阻）",
    "② LED1 = WS2812B-1010（col 24/26）：GND → Z 轨；VDD 只从 J2 取电；DO 空着（单颗，后面不接）",
    "③ J2 = 电流口（pin30J=LED 的 VDD、pin31J=5V 轨）：插跳线＝正常；拔掉、万用表 mA 档跨两脚 ＝ 量灯自己的电流（不含 MCU 2–3 mA）",
    "④ 想用示波器：J2 两脚跨一只 1 Ω → 1 mV = 1 mA（白 ≈15 mV＝5 mA 版 ／ ≈60 mV＝普通档）；万用表 mV 档也能读",
    "⑤ 判据：白段（3 通道满亮）≈ 15 mA ＝ WS2812C-1010 小电流版；≈ 60 mA ＝ 普通 12–20 mA/通道（板上那颗 WS2812B-1010）",
    "⑥ 红段（单通道）差得更开：5 mA vs 12–20 mA，顺便看得出三个通道有没有接反 ★ 2026-12-25 实测：红/绿/蓝各 6.0 mA、白 18.0 mA（= 3×6）→ 确认到货是 5 mA 版",
    "⑦ USB1 = TypeC-4P-Adapter 库件（Type-C 母座转接板，丝印 VCC D- D+ GND，4 孔落 pin3F…pin6F）：VCC→Y 轨、GND→Z 轨，D-/D+ 空着 → 烧完拔 LinkE 就靠它供 5 V",
    "⑧ LINK1 = WCH-LinkE-V 竖插（只烧录用）：5V0→Y、GND→Z、DIO→U1.PD1(SWIO) —— 5 V 只能一个来源：插 USB1 时把 5V0 拔掉（反之亦然）",
    "⑨ 烧录：WCH-LinkUtility → 目标 CH32V003 → build/led-test-003.hex；烧完拔 LinkE、插 Type-C 就能看灯测电流",
]


def num(v):
    return B1.num(v)


def hole_xy(hid):
    return B1.hole_xy(hid)


def hdr_transform(module, col, n, row=HDR_ROW):
    """排针横插（转 90°）：n 根脚落同行的 `col … col+n-1` ✓ —— 同 `build_main_bb.py` 的 J1/J2 公式。"""
    anc = BM.anchors(module)
    ax0, ay0 = anc["connector0"]
    hx = 9.0 * col
    ry = {"J": 45.0, "F": 81.0}[row]
    tf = ('m11="0" m12="-1" m13="0" m21="1" m22="0" m23="0" '
          'm31="%s" m32="%s" m33="1"' % (num(hx - ay0), num(ry + ax0)))
    return tf, ["pin%d%s" % (col + k, row) for k in range(n)]


def sync_board_mirror(src, dst):
    """`bb_route4` 只写「导线 ↔ 孔」⇒ 板件那份里「脚 ↔ 孔」的回指要自己补回来（`bb_precheck` ⑧ 要双向一一对应）。"""
    import xml.etree.ElementTree as ET
    z = zipfile.ZipFile(src)
    name = [n for n in z.namelist() if n.endswith(".fz")][0]
    root = ET.fromstring(z.read(name))
    insts = list(root.iter("instance"))
    board = next(e for e in insts
                 if (e.get("moduleIdRef") or "") == B1.BOARD_MODULE_ID)
    bbox = board.find("views/breadboardView/connectors")
    byhole = {c.get("connectorId"): c for c in bbox}
    added = 0
    for e in insts:
        if e is board:
            continue
        mid = e.get("moduleIdRef") or ""
        if mid.startswith("Wire"):
            continue
        mi = e.get("modelIndex")
        for con in e.findall("views/breadboardView/connectors/connector"):
            cid = con.get("connectorId")
            cs = con.find("connects")
            if cs is None:
                continue
            for c in cs:
                if (c.get("layer") or "") != "breadboardbreadboard":
                    continue
                bc = byhole.get(c.get("connectorId"))
                if bc is None:
                    raise SystemExit("✗ 板件上没有孔 %s（%s.%s 说它插在那儿）"
                                     % (c.get("connectorId"), e.findtext("title"), cid))
                bcs = bc.find("connects")
                if bcs is None:
                    bcs = ET.SubElement(bc, "connects")
                if any((x.get("modelIndex") == mi and x.get("connectorId") == cid) for x in bcs):
                    continue
                ET.SubElement(bcs, "connect",
                              {"connectorId": cid, "modelIndex": mi, "layer": "breadboard"})
                added += 1
    body = b'<?xml version="1.0" encoding="utf-8"?>\n' + ET.tostring(root, encoding="utf-8")
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zo:
        for n in z.namelist():
            zo.writestr(n, body if n == name else z.read(n))
    print("板件回指补齐：%d 条（脚 ↔ 孔）⇒ %s" % (added, dst.name))


def main():
    z = zipfile.ZipFile(SRC)
    fz = [n for n in z.namelist() if n.endswith(".fz")][0]
    text = z.read(fz).decode("utf-8")
    blocks = B1.src_blocks(text)

    # 115 的板位 / 转接板 / 灯 的基准（同 build_chain_iap_breadboard1.build() ✓）
    bb_geo = re.search(r'<geometry z="[-\d.]+" x="([-\d.]+)" y="([-\d.]+)"', blocks["Breadboard1"])
    B1.BOFF = (B1.CANON_BOARD_XY[0] - float(bb_geo.group(1)),
               B1.CANON_BOARD_XY[1] - float(bb_geo.group(2)))
    geo = re.search(r'<geometry z="[-\d.]+" x="([-\d.]+)" y="([-\d.]+)">', blocks["U1"])
    B1.SRC_ADAPTER_XY = (float(geo.group(1)), float(geo.group(2)))
    B1.SRC_ADAPTER_COL0 = 21
    geo = re.search(r'<geometry z="[-\d.]+" x="([-\d.]+)" y="([-\d.]+)"', blocks["LED2"])
    B1.SRC_LED_XY = (float(geo.group(1)), float(geo.group(2)))
    B1.SRC_LED_COL0 = 38
    B1.RES_PATH = re.search(r'path="([^"]+)"', blocks["R5"]).group(1)
    B1.BOARD_PATH = re.search(r'path="([^"]+)"', blocks["Breadboard1"]).group(1)
    B1.LINKE_FZP = re.sub(r"WCH-LinkE\.fzp$", B1.LINKE_MODULE + ".fzp",
                          re.search(r'path="([^"]+)"', blocks["LINK1"]).group(1))

    peers = {}

    def plug(hole, cid, mi, layer):
        peers.setdefault(hole, []).append((cid, mi, layer))

    parts = []

    # ① U1：CH32V003F4U6 转接板（上排 row G、下排 row C）
    parts.append(B1.adapter_block(blocks["U1"], "U1", MI["U1"], U1_COL0))
    for i in range(20):
        plug(B1.adapter_pin_hole(U1_COL0, i), "connector%d" % i, MI["U1"], "breadboard")

    # ② LED1：WS2812B-1010
    parts.append(B1.led_block(blocks["LED2"], "LED1", MI["LED1"], LED_COL0))
    for i, h in enumerate(B1.led_holes(LED_COL0)):
        plug(h, "connector%d" % i, MI["LED1"], "breadboard")

    # ③ USB1 = **`TypeC-4P-Adapter`**（库件，2026-12-25 新做 ✓）：4 个孔落 row F 的 col 3…6
    #    （丝印 VCC D- D+ GND ⇒ connector0…3）；4 个孔离板子上沿 2 mm ⇒ 板身朝孔排**下方**伸
    #    ⇒ 同一条 bus 上面那 4 颗空孔（row J/I/H/G）还能插线 ✓
    #    J2 = 电流口（PinHeader-1x2，横插，落 row J）
    anc_ub = BM.anchors("TypeC-4P-Adapter")
    ub_holes = ["pin%d%s" % (USB1_COL0 + k, USB1_ROW) for k in range(4)]
    x0, y0 = hole_xy(ub_holes[0])
    ub_xy = (x0 - anc_ub["connector0"][0], y0 - anc_ub["connector0"][1])
    for k, h in enumerate(ub_holes):                       # 逐只脚自检：都落到声明的那颗孔 ✓
        ax, ay = anc_ub["connector%d" % k]
        want = hole_xy(h)
        if abs(ub_xy[0] + ax - want[0]) > 0.6 or abs(ub_xy[1] + ay - want[1]) > 0.6:
            raise SystemExit("✗ USB1.connector%d 落不到 %s（算得 %s）"
                             % (k, h, (ub_xy[0] + ax, ub_xy[1] + ay)))
    parts.append(BM.lib_part("TypeC-4P-Adapter", "USB1", MI["USB1"], ub_xy,
                             [("connector%d" % k, h) for k, h in enumerate(ub_holes)]))
    for k, h in enumerate(ub_holes):
        plug(h, "connector%d" % k, MI["USB1"], "breadboard")

    tf, j2_holes = hdr_transform("PinHeader-1x2", J2_COL, 2)
    parts.append(BM.lib_part("PinHeader-1x2", "J2", MI["J2"], (0.0, 0.0),
                             [("connector%d" % k, h) for k, h in enumerate(j2_holes)],
                             transform=tf))
    for k, h in enumerate(j2_holes):
        plug(h, "connector%d" % k, MI["J2"], "breadboard")

    # ④ LINK1：WCH-LinkE-V（竖插版）
    parts.append(B1.linke_block(blocks["LINK1"], "LINK1", MI["LINK1"]))
    for c in range(5, 10):
        plug("pin%dF" % (B1.LINK_COL0 + (9 - c)), "connector%d" % c, MI["LINK1"], "breadboard")

    # ⑤ 一根「空线」当 `bb_route4` 的导线模板（它要一个 `WireModuleID` 实例来克隆 ✓）
    #    ★ 它自己会把旧导线全删掉再重布 ⇒ 这根 1J→2J 不会留在成图里 ✓
    mi_dummy = MI_WIRE_DUMMY
    parts.append(B1.wire_block(mi_dummy, "pin1J", "pin2J", "#404040"))
    plug("pin1J", "connector0", mi_dummy, "breadboardWire")
    plug("pin2J", "connector1", mi_dummy, "breadboardWire")

    # 组装 .fz（照 115 的头；只删 <boards>）
    head = text[:text.index("<instances>") + len("<instances>")]
    head = re.sub(r"\s*<boards>.*?</boards>", "", head, flags=re.S)
    body = (head + "\n" + B1.board_block(peers) + "".join(parts)
            + "\n    </instances>\n</module>\n")

    keep = ("CH32V003F4U6", "WS2812B_1010_1")
    embed = [B1.LINKE_MODULE, "PinHeader-1x2", "TypeC-4P-Adapter"]
    part_files = []
    for mod in embed:
        d = TOOLS.parent / "svg" / mod
        for pat in ("part.%s.fzp" % mod, "svg.breadboard.%s_*" % mod, "svg.icon.%s_*" % mod):
            for p_ in sorted(d.glob(pat)):
                if "byHand" in p_.name:
                    continue
                part_files.append((p_, p_.name))
    if not part_files:
        raise SystemExit("✗ 库仓里缺件")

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
    print("摆位完成 ⇒ %s（件 %d 个｜用到的孔 %d 颗）" % (BUILD.name, len(parts) + 1, len(peers)))

    # ── 导线：交给 bb_route4（唯一实现 ✓）────────────────────────────────────────
    # ★ `PP_NORAIL=1`：**不许用对侧轨（下轨 X/W）** —— 本图开对侧轨时布线器会把 5 V 的
    #   「干线」选成 `pin31F→pin31W`（比接上轨短 17.8 mm），可那根竖直的会**压过 `SWIO` 那条
    #   斜线**（实测 `(279,81)-(279,180)` × `(207,144)-(387,45)`）⇒ 交集 1 ✗；
    #   关掉对侧轨后 **交集 0** ✓（代价：总长 283 → 342 mm，按「交集是头号指标」取这个 ✓）
    env = dict(os.environ, PP_NORAIL="1")
    cmd = [sys.executable, "-X", "utf8", "-W", "ignore", str(TOOLS / "bb_route4.py"),
           str(BUILD), str(ROUTED), "--nets=%s" % (HERE / "pixel_led_test_nets.py")]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                         env=env)
    tail = [ln for ln in ((res.stdout or "") + (res.stderr or "")).splitlines() if ln.strip()][-12:]
    print("bb_route4:", "\n   ".join(tail))
    if res.returncode != 0 or not ROUTED.exists():
        raise SystemExit("✗ bb_route4 失败（退出码 %s）" % res.returncode)

    # ★ `bb_route4` 只写「导线 ↔ 孔」的回指 ⇒ 板件那份里**脚 ↔ 孔**的记录被它清空了 ✗
    #   `bb_precheck` ⑧ 要「板件孔声明 ↔ 各件自己的孔连接」双向一一对应 ⇒ 这里从各件的
    #   `<connect … layer="breadboardbreadboard">` 把那一半补回板子上 ✓
    sync_board_mirror(ROUTED, ROUTED_SYNC)

    # ── 图例 + 脚注 ────────────────────────────────────────────────────────────────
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
        except Exception:                                                    # noqa: BLE001
            continue
    if not tmpl:
        raise SystemExit("✗ 找不到带 `BreadboardLogoText` 的模板稿")
    cmd = [sys.executable, "-X", "utf8", "-W", "ignore", str(TOOLS / "bb_legend3.py"),
           str(ROUTED_SYNC), str(OUT)] + LEGEND_ARGS + \
          [tmpl, "--nets=%s" % (HERE / "pixel_led_test_nets.py")]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    print("图例:", ((res.stdout or "").strip().splitlines() or [""])[-1])
    if res.returncode != 0:
        raise SystemExit("✗ bb_legend3 失败：%s" % (res.stderr or "")[-500:])
    B1.add_notes(OUT, NOTES, y0=250.0)      # 竖插 LinkE 往下伸到 ~238 ⇒ 脚注从 250 起 ✓
    print("wrote %s（%d KB）" % (OUT.name, OUT.stat().st_size // 1024))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
