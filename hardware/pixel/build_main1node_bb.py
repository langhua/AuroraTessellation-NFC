# -*- coding: utf-8 -*-
r"""**主板 ＋ 1 个节点**（像素台架）—— `pixel-main1node-breadboard.fzz`

★ 2026-12-20 用户要：「画一张新图，只接一个 node 的，并在图上注明主控、节点等」。
  · **主板** = [`pixel-main-breadboard-v2.fzz`](pixel-main-breadboard-v2.fzz) 整套（`build_main_bb.py` 出的那张：
    `U2` nanoCH32V203 ＋ `U1` CH32V006F8P7（**TSSOP20**）链主控 ＋ `LCD1` 1.9″ 屏 ＋ `J1/J2/J3`）原样搬过来 ✓
  · **节点** = [`pixel-breadboard118.fzz`](pixel-breadboard118.fzz) 的**面包板视图**（像素台架：
    `L1` 线圈 ＋ `D3` BAS70 全波整流 ＋ `R1/C1` 包络 RC ＋ `U1` = **`CH32V006F8P7`（TSSOP20）** ＋ `1010` 灯 ＋ `J1/J2` 3P）
    —— 件名加 `N_` 前缀、`modelIndex` 挪 `+1e8`（同一套合并规矩，见 `build_system_bb.py`）✓
  ★★ 2026-12-25 晚：节点源稿从 `pixel-breadboard116`（CH32V003 / QFN 脚序）换成 **`pixel-breadboard118`**
    —— 用户实际焊的是 **TSSOP20 的 `CH32V006F8P7`**（脚序比 QFN 整体 +3 位，118 已把 8 张网重落过 ✓）
  · **连线只有一根 3P 线**：主板 `J3`（链首，1=5V 2=GND 3=DATA）→ 节点 `J1`（3P 进）
    ⇒ 这就是「只接一个 node」的那张台架图 ✓
  · 图上直接写**中文标注**（主控 / 链主控 / 屏 / 节点 / 线圈 / 3P 线…），不用翻文档也认得出 ✓

摆位（草图单位；9 单位 = 2.54 mm）：

| 块 | 位置 | 说明 |
|---|---|---|
| 主板 | (0, 0) 原位不动 | 内容 x −4.6…602、y 0…180（板）＋ 屏垂到 295 ＋ UA/UB 到 307 |
| 节点（像素台架）| 主板**正下方**：dx = +200、dy = **+420** | 板 18…198 ⇒ 438…618；`J1` 脚 = (506/515/524, 483) |
| 3P 线（3 根）| 主板 `J3`（459/468/477, 81）→ 下 → 横道 y = **364 / 352 / 340** → 节点 `J1` | ★ 横道**从下往上**排（5V 最低、DATA 最高）⇒ 三根**一次都不交叉** ✓ |

★ 为什么把主板原来的脚注删掉重写：那块脚注占 y=322…462、宽到 x≈1070 —— 节点要摆在那儿 ✗。
  新图的脚注统一写在最下面（y=700 起），主板那张图自己的脚注仍在 `pixel-main-breadboard-v2.fzz` 里 ✓。

用法: `py -3.13 -X utf8 build_main1node_bb.py`
      ⇒ `render_bb.py pixel-main1node-breadboard.fzz pixel-main1node-breadboard_preview.png`
"""
import os
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_system_bb as SB                                                 # noqa: E402
import build_chain_iap_breadboard1 as B1                                     # noqa: E402

TOOLS = SB.TOOLS
SRC_MAIN = HERE / "pixel-main-breadboard-v2.fzz"
SRC_NODE = HERE / "pixel-breadboard118.fzz"   # ★ 2026-12-25 晚：节点也换 TSSOP20 006 ⇒ 源稿用 118
OUT = HERE / "pixel-main1node-breadboard.fzz"
FZ_NAME = "pixel-main1node-breadboard.fz"

NODE_DX, NODE_DY = 198.0, 423.0        # ★ W_CABLE 的 6 个锚点要正好落在 J3 / N_J1 的脚上 ⇒ 是 (-2,+3) 那一挪（别改回去）
MI_NODE = 100_000_000
MI_WIRE = 200_000_000

# 3P 线三根的颜色（同主板那张的图例：5V 红 / GND 深灰 / CHAIN_DATA 蓝 ✓）
C_5V, C_GND, C_DATA = "#cc1414", "#404040", "#418dd9"
LANE = {"5V": 364.0, "GND": 352.0, "DATA": 340.0}     # ★ 5V 最低、DATA 最高 ⇒ 不交叉

# ── 图上的中文标注（x = 左缘、y = 上缘；单位＝草图单位）────────────────────────
# ★★ 2026-12-20 晚：**`font`（SVG 里的字号，单位=viewBox 单位）必须留 10.0** ✗ 别调大！
#   `bb_legend3.shape_svg()` 的 viewBox 是 `10 × 字数` ⇒ 每个字只有 **10 单位**宽，
#   把 font 设成 14.4 就等于让字宽 14.4 单位 ⇒ 文字比盒子宽 44% ⇒ **Fritzing 按盒子裁字** ✗
#   （用户 2026-12-20 实拍：`② 节点（像素台…` 被切了半句，`①` 那段侥幸没露馅）
#   ⇒ 要“标题大一号”就把**盒子的 mm 尺寸**乘 1.44（字随盒子等比放大 ✓ 宽高比不变 ✓）。
LABELS = [
    # 文本                                          x      y     scale
    ("① 主板（主控 U2 ＋ 链主控 U1 ＋ 屏 LCD1）",  -4.6, -46.0, 1.44),
    ("主控 U2（nanoCH32V203）",                     20.0, -20.0, 1.0),
    ("屏 LCD1",                                    205.0, -20.0, 1.0),
    ("链主控 U1（CH32V006）",                       300.0, -20.0, 1.0),
    ("J3 链首",                                    480.0, -20.0, 1.0),
    ("② 节点（像素台架）",                          185.0, 392.0, 1.44),
    ("线圈 L1",                                    185.0, 412.0, 1.0),
    ("节点 MCU（CH32V006 TSSOP20）",                240.0, 412.0, 1.0),
    ("1010 灯",                                    545.0, 412.0, 1.0),
    ("3P 线：5V / GND / DATA —— 主板 J3 → 节点 J1",  570.0, 340.0, 1.0),
]

NOTES = [
    "★ 主板 ＋ 1 个节点（像素台架）—— 2026-12-20 台架图（只接一块节点）；主板、节点各自那张仍单独留着 ✅",
    "① 主板：主控 U2 = nanoCH32V203（USB-CDC 上报 ＋ 驱动 1.9 寸屏）｜链主控 U1 = CH32V006（PD2 出链波形 ＋ USART1 接 U2）｜屏 LCD1（SPI1）｜J1/J2 = 2 路 5V 输出",
    "② 节点（像素台架）：线圈 L1（13.56 MHz 感应）→ D3 BAS70 全波整流 → R1 10kΩ / C1 100nF → 节点 PD6(ADC_IN6) 量包络；PD5 开漏放电；1010 灯；J1 = 3P 进、J2 = 3P 出（接下一块）",
    "③ 3P 线（图上红=5V、深灰=GND、蓝=DATA）：主板 J3（链首：1=5V 2=GND 3=DATA，脚 51F/52F/53F）→ 节点 J1（3P 进）",
    "④ 板间那一对：U2.PA9(TX) → U1.PD6、U2.PA10(RX) ← U1.PD5 = USART1（115200 8N1，收 64 字节读数帧 AA 55 40 40 … CRC8）；U1 → 节点 走链上 DATA 那一根线（PD2）",
    "⑤ 固件：U2 = firmware/main-mcu｜U1 = firmware/chain-iap 的 u1-master-006.hex（读数版，006）｜节点 = chain-node-006.hex（含 READV 读数回传 ＋ rc.c 的 ADC 采样）",
    "⑥ 图上的 WCH-LinkE-V（LINK1 = 烧节点/主控的 SWIO）与 nanoDLA（LA0 = 抓链上波形）是台架仪器，不参与读数",
    "⑦ 线色同主板那张的图例：5V 红 #cc1414 ｜ GND 深灰 #404040 ｜ CHAIN_DATA 蓝 #418dd9（其余线仍是像素台架自己的配色 ✓）",
]


def tw(s, scale=1.0):
    """文字盒宽度（mm）—— **每个字一格**（`bb_legend3.shape_svg` 的 viewBox 是 `10 × 字数`），
    宽高都得按**字数**算（中文/西文同宽），不然盒子比例和 viewBox 对不上 ⇒ 字被拉伸 ✗
    （`render_bb.py` 的「盒内缩放两边相等」那一行会当场报 ✓）；`scale` 只放大盒子 ✓"""
    sys.path.insert(0, str(TOOLS))
    import bb_legend3 as LG                                                  # noqa: E402
    return LG.W_CJK * len(s) * scale


def th(scale=1.0):
    sys.path.insert(0, str(TOOLS))
    import bb_legend3 as LG                                                  # noqa: E402
    return LG.H_TITLE * scale


def main():
    zm = zipfile.ZipFile(SRC_MAIN)
    fz = [n for n in zm.namelist() if n.endswith(".fz")][0]
    root = ET.fromstring(zm.read(fz))
    host = root.find("instances")

    # ① 删掉主板自己的脚注（LogoText 且 y ≥ 300）—— 让位给节点块；图例那批（y<300）留着 ✓
    gone = 0
    for inst in list(host):
        if not (inst.get("moduleIdRef") or "").endswith("BreadboardLogoTextModuleID"):
            continue
        g = inst.find("views/breadboardView/geometry")
        if g is not None and float(g.get("y") or 0.0) >= 300.0:
            host.remove(inst)
            gone += 1
    print("删掉主板旧脚注 %d 行（节点要摆在那儿）" % gone)

    # ② 节点块（像素台架）
    insts, bundle = [], {}
    blocks = SB.add_block(insts, bundle, SRC_NODE, NODE_DX, NODE_DY, "N_", MI_NODE)
    for e in insts:
        host.append(e)
    added = {id(e) for e in insts}
    print("节点块：搬来 %d 个实例（含线）｜件名加 N_ 前缀、modelIndex +%d" % (len(insts), MI_NODE))

    # ③ 3P 线：主板 J3 → 节点 N_J1
    j3 = next(i for i in host if (i.findtext("title") or "").strip() == "J3")
    nj1 = blocks["J1"]
    mi = MI_WIRE
    for i, (net, color) in enumerate((("5V", C_5V), ("GND", C_GND), ("DATA", C_DATA))):
        cid = "connector%d" % i
        pa, pb = SB.cpos(j3, cid), SB.cpos(nj1, cid)
        lane = LANE[net]
        pts = [pa, (pa[0], lane), (pb[0], lane), pb]
        mi = SB.add_wire(insts, mi, pts, color, (cid, j3), (cid, nj1))
        print("   %-4s (%.0f,%.0f) →（横道 y=%g）→ (%.0f,%.0f)"
              % (net, pa[0], pa[1], lane, pb[0], pb[1]))
    for e in insts:                       # `add_wire` 把新的线段也塞进 `insts` 了
        if id(e) not in added:
            host.append(e)
            added.add(id(e))

    # ④ 图上标注
    sys.path.insert(0, str(TOOLS))
    import bb_legend3 as LG                                                  # noqa: E402
    tmpl = next(e for e in host
                if (e.get("moduleIdRef") or "").endswith("BreadboardLogoTextModuleID"))
    mi = max(int(i.get("modelIndex")) for i in host.iter("instance")) + 1
    for text, x, y, scale in LABELS:
        host.append(LG.make_text(tmpl, mi, text, "#111111", x, y, tw(text, scale),
                                 th(scale), LG.FONT_ROW))        # ★ font 固定 10.0（见上面那段）
        mi += 1
    print("中文标注 %d 条 ✓" % len(LABELS))

    # ⑤ 写 .fzz（主板自己那批文件 ＋ 节点块带来的文件）
    body = b'<?xml version="1.0" encoding="utf-8"?>\n' + ET.tostring(root, encoding="utf-8")
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as zo:
        for n in zm.namelist():
            zo.writestr(n, body if n == fz else zm.read(n))
        for n, data in sorted(bundle.items()):
            if n not in zm.namelist():
                zo.writestr(n, data)
    print("wrote %s（%d KB）" % (OUT.name, OUT.stat().st_size // 1024))

    # ⑥ 脚注（写在最下面，避开节点块）
    B1.add_notes(OUT, NOTES, y0=700.0)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
