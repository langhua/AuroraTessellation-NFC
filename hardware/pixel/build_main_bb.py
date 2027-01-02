# -*- coding: utf-8 -*-
r"""**主板**面包板图 —— `pixel-main-breadboard-v2.fzz`（= 主控 + 配电 **＋ 1.9″ 屏**）

★ 2026-12-19 用户定：「下一步做啥？搭主板吧，当前的 `pixel-master-breadboard.fzz` ＋ 1.9 寸屏幕」
⇒ 就是把 [`pixel-master-breadboard.fzz`](pixel-master-breadboard.fzz) 那张（`U2` nanoCH32V203 →
`U1` CH32V006 线驱动 → `J3` 链首）**加上 1.9″ 屏**（`LCD1` = 库件 `TFTSPI1.9in`，ST7789 170×320）。

★★ 2026-12-20 用户手改摆位（[`pixel-main-breadboard_byHand.fzz`](pixel-main-breadboard_byHand.fzz)）：
**nano 挪到最左边**（USB-C 口在左边，上一版的摆法屏本体正好把 USB 口挡住 ✗）、**屏挪到中间
cols 24…31**、**U1 上移一行**（脚 row H / row D）；接线只画了一半 ⇒ 这里按新摆位重排并补全。

摆位（草图单位；9 单位 = 2.54 mm）：

| 件 | 位置 | 说明 |
|---|---|---|
| `U2` nanoCH32V203 | **上排 20 只脚插进 `1C…20C`**（col 1 起）| 本体（y=119.3…225.6）往**下**盖住 cols 1…20 的 row C/B/A ＋ 下轨；row D 只剩 2.3 单位（贴着本体边沿）⇒ 上排每根信号从**同列 row E** 引（`8E…14E`、`19E`）|
| `LCD1` `TFTSPI1.9in` | **脚在 `24F…31F`**（`connector0…7` 左→右）| GND/VCC/SCL/SDA/RES/DC/CS/BLK；本体往**下**甩到板外（盒子 y=75.3…295）⇒ 导线只能插本体上沿**以上**那 4 行 `G/H/I/J` ✓ |
| `U1` CH32V006F8P7（TSSOP20）转接板 | col 35…44，**上排脚 row H、下排脚 row D** | 比上一版上移一行；★ 2026-12-25 晚：用户实际焊的是 TSSOP20（`F8P7`）不是 QFN20（`F8U7`）⇒ 脚序整体 **+3 位**：VDD=`36H`、VSS=`38H`、PD2=`43D`、PD5=`43H`、PD6=`42H`、PD1(SWIO)=`42D` |
| `J1`/`J2`、`J3` | col 46/47、48/49、51/52/53（row F）| 不变 ✓ |

供电（4 根，用户手画的形状，沿用）：
- `U2` 的 GND = `connector22`（上排 col 1）→ `1E↔1F` 跨中央槽 → `1J →3Z`（45°）进 **Z 轨**
- `U2` 的 5V = `connector48`（上排 col 2）→ `2E↔2F` → `2J →3Y` 进 **Y 轨**
- ★ **下轨（X/W）不用了** ⇒ 上一版那两根并轨线 `58W→58Y` / `60X→60Z` 删掉 ✓
- 屏 GND：`24J → 24Z`（Z 轨，竖直一根）｜ 屏 VCC（3.3 V）：`25G → 19E`（= `U2` 的 `VDD_VIO_1`）

屏的 6 根信号（2026-12-20 用户选 A ✓ **仍走 SPI1**：`PA5`=SCK、`PA7`=MOSI）：
  `SCK→PA5(14)`、`MOSI→PA7(16)`、`RESET→PA4(13)`、`DC→PA3(12)`、`CS→PA2(11)`、`BLK→PA1(10)`
  —— 从 `U2` 上排**同列 row E** 的孔引（`8E/10E/11E/12E/13E/14E`），走 **row J(45) … 屏本体上沿
  (75.3)** 那条带子里的**嵌套横道**（6 条，3 单位一档），落屏的 `27J/26I/28I/29H/30H/31G` ⇒ **0 交叉** ✓

★ 为什么横道在 row J **下面**（而不是上一版板顶那条带子 y=18…45）：屏 GND 那根 `24J→24Z` 竖直
  穿过板顶那条带子（x=216），会把带子截断 ⇒ 信号线只能从它下面走 ✓
★ 为什么落孔行不是一排 row J：唯一倒序的那对（`PA7`=col 8 → 屏 SDA=col 27 ／ `PA5`=col 10 →
  屏 SCL=col 26）靠「外层那根走上面一档、落孔落下一行」（`27J` 比 `26I` 高一行）错开 ⇒ 两根互不
  相交 ✓；其余 4 根落相邻那一行，竖脚都只有 3 单位 ✓
★ `U2` 下排只剩 2 根线（`PA9`→`PD6`、`PA10`→`PD5`，都是 USART1）：都得绕过屏本体下沿（y=295）
  ⇒ 两条横道 `y=300`（UA，浅）／`y=307`（UB，深）。
  ★★ 2026-12-25 晚（U1 换 TSSOP20 后）：**PD5/PD6 在 U1 的上排 row H**（col 43 / 42），转接板本体
  盖住 row G…D 那一片 ⇒ 同一条 bus 只有 **row I(54) / row J(45)** 露在外面 ⇒ 两条线必须**绕到板子上沿**：
  两根都走屏与 U1 之间的缝（`x=300.6` / `304.4`）→ 走廊 `y=49.5` 落 `pin42I`、走廊 `y=56.5` 落 `pin43I`
  （两条走廊都在 row J 以下 ⇒ 轨道竖线一根都不跨 ⇒ **0 交叉**）。脚注因此从 `y=322` 起（别让字压在线上 ✓）

用法: `py -3.13 -X utf8 build_main_bb.py`
      ⇒ `render_bb.py pixel-main-breadboard-v2.fzz pixel-main-breadboard-v2_preview.png`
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
OUT = HERE / "pixel-main-breadboard-v2.fzz"
FZ_NAME = "pixel-main-breadboard-v2.fz"
BUILD = HERE / "_work" / "_build_main_bb.fzz"
TOOLS = B1.TOOLS
LEGEND_ARGS = B1.LEGEND_ARGS
USER_PARTS = "C:/Users/huaru/Documents/Fritzing/parts/user/"

LCD_MOD = "TFTSPI1.9in_27347880dd6cf106f04d9a1fdcbc32e8_1"
LCD_TITLE = "LCD1"
LCD_COL0 = 24                                  # ★ 用户手改：屏脚 col 24…31（row F）
LCD_HOLES = ["pin%dF" % (LCD_COL0 + i) for i in range(8)]

U1_COL0 = 35
U1_ROW_TOP, U1_ROW_BOT = "H", "D"              # ★ 用户手改：上移一行（G/C ⇒ H/D）
U1_MODULE = "CH32V006F8P7"                     # ★ 2026-12-25 晚：主控是 TSSOP20 那颗（不是 QFN20 的 `F8U7`）⇒ 脚序整体 **+3 位**
NANO_COL0 = 1                                  # ★ 用户手改：nano 上排 20 只脚插 col 1…20（row C）
NANO_XY = (9.0 * NANO_COL0 - 6.7, 126.0 - 6.7)  # ⇒ connector22 正好落 pin1C（公差 0.04 ✓）
J1_COL, J2_COL, J3_COL = 46, 48, 51

MI = {"U1": 90024001, "U2": 90024002, "J1": 90024003, "J2": 90024004,
      "J3": 90024005, "LCD": 90024006}
MI_WIRE0 = 90024101

# nano 上排 20 只脚（左→右）—— 全部插进 pin1C…pin20C ✓
NANO_TOP = ["connector22", "connector48", "connector21", "connector20", "connector18",
            "connector17", "connector7", "connector16", "connector15", "connector14",
            "connector13", "connector12", "connector11", "connector10", "connector9",
            "connector1", "connector44", "connector45", "connector23", "connector34"]

# ── 孔 → 孔 的直跳线 ─────────────────────────────────────────────────────────
HOLE_WIRES = [
    ("5V",  "pin46J", "pin46Y"),      # J1.1（J1 的脚在 46F）
    ("GND", "pin47J", "pin47Z"),      # J1.2（47F）
    ("5V",  "pin48J", "pin48Y"),      # J2.1
    ("GND", "pin49J", "pin49Z"),      # J2.2
    ("5V",  "pin51J", "pin51Y"),      # J3.1
    ("GND", "pin52J", "pin52Z"),      # J3.2
    ("5V",  "pin36J", "pin36Y"),      # U1 VDD（TSSOP pin 9 = connector8 → 脚在 36H）
    # ★ U1 VSS（TSSOP pin 7 = connector6 → 脚在 38H）：⚠ **col 38 的 Y/Z 孔是「孤儿孔」**
    #   —— RSR03MB102 的电源轨**每 6 列断一次**（断点 = col 8/14/20/26/32/**38**/44/50/56，
    #   那几列的 X/W/Y/Z 不在任何 `<bus>` 里）= 插上去不通 ✗ ⇒ 从 38J **斜**拉到隔壁段的 `39Z` ✓
    ("GND", "pin38J", "pin39Z"),
    ("GND", "pin1E",  "pin1F"),       # U2 的 VSS_1（脚 1C）跨中央槽 → col 1 上半条
    ("5V",  "pin2E",  "pin2F"),       # U2 的 5V（脚 2C）跨中央槽 → col 2 上半条
    ("GND", "pin24J", "pin24Z"),      # 屏 GND → Z 轨（竖直一根 ✓ 用户手画）
]

# ── U2 下排（悬在板外）那 2 根：绕过屏本体下沿（y=295）→ 绕到 U1 **上沿**（row I）────────
#   (网, nano 的 connector, 下去那道横道的 y, [拐点…], 终孔)
#   ★ 起点在 nano 的**脚**上（没插孔 ⇒ 豁免 ✓）⇒ 由 `poly_wire` 拼
#   ★★ 2026-12-25 晚 U1 换 TSSOP20（`CH32V006F8P7`）后这两根**必须绕一圈**：
#     TSSOP 的 PD5/PD6（connector1/2）落在**上排 row H**（col 43/42），而 U1 转接板本体
#     （x 306…400.5 / y 58.5…121.5）盖住 row G/F/E/D 那一片 ⇒ 同一条 bus 里**只有 row I(54)/row J(45) 露在外面**
#     （原来 QFN 的 PD5/PD6 在下排 row D，落 row A 就行 ✗ 现在不行）
#     ⇒ 两条线一起走**左边**那条缝（屏本体右缘 298.9 ↔ U1 本体左缘 306，7 单位宽 ⇒ 两根竖线
#       挤在 x=300.6 / 304.4）爬到板子上沿，再走两条走廊：
#       · UA（PD6，col 42）走 y=49.5（row J 45 ↔ row I 54 之间、没有孔）→ 落 `pin42I`
#       · UB（PD5，col 43）走 y=56.5（row I 54 ↔ 本体上沿 58.5 之间）→ 落 `pin43I`
#     ★ 两条走廊都在 row J 以下 ⇒ **一根轨道竖线都不跨**（cols 36/38 的轨道线只占 y 18…45）⇒ **0 交叉** ✓
#     ⚠ 为什么不去右边那条缝（x=405）：`pixel-main1node` 图里 J1/J2 被用户手挪到 col 45/46（本体
#       x 400.5…418.5）⇒ 右边那条缝给堵死了 ⇒ 两张图统一走左边 ✓（2026-12-25 定）
NANO_BENT = [
    ("UA", "connector29", 300.0,
     [(300.6, 300.0), (300.6, 49.5), (378.0, 49.5)], "pin42I"),
    ("UB", "connector30", 307.0,
     [(304.4, 307.0), (304.4, 56.5), (387.0, 56.5)], "pin43I"),
]

# ── 屏的 6 根信号：U2 上排同列 row E 的孔 → 直上 → 45° → 横道 → 45° → 屏的同列孔 ──────
#   (网, 起孔, 横道 y, 终孔)
#   ★★ 2026-12-19 用户定（`docs/breadboard-routing-rules.md` **A14** ✓）：**面包板上没有"出脚线"** ✗
#     —— 跳线从孔里出来**直接沿它那一列往上走** ✓，✗ 不许先横挪半格到"列间缝"再拐 ✗
#   ★★ 2026-12-19 晚 用户又定（**A15**：**线距 = 一个孔距 9 单位 = 2.54 mm** ✓，手改版
#     `pixel-main-breadboard_byHand.fzz` 就是照这个画的 ✓）：原来 3 单位一档的 6 条横道太密 ——
#     实物导线有粗细、人的手拿不住 ⇒ 6 条横道改成 **9 单位一档**（`21 / 30 / 39 / 48 / 57 / 66`）：
#     上面 3 条走**板顶那条带子**（Y 轨 18 与 row J 45 之间、没有孔 ✓），下面 3 条走 row J 与屏本体
#     上沿(75.3) 之间（每条都离孔行 ≥3 ⇒ 不遮挡 ✓）
#   ★ 每根的形状（照用户手改版 ✓）：从孔**直上** → 45° → 横道 → 45° → 落孔（斜段 `D1`/`D2`）；
#     `D2 = 落孔行 − 横道 y`（上 3 根 24/15/6、下 3 根 6/6/6 ✓），`D1 = 9` 固定
LCD_SIG = [
    ("MOSI",  "pin8E",  21.0, "pin27J"),
    ("SCK",   "pin10E", 30.0, "pin26J"),
    ("RESET", "pin11E", 39.0, "pin28J"),
    ("DC",    "pin12E", 48.0, "pin29I"),
    ("CS",    "pin13E", 57.0, "pin30H"),
    ("BLK",   "pin14E", 66.0, "pin31G"),
]
LCD_SIG_D1 = 9.0                               # 出孔那一段 45° 拐角（照用户手改版 ✓）

# ── 其余孔 → 孔 折线 ────────────────────────────────────────────────────────
#   (网, 起孔, [拐点…], 终孔)
BENT_H2H = [
    # U2 的 GND：col 1 上半条 →(45°)→ 3Z（Z 轨 = 板地）★ 用户手画 ✓
    ("GND", "pin1J", [(9.0, 27.0)], "pin3Z"),
    # U2 的 5V：col 2 上半条 →(45°)→ 3Y（Y 轨 = 5 V）★ 用户手画 ✓
    ("5V",  "pin2J", [(18.0, 27.0)], "pin3Y"),
    # 屏 VCC（3.3 V）：25G →(45°)→ 19E（U2 的 VDD_VIO_1，脚在 19C）★ 用户手画 ✓
    ("3V3", "pin19E", [(171.0, 96.0), (195.0, 72.0)], "pin25G"),
    # CHAIN_DATA：J3.3（53F）同列 53J → 沿 J3 右边（缝 x=481.5）下行 → 沿 **row C** 往西**直接插进 43C**
    #   ★ 2026-12-19 用户看图：「（40C 那一小段）也是需要改的吧？」⇒ 横段从 y=130.5 挪到 **y=126**
    #     （= 落孔那一行）⇒ 不再有"横到头再往上拐 4.5"的小脚 ✓
    #     ★ 2026-12-25 晚：U1 换 TSSOP ⇒ PD2 = connector18 → 脚在 **43D**（col 43）⇒ 终孔 40C → **43C**
    #     —— 这一路要**跨过** `44C…53C` 那些**空孔**（按 A14 空孔不是障碍 ✓；用户手改版也是这么画的 ✓）
    ("CHAIN_DATA", "pin53J",
     [(481.5, 45.0), (481.5, 126.0)], "pin43C"),
]

NOTES = [
    "★ 主板（2026-12-20 用户手改摆位）：U2 nanoCH32V203 挪到最左（上排插 1C…20C）→ U1 CH32V006（2026-12-25 从 003 换成 006；TSSOP20 F8P7）→ J3 链首；外加 1.9 寸屏 LCD1",
    "① 屏 LCD1（TFTSPI1.9in，ST7789 170x320）脚插 row F 的 col 24…31（左→右 GND VCC SCL SDA RES DC CS BLK）；导线插同列 row G…J（本体上沿 75.3 以上）",
    "② 屏 GND（24J）→ 24Z 进 Z 轨（黑）；屏 VCC（25G）→ 19E = U2 的 VDD_VIO_1（3.3 V，黄线；别接 5V 的那根红的）",
    "③ 屏 6 根信号（SPI1，用户选 A）：SCK→PA5(14) MOSI→PA7(16) RES→PA4(13) DC→PA3(12) CS→PA2(11) BLK→PA1(10)；从同列 row E 的孔引",
    "④ 5V：U2 的 5V（上排 col 2 = conn48）→ 2E—2F → 2J →3Y 进 Y 轨；GND：U2 的 VSS_1（col 1 = conn22）→ 1E—1F → 1J →3Z 进 Z 轨",
    "⑤ U1 = CH32V006F8P7（TSSOP20 转接板 col 35…44，上排 row H / 下排 row D）：VDD=(36,H)、VSS=(38,H)、PD2=(43,D)、PD5=(43,H)、PD6=(42,H)、PD1/SWIO=(42,D) —— 比 QFN 版脚序整体 +3 位",
    "⑥ U2 → U1：PA9→PD6（落 42I）、PA10→PD5（落 43I）；两根从 U2 下排绕屏底 y=300/307 → 沿屏与 U1 之间那条缝（x=300.6 / 304.4）爬到 row I 再落孔（TSSOP 的 PD5/PD6 在上排 row H）",
    "⑦ J1/J2 = 2 路 5 V 输出（脚 46F/47F、48F/49F）；J3 = 链首（51F/52F/53F；**1=DATA 2=GND 3=5V**，"
    "2027-01-02 转 180° 后与节点台 J3 同序）",
    "⑧ 下轨 X/W 不用（所以没有并轨线）；U2 本体（y=119.3…225.6）盖住 cols 1…20 的 row C/B/A → 引线用同列 row E（y=108，离本体 11.3）",
    "⑨ 屏信号 6 条横道 y=21/30/39/48/57/66 —— 9 单位一档 = 2.54 mm（一个孔距）；每根 = 直上 →45°→ 横道 →45°→ 落孔；BLK=PA1 可 PWM 调光",
]


def num(v):
    return B1.num(v)


def hole_xy(hid):
    return B1.hole_xy(hid)


def adapter_pin_hole(col0, conn_idx):
    """转接板 connectorN（connector0 = 上排最右那只）落在哪颗孔 —— 上排 row H、下排 row D ✓"""
    p = conn_idx + 1
    if p <= 10:
        return "pin%d%s" % (col0 + 10 - p, U1_ROW_TOP)
    return "pin%d%s" % (col0 + p - 11, U1_ROW_BOT)


def adapter_block_hd(src, title, mi, col0):
    """↑ **CH32V006F8P7**（TSSOP20）转接板实例（20 只脚各插一颗孔 ✓）—— `B1.adapter_block` 的 H/D 版（上移一行）。

    ★ 2026-12-25 用户：**主控也换成 006**（烧录只认 CH32V002/4/5/6/7 一档，免得选错芯片）。
    ★★ 2026-12-25 晚 用户：**是 TSSOP20 那颗 `CH32V006F8P7`**（不是 QFN20 的 `F8U7`）。
      转接板几何（2×10、列距 6 格、锚点）与 003/QFN **逐点相同** ⇒ 孔位不动 ✓，
      但 **connector 号整体 +3 位**（VDD 5→8、VSS 3→6、PD2 15→18、PD5 18→1、PD6 19→2、PD1 14→17）
      ⇒ 连到 U1 的那 6 张网**落点全要重挑**（见 `HOLE_WIRES` / `NANO_BENT` / `BENT_H2H` 里 2026-12-25 的注）✓
      （`reuse_block` 照抄的是 115 的 003 块 ⇒ 这里做一次字符串替换换件 ✓）"""
    x, y = B1.SRC_ADAPTER_XY
    dx = 9.0 * (col0 - B1.SRC_ADAPTER_COL0)
    conns = [B1.conn_block("connector%d" % i, "breadboard", adapter_pin_hole(col0, i))
             for i in range(20)]
    blk = B1.reuse_block(src, title, mi,
                         (x + dx + B1.BOFF[0], y - 9.0 + B1.BOFF[1]), conns)
    return blk.replace("CH32V003F4U6", U1_MODULE)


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

    # ── U1：CH32V006F8P7（TSSOP20）转接板（上排 row H、下排 row D）──────────────────
    parts.append(adapter_block_hd(blocks["U1"], "U1", MI["U1"], U1_COL0))
    for i in range(20):
        plug(adapter_pin_hole(U1_COL0, i), "connector%d" % i, MI["U1"], "breadboard")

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
    #   ★ 2027-01-02 用户把插座**转 180°**（→ 1=DATA 2=GND 3=5V）：为的是和**节点台的 `J3`** 同序
    #     （节点 `J3` = 1=DATA_IN_C／2=GND／3=5V_IN；节点 `J1`/`J2` 是 1=5V_IN，接错就 5V↔DATA 对调 ✗）
    #   孔位**不变**（仍 `pin51F/52F/53F`）⇒ 只有 connector 号 1↔3 对调（`fix_main_byHand.py` 同一件事）
    ax0, ay0 = anc_j3["connector0"]
    j3_xy = (450.0, 72.0)
    tf_j3 = ('m11="-1" m12="0" m13="0" m21="0" m22="-1" m23="0" '
             'm31="36" m32="45" m33="1"')
    j3_conns = []
    for k, hole in ((0, "pin%dF" % (J3_COL + 2)), (1, "pin%dF" % (J3_COL + 1)),
                    (2, "pin%dF" % J3_COL)):
        j3_conns.append(("connector%d" % k, hole))
        plug(hole, "connector%d" % k, MI["J3"], "breadboard")
    parts.append(BM.lib_part("SH-1.0-3P-V", "J3", MI["J3"], j3_xy, j3_conns, transform=tf_j3))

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

    # ── nano（U2）：上排 20 只脚插 1C…20C；下排 2 根线（UA/UB）────────────────────
    nx, ny = NANO_XY
    nano_links = {}

    def pin_xy(cid):
        ax, ay = anc_nano[cid]
        return (nx + ax, ny + ay)

    for net, cid, lane, bends, end_hole in NANO_BENT:
        p0 = pin_xy(cid)
        pts = [p0, (p0[0], lane)] + list(bends) + [hole_xy(end_hole)]
        nano_links.setdefault(cid, []).append(("connector0", mi, "breadboardWire"))
        xml, nseg = BM.poly_wire(mi, pts, col[net], (cid, MI["U2"], "breadboard"),
                                 (end_hole, B1.BOARD_MI, "breadboardbreadboard"))
        wires.append(xml)
        plug(end_hole, "connector1", mi + nseg - 1, "breadboardWire")
        mi += nseg

    # ── 孔 → 孔 折线（GND/5V 进上轨；屏 VCC；CHAIN_DATA）───────────────────────────
    for net, start_hole, bends, end_hole in BENT_H2H:
        pts = [hole_xy(start_hole)] + list(bends) + [hole_xy(end_hole)]
        xml, nseg = BM.poly_wire(mi, pts, col[net],
                                 (start_hole, B1.BOARD_MI, "breadboardbreadboard"),
                                 (end_hole, B1.BOARD_MI, "breadboardbreadboard"))
        wires.append(xml)
        plug(start_hole, "connector0", mi, "breadboardWire")
        plug(end_hole, "connector1", mi + nseg - 1, "breadboardWire")
        mi += nseg

    # ── 屏的 6 根信号（row E 的孔 → 直上 → 45° → 横道 → 45° → 屏的同列孔）───────────
    for net, start_hole, lane, end_hole in LCD_SIG:
        hs, he = hole_xy(start_hole), hole_xy(end_hole)
        d1, d2 = LCD_SIG_D1, he[1] - lane
        if d2 < 4.0 - 1e-9 or hs[0] + d1 > he[0] - d2:
            raise SystemExit("✗ %s 的横道 y=%g 放不下（D2=%g）" % (net, lane, d2))
        pts = [hs, (hs[0], lane + d1), (hs[0] + d1, lane),
               (he[0] - d2, lane), he]
        xml, nseg = BM.poly_wire(mi, pts, col[net],
                                 (start_hole, B1.BOARD_MI, "breadboardbreadboard"),
                                 (end_hole, B1.BOARD_MI, "breadboardbreadboard"))
        wires.append(xml)
        plug(start_hole, "connector0", mi, "breadboardWire")
        plug(end_hole, "connector1", mi + nseg - 1, "breadboardWire")
        mi += nseg

    # ── U2：nanoCH32V203（上排 20 只脚插孔 ＋ 下排 2 根杜邦线）────────────────────
    nano_conns = []
    for i, cid in enumerate(NANO_TOP):
        hole = "pin%dC" % (i + NANO_COL0)
        ax, ay = anc_nano[cid]
        got = (nx + ax, ny + ay)
        want = hole_xy(hole)
        if abs(got[0] - want[0]) > 0.6 or abs(got[1] - want[1]) > 0.6:
            raise SystemExit("✗ U2.%s 落不到 %s（算得 %s）" % (cid, hole, got))
        nano_conns.append((cid, hole))
        plug(hole, cid, MI["U2"], "breadboard")
    parts.append(BM.lib_part("CH32V203C8T6", "U2", MI["U2"], NANO_XY,
                             nano_conns + [(cid, None, nano_links[cid])
                                           for cid in nano_links]))

    # ── 组装 .fz ───────────────────────────────────────────────────────────────
    head = text[:text.index("<instances>") + len("<instances>")]
    head = re.sub(r"\s*<boards>.*?</boards>", "", head, flags=re.S)
    body = (head + "\n" + B1.board_block(peers) + "".join(parts) + "".join(wires)
            + "\n    </instances>\n</module>\n")

    keep = ()                                   # ★ 2026-12-25：U1 换 006 ⇒ 115 里那份 003 件文件不再拷
    embed = ("CH32V006F8P7", "CH32V203C8T6", "PinHeader-1x2", "SH-1.0-3P-V")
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
    print("   U2 上排 %d 只脚插 %s…%s" % (len(NANO_TOP), "pin%dC" % NANO_COL0,
                                        "pin%dC" % (len(NANO_TOP) + NANO_COL0 - 1)))
    for net, cid, lane, bends, end_hole in NANO_BENT:
        print("   %-10s U2.%s →（y=%g 横道）→ %s" % (net, cid, lane, end_hole))
    for net, start_hole, lane, end_hole in LCD_SIG:
        print("   %-10s %s →（横道 y=%g，45° 拐）→ %s" % (net, start_hole, lane, end_hole))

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
    # ★ 子进程也得带 `-X utf8`：这里的本机代码页是 936，`bb_legend3` 往管道里吐中文会被压成 GBK
    #   ⇒ 本进程按 utf-8 解就炸 ✗（`res.stderr` 变 None ⇒ 连报错信息都拿不到 ✓）
    cmd = [sys.executable, "-X", "utf8", "-W", "ignore", str(TOOLS / "bb_legend3.py"),
           str(BUILD), str(OUT)] + LEGEND_ARGS + \
          [tmpl, "--nets=%s" % (HERE / "pixel_main_nets.py")]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                         errors="replace")
    print("图例:", (res.stdout or "").strip().splitlines()[-1] if res.stdout
          else (res.stderr or "").strip())
    B1.add_notes(OUT, NOTES, y0=322.0)      # UA/UB 两根绕屏底走 y=300/307 ⇒ 脚注从 322 起（别压线）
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
