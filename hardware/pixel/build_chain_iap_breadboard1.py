# -*- coding: utf-8 -*-
r"""**「链上 IAP」台架的面包板图**（三张 —— 只差 DIO 那根弯线 ✓ 用户 2026-12-16 定）
（2 颗 CH32V003F4U6 ＋ 100 Ω ＋ 10 kΩ ＋ 1 颗 WS2812B-1010 ＋ WCH-LinkE 竖插）

| 版本 (`key`) | 产物 | DIO（col 43）插哪 | 什么时候用 |
|---|---|---|---|
| `node`（默认）| `pixel-chain-iap-breadboard1.fzz` | 节点 `(21,B)` | 烧 **chain-node.hex**（节点 U1）|
| `master` | `pixel-chain-iap-breadboard1_flash-master.fzz` | 主控 `(6,A)` | 烧 **chain-master.hex**（主控 U2）|
| `run` | `pixel-chain-iap-breadboard1_run.fzz` | 拔掉（空着）| 两块都刷完了、看灯跑 |
| `la` | `pixel-chain-iap-breadboard1_la.fzz` | 拔掉（空着）| 运行版 ＋ `nanoDLA-V`（col 50…54）：**CH0 → 节点 PC1**、**CH2 → 节点 PD2**（判帧/转发 ✓）|

用法: `py -3.13 -X utf8 build_chain_iap_breadboard1.py`（**三个版本全出** ✓）
      `py -3.13 -X utf8 build_chain_iap_breadboard1.py master`（只出那一个 ✓）
      ⇒ 之后照着渲预览 / 跑闸门（`CHAIN_IAP_VARIANT` 要跟草图对得上 ✓）：
         `render_bb.py <fzz> <fzz 同名>_preview.png`（同时出 `.svg` ✓）
         `$env:CHAIN_IAP_VARIANT="master"` → `bb_probe.py` / `bb_precheck.py <fzz> --nets=…/pixel_iap_nets.py`

要回答的事（[`bus-protocol.md`](bus-protocol.md) §9.8 ✓）：把两颗 pixel 的 MCU 接起来，
能不能「发镜像 → 收 → 写 Flash → 跳过去跑」⇒ 固件与判据在
[`firmware/chain-iap/README.md`](firmware/chain-iap/README.md)。

★ 为什么从 `115` 出发（而不是手搓一个 .fz）✗✓：
  `115` 里**已经嵌着**这张图要用的全部元件（`CH32V003F4U6` QFN20 转接板、`R0603` 5 环电阻、
  `WS2812B-1010`），连**板位偏移**都实测过 ✓ ⇒ 只做三件事：
  1. 留 `Breadboard1` + 两颗 MCU + 两只电阻 + 一颗灯；其余件一律不抄 ✗
  2. 元件**只平移列号**（列距 9 单位 ✓、`<transform>` 一字不动 ✓）⇒ 脚位仍落在孔上 ✓
     （`render_bb` 的「脚位自检」逐脚量 Δ 会当场说话 ✓）
  3. 面包板挪到**基准板位** `(-4.6484, 0)` ⇒ 孔坐标就是 `(9*列, ROW_Y[行])` ✓（`bb_compare` 那套）

★★ `LINK1` 用的是库件 **`WCH-LinkE-V`（竖插版）**（2026-12-16 换 ✓）：
  实物是 2×5 **卧式**排针、两排针在板厚方向上下叠着 ⇒ 插进面包板时板子**竖着**：一排 5 根进孔、
  另一排（2.54 mm 外）落进**中缝**（那里没有孔）= 用户说的「一半插入」✓。
  丝印面朝自己、USB 朝上 ⇒ **落孔那排左→右 = `5V0 3V3 GND DIO CLK`**（用户 2026-12-16 实测 ✓）
  ⇒ `connector9`(5V0) 落 **col 40**、`8`(3V3) col 41、`7`(GND) col 42、`6`(DIO) col 43、`5`(CLK) col 44，
  一律在 **row F**；中缝那排（`RST 3V3 GND TX RX`）落在 `y = 90`（中缝、无孔、不接线 ✓）。
  ★ 旧件 `WCH-LinkE`（平躺）是**反的**（`CLK` 在最左）⇒ 用户照图插就插反了 ✗。

★★ 孔位规矩（照 SYB-118 / breadboard2 ✓；也是 `firmware/chain-iap/README.md` §2.1 的同一套）：
  · 行 `J…F` = 上半个（5 孔一条）、`E…A` = 下半个；**上轨 `Z`=GND / `Y`=+5V**、下轨 `X`=GND / `W`=+5V
  · 转接板跨 `row G … row C`（本体 20.3×27.9 mm）⇒ **它会盖住 G/F/E/D/C 这几行的孔** ✗
    ⇒ 能插线的只有露出来的：上半条 `J / I / H`、下半条 `B / A` ✓（本图只用 `J / I` 和 `B / A` ✓）
  · 一条 5 孔铜片只能属于**一张网** ✓ ⇒ 每根跳线两端都必须落在**不同**的 5 孔条上 ✓
  · 电源轨的孔是**每 4 列一组、隔列空**（`3…7 / 9…13 / 15…19 / 21…25 / 27…31 …`）⇒
    `col 8` **没有轨孔** ✗（主控 VSS 的跳线因此落到 `pin9Z` ✓）
  · `X` 轨与 `Z` 轨是**两条各不相连的 bus** ✗（要自己并一根 ✓）；`Y` 与 `W` 同理
"""
import copy
import os
import re
import subprocess
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "pixel-breadboard115.fzz"
# ★ 产物路径 / 中间件 / `.fz` 名都按版本给（见 `VARIANTS` ✓；中间件在 `_work/`，不入库 ✓）
TOOLS = Path(os.environ.get("FRITZING_TOOLS", r"F:\git\fritzing-parts-langhua\tools"))
LEGEND_ARGS = ["590", "12", "12", "19", "-3"]        # ★ 与 pixel 那套同参数 ✓（见 README §五十六）

BOARD_MI = "5785"
# ★ 2026-12-18：板子件的 moduleId / fzp 路径改成变量 —— SYB-170 迷你板那张图
#   （build_tnode_bb.py）要换成 "Breadboard-SYB170-ModuleID" + 用户目录里的 SYB-170.fzp；
#   830 那套图的默认值不变 ✓。
BOARD_MODULE_ID = "Breadboard-RSR03MB102-ModuleID"
CANON_BOARD_XY = (-4.6484, 0.0)          # bb_compare.CANON_BOARD ✓ ⇒ 孔坐标 = (9*列, ROW_Y[行])
ROW_Y = {"Z": 9.0, "Y": 18.0, "J": 45.0, "I": 54.0, "H": 63.0, "G": 72.0, "F": 81.0,
         "E": 108.0, "D": 117.0, "C": 126.0, "B": 135.0, "A": 144.0, "X": 171.0, "W": 180.0}

# ── 布置（列号）────────────────────────────────────────────────────────────────
# 转接板 pin p（1..10）在 row G、从右往左；pin p（11..20）在 row C、从左往右 ✓（= 115 里 U1 的朝向 ✓）
U2_COL0 = 2      # 主控 A：col 2..11   （= 115 的 U1 左移 19 列 ✓）
U1_COL0 = 17     # 节点 B：col 17..26  （= 左移 4 列 ✓）
LED_COL0 = 29    # 灯：col 29/31（跨中缝 row E/F）  （= 115 的 LED2 左移 9 列 ✓）
LINK_COL0 = 40   # WCH-LinkE-V：落孔那 5 只脚（5V0…CLK 左→右）落 row F 的 col 40..44

# 电阻（400 mil 件 = 4 列，两只脚必须隔 4 列 ✓）
#   ★ 都只能走 **row A / row B**：转接板本体 10.5 列 × 7 行（col 1..11.5 / row G..C）
#     ⇒ `col 11` 的 `row E/C/D` **都在 U2 的身子底下** ✗（`bb_precheck` ⑨ 抓过：U2 × R10k 叠 1.55×2.40 mm）
R100_HOLES = ("pin7A", "pin11A")         # 左腿 = A.PD2 那条、右腿 = DATA_B 那条
# ★★ 2026-12-19 用户：「run 版 Wire90021107 **11C 接了两根线**，检查漏了」
#   —— 原来 R10k 的左腿在 `11B` ⇒ `col 11` 那条 A–E 铜片只剩 11A(R100)、11B(R10k)、11C(U2 的 PD6 脚)
#      ＋ 11D/11E 在 U2 本体底下 ⇒ **没有空孔**给 DATA_B 那根线 ✗ ⇒ 之前只能"夹在 U2 的 pin 上" ✗
#   ⇒ 把 **R10k 挪到 PC1 那条（col 19 上半条）**：腿 `19I`(DATA_B) ↔ `15I`(5V)
#      ⇒ `11B` 空出来给导线 ✓（导线插孔、不再夹 pin ✓）
R10K_HOLES = ("pin15I", "pin19I")        # 左腿(connector0) = 5V 那条、右腿(connector1) = DATA_B 那条（col 19 上半条 ✓）
#   ⚠ 电阻的 `connector1` 必须落在 `connector0` **右边 4 列**（`resistor_block` 没有镜像 ✗）
#     ⇒ 两个脚的编号跟原来**对调**了（`R10k.connector0` 现在在 5V、`connector1` 在 `DATA_B`）
#     ⇒ `pixel_iap_nets.py` 里 `R10k` 那两处也跟着对调 ✓（电阻本身是对称的，电气一样 ✓）

# 跳线：(网, 起孔, 止孔) —— 颜色按网取
WIRES = [
    ("5V",       "pin6J",  "pin6Y"),     # 主控 VDD → Y 轨（col 6 有轨孔 ✓）
    # ★ 2026-12-19：`GND pin8I→pin9Z`（原来是斜线）挪到 `BASE_BENT` 里改折线 ✓
    ("5V",       "pin21J", "pin21Y"),    # 节点 VDD → Y 轨
    ("GND",      "pin23J", "pin23Z"),    # 节点 VSS → Z 轨
    ("5V",       "pin15J", "pin15Y"),    # 10 kΩ 上拉（腿在 15I 那条）→ Y 轨（col 15 上半条 ✓）
    # ★ 2026-12-19：`LED_DIN pin19A→pin31A`（沿 row A 直连会盖住 29A）挪到 `BASE_BENT` ✓
    ("5V",       "pin31J", "pin31Y"),    # 灯 VDD（上半条）→ Y 轨
    # ★★ 2026-12-19 用户手改（`_la_byHand.fzz`）：「底部底线只连了一根线，而耗费了一根顶部底部地线的
    #   连接线，总体不合算了，所以改为直连顶部底线」⇒ **下轨整条不用了**：
    #     · 删掉 `("GND", "pin29A", "pin29X")`（灯 GND → X 下轨）
    #     · 删掉 `("GND", "pin60X", "pin60Z")`（下轨并上轨 —— 就是那根"耗费"掉的线）
    #     · 灯 GND 改成**直接上 Z 轨**：见 `BASE_BENT` 的 `pin28Z → pin29D` ✓
    ("GND",      "pin42J", "pin42Z"),    # LinkE 的 GND（connector7 = (42,F) 那条）→ Z 轨 ✓
    ("5V",       "pin40J", "pin40Y"),    # ★ **本图的 5 V 从这来**：LinkE 的 5V0（connector9）= USB 直通 5 V
    #   （`data-acquisition.md` §… ＋ `README.md` §六十六：台面单板就这么供；接了外部 5 V 就要把它拔掉 ✗）
    #   ★ 5V0 在 col 40（竖插版左数第一根 ✓）⇒ col 40 有轨孔（39…43 一组）✓
]
# ★ `DATA_B` 那根（`R100` 右腿那条 `11A` ↔ 节点 `PC1` 那条 `col 19` 上半条）——
#   **按版本各一份**（2026-12-19 `bb_autoroute.py` 算的）：
#     · 止孔用 `19H` 不用 `19J`（用户：「19H 比 19J 更优吧？」✓ 同一条上半条、离得更近）
#     · 只有 `la` 版得用 `19J` —— 它那条 CH0 长线（`54I→19H`）已经占着 `19H` ✓
#     · 起点 `11B`（`R10k` 挪走之后空出来的孔 ✓ 不再夹在 `11C` 的 pin 上 ✗）
#   ★★ 2026-12-19 用户：「应该先布线 11B-19H，然后 6A-43H 自然会换个走法」⇒ **顺序布线**
#     （`bb_autoroute.py` 新增 `solve_seq` / `--seq` / `--plan`，`--check` 也按顺序算 ✓）：
#     短的先布 ⇒ `DATA_B`（144 长）先拿 row B → `x=135` 上行 → row H 进 `19H` ✓（= `node`/`run`/`relay`
#     早就在用的那条 ✓ 五版统一了）；`SWIO_A`（423 长）后布 ⇒ 它**自己**让开（见 `BENT_MASTER` ✓）
DATAB_BENT = {
    "node":   [("DATA_B", "pin11B", [(135.0, 135.0), (135.0, 63.0)], "pin19H")],
    "master": [("DATA_B", "pin11B", [(135.0, 135.0), (135.0, 63.0)], "pin19H")],
    "run":    [("DATA_B", "pin11B", [(135.0, 135.0), (135.0, 63.0)], "pin19H")],
    #   ★ 2026-12-19 用户手改（`_la_byHand.fzz`）：「**11B-19H 肯定更优**」⇒ `la` 也改成 19H ✓
    #     （`CH0` 让到 `19J` —— 见 `BENT_LA` ✓）
    "la":     [("DATA_B", "pin11B", [(135.0, 135.0), (135.0, 63.0)], "pin19H")],
    "relay":  [("DATA_B", "pin11B", [(135.0, 135.0), (135.0, 63.0)], "pin19H")],
}

# 走「拐弯」的跳线（**一根线**，拐点不在孔上 ✓ 物理上就是一条弯过的跳线 ✓）
#   (网, 起孔, [拐点 (x,y)…], 止孔)
# ★★ 2026-12-19 用户「优化」：原来那几根是**斜线**（`bb_compare` 的「斜线段」）或**压孔**的直线，
#   改成正交折线 —— 走孔行/列之间的缝（缝里没有孔 ✓）`LED_DIN` 见下面 `LED_BENT` ✓
BASE_BENT = [
    # 主控 VSS → Z 轨：col 8 没有轨孔（每 6 列一组跳过 8）⇒ 竖着上到顶、再 **45° 斜一格** 进 (7,Z)
    #   ★ 2026-12-19 用户手改（`_la_byHand.fzz`）：「有时候人眼看，使用 **45° 斜线**更清晰明确，
    #     短直线不容易看清」⇒ 那个"贴着轨的 9 单位小 L 弯"换成 45° 斜线 ✓（模型也算它更便宜：
    #     44.7 < 51 ✓ 见 `bb_autoroute.py` 的 `DIAG`）
    ("GND", "pin8J", [(72.0, 18.0)], "pin7Z"),
    # ★★ 2026-12-19 用户手改：灯 GND **直连上轨 Z**（原来 `29A→29X` 走下轨 ＋ 一根 `60X→60Z`
    #   把下轨并到上轨 = 2 根线，而下轨只服务这一根 ⇒ 不划算 ✗）
    #   `28Z`（上轨）→ 沿 col 28 下行 → `y=117`（row D）往东 → `29D`（跟 `29E` 同一条下半条 ✓）
    ("GND", "pin28Z", [(252.0, 117.0)], "pin29D"),
]
# ★★ `LED_DIN`（节点 `PC6` → 灯的 `DI`）**每个版本各一份**（2026-12-19 — `bb_autoroute.py` 算的）——
#   因为它得躲开"那个版本里占了 row B / row A 的东西" ✗，五张图的答案不一样 ✓：
#     · `node`  ：21B 被 SWIO 弯线占着 ⇒ 走 **row B 与 row A 之间那道缝（y=139.5）**，落 `31A`
#     · `master`/`run`：row B 从 19 到 31 一根空 ⇒ **19B→31B 一根直线**（0 拐弯、0 交叉 ✓）
#     · `la`    ：22B 被 RELAY 占着、且 RELAY 那根横在 y=138 ⇒ 沿 row A 到 `x=256.5`（col 28/29 之间）
#                 小拐上去 → row B 往东进 `31B`（躲开 29A ✓）
#     · `relay` ：★ 2026-12-19 顺序布线重算 ⇒ 走 `y=139.5` 那道缝落 **`31A`**（跟 `node` 一样 ✓）
#                 —— `26B` 是 `DATA_C` 的起孔（col 26 那条唯一空孔 ✓ `--plan` 预留着）⇒ row B 不能压它 ✗
LED_BENT = {
    #   ★★ 2026-12-19 用户手改：灯 GND 挪到 `29D`（不再占 `29A`）⇒ **row A 整条通了** ⇒
    #     `LED_DIN` 五版统一成 **`19A → 31A` 一根直线**（0 拐弯 ✓ 原来 `node`/`relay` 得绕 y=139.5、
    #     `la` 得绕 x=256.5，都是因为 29A 那颗孔 ✗）
    "node":   [("LED_DIN", "pin19A", [], "pin31A")],
    "master": [("LED_DIN", "pin19A", [], "pin31A")],
    "run":    [("LED_DIN", "pin19A", [], "pin31A")],
    "la":     [("LED_DIN", "pin19A", [], "pin31A")],
    #   ⚠ `relay` 版**不能**沿 row A 走：`R100b` 的两条腿就在 `22A`/`26A` ✗（`bb_compare` 报「遮挡接线孔」）
    #   ★★ 2026-12-19 用户手改（`_relay_byHand.fzz`）：「这个图的面包板是 2.54mm 的，元件不算多，
    #     不用密集排列 ⇒ 我改了绿线的走法，**浪费一些线长，换取了视觉上的美观，线距大了，视觉舒服了**」
    #     ⇒ 不走 `y=139.5` 那道缝（贴着 `DATA_C`），改**往下让开**：`19A` →（**45° 斜到 `y=153`**）→
    #     沿 `y=153` 往东 →（**45° 斜回 `31A`**）✓（离 row B 上那根 `DATA_C` 足足 18 单位 ✓）
    "relay":  [("LED_DIN", "pin19A", [(180.0, 153.0), (270.0, 153.0)], "pin31A")],
}
#   ★★ 2026-12-19 用户：「为什么从 6B 开始，而不是从 6A 开始？为什么先要向左半个孔距，
#     而不是直接向下？你有路径优化模型能把这类幼稚问题解决吗？」 ⇒ **模型来了**：
#     库仓 `tools/bb_autoroute.py`（同一条铜片上的**等价孔一起搜** ＋ 正交栅格 A\*，
#     代价 = 长度 ＋ 拐弯 10 ＋ 交叉 40 ＋ 贴边 3）。下面这两根就是它算出来的第 1 名 ✓
#     （起孔也从 43J 变成 **43H** —— 同一条 F…J 铜片 ✓ 省掉出线那个 4.5 单位的小折 ✓）
#   ★ LinkE 的 DIO（connector6 = (43,F) 那条）→ 节点 U1 的 PD1 那条（同铜片任一颗孔 ✓）：
#     ★★ 2026-12-19 顺序布线重算（`--plan`）：**43I →（沿 row I 往西）→ x=292.5 下行 → 沿 row B 平着进 21B**
#     （拐 2 次、长 279、0 交叉 ✓）
BENT_NODE = [
    ("SWIO_B", "pin43I", [(292.5, 54.0), (292.5, 135.0)], "pin21B"),
]
#   ★ 烧主控那版（★★ 2026-12-19 顺序布线重算 —— 用户：「应该先布 11B-19H，然后 6A-43H 自然会换个走法」）：
#     `DATA_B` 先占了 row H（135…171）＋ x=135 那条竖线 ⇒ 这条路**自己让开**，改走**底带 `y=157.5`**：
#     **43I →（沿 row I 往西）→ x=337.5 下行 → 底带 y=157.5 往西 → 顺 col 6 上行 → 进 6A**
#     拐 3 次、长 450、0 交叉 ✓
#     ★ 底带这条缝**现在才空着**：下轨那两根线（`29A→29X` / `60X→60Z`）一删，`y=157.5` 上什么都没有 ✓
BENT_MASTER = [
    ("SWIO_A", "pin43I",
     [(337.5, 54.0), (337.5, 157.5), (54.0, 157.5)], "pin6A"),
]
#   ★ **逻辑分析仪版**（`la` = 运行版 ＋ nanoDLA-V 夹两路 ✓ 2026-12-16 23:47 用户要图）：
#     LA 落孔排 col 50…54（左→右 GND CH6 CH4 CH2 CH0）⇒ 只用**落孔排上**的 CH0（col 54）、
#     CH2（col 53）（中缝排那几只没孔 ✗ 图里接不出来）
#     · CH0 → 节点 `PC1` 那条：走 row J/I 那道缝（y=49.5）往西 → col18/19 之间（x=166.5）
#       下行 → 进 `(19,I)`（`(19,G)` 是 PC1 的针、`(19,J)` 被 DATA_B 占着 ✓）
#     · CH2 → 节点 `PD2` 那条：原走**上面**那道缝（y=36）往西 → col16/17 之间（x=148.5）下行
#       ⇒ ✗ 两个毛病（2026-12-19 改）① y=36 跟 7 根接轨竖线交叉 ② `x=148.5` 落在 **U1 本体**
#       （x 144…238.5）里、压着 PCB ✗ ⇒ 现在走 **y=49.5 那道缝**往西 → **U1 右边外侧 x=240**
#       下行（离本体 1.5、离 col 27 的孔 3 ⇒ 都不碰 ✓）→ row B 那条缝（y=138）往西 → `(22,B)` ✓
BENT_LA = [
    #   ★★ 2026-12-19 用户手改（`_la_byHand.fzz`）：`DATA_B` 也改成 **11B→19H**（见 `DATAB_BENT`）⇒
    #     `CH0` 这条（跟 `DATA_B` 同一条 PC1 铜片 ✓）让到 **`19J`**，并且**末段用 45° 斜线切进去**：
    #     `54I` →（沿 row I 往西到 `x=180`）→ **45° 斜线** → `19J` ✓
    #   ★★ 2026-12-19 晚（用户对 relay 说的那条同理）：「**两端那个小直线的走法，也是错的**」——
    #     这里原来两头各有一个 45° 小斜脚（`54I → y=49.5` 和 `y=49.5 → 19J`）⇒ 去掉：
    #     直接**沿 row I** 走（`y=54` 那条本来就是一条 5 孔铜片所在的孔行 ✓），只在末段斜一脚进 `19J` ✓
    #     （斜线的好处：`19I` 是 `R10k` 的腿 ✗、`19H` 是 `DATA_B` ✗ ⇒ 直着走只会撞孔；
    #      45° 那一步正好从 `(180,54)` 斜到 `(171,45)` —— 用户：「人眼看 45° 更清晰明确」✓）
    ("DATA_B", "pin54I", [(180.0, 54.0)], "pin19J"),
    # ★★ 2026-12-19 用户手改（`_la_byHand.fzz`）：`53H →（沿 row H 往西）→ x=342 下行到 row B →
    #     沿 row B 平着进 22B`（拐 2 ✓ 少一个拐弯；起孔 `53H` —— `53I` 那条被 `CH0` 的 row I 占着 ✗）
    ("RELAY", "pin53H",
     [(342.0, 63.0), (342.0, 135.0)], "pin22B"),
    # ★ 2026-12-19 用户手改（同 `8J→7Z`）：LA 的 GND（`50J` → Z 轨）也改 **45° 斜线**落 `49Z`
    #   （col 50 没有轨孔：每 6 列一组 45…49 / 51…55 ⇒ 得横一格才够到轨孔）
    ("GND", "pin50J", [(450.0, 18.0)], "pin49Z"),
]
LA_WIRES = []                                # （GND 那根已挪进 BENT_LA 改折线 ✓）
NOTES_Y_LA = 345.0               # LA 的本体 ＋ USB 头伸到 y≈318 ⇒ 脚注从 345 起

# ── 三颗接力版（`relay` ✓ 2026-12-17 加）────────────────────────────────────────
#   主控 `U2`(2…11) → `U1`(17…26) → **`U3`(47…56)**；LA 那 5 列不用（右边给 U3 ✓）
#   ★ `U3_COL0 = 47` 不是 45：`LINK1` 本体 19.5 mm（col 38.2…45.8）⇒ 45 会压上 0.9 mm ✗
#     （`bb_precheck` ⑨ 报过「U3 × LINK1 叠了 3.17 × 17.78 mm」⇒ 往右挪 2 列 ✓）
#   U3 脚位（同 U1 那套换算）：`VDD`(pin6)=col 51 上半 ｜ `VSS`(pin4)=col 53 上半
#      ｜ `PC1`(pin8)=col 49 上半 ｜ `PC6`(pin13)=col 49 下半 ｜ `PD1`(pin15)=col 51 下半 → `(51,B)`
#      ｜ `PD2`(pin16)=col 52 下半（空着）
U3_COL0 = 47
LED2_COL0 = 57                 # LED2 占 col 57/59（57/59 都有轨孔 ✓：57…61 那组）
#   · `R100b`：节点1 的 `PD2`（col 22 下半）串到 `DATA_C`（col 26 下半）—— 与 `R100` 同款 400 mil
#   · `R10kb`：`DATA_C` 上拉到 5V —— 现在在 `45I`(5V) ↔ `49I`(DATA_C)，`(45,J)`→`(45,Y)` 就是它的 5V
R100B_HOLES = ("pin22A", "pin26A")
# ★★ 2026-12-19 同 `R10k` 那笔：`R10kb` 原来在 `26B`↔`30B` ⇒ `col 26` 那条 A–E 铜片没有空孔给
#   `DATA_C`（26A=R100b、26B=R10kb、26C=U1 的 PD6 脚、D/E 在 U1 本体底下）✗
#   ⇒ 挪到 **U3 那边**：`49I`(DATA_C = U3 的 PC1 上半条 ✓) ↔ `45I`(5V，col 45 上半条 ✓)
R10KB_HOLES = ("pin45I", "pin49I")     # 同 `R10k`：`connector0` 在 5V（col 45）、`connector1` 在 `DATA_C`（col 49）
RELAY_WIRES = [
    #   ⚠ 别在 `R10kb` 两条腿之间再拉一根 `DATA_C` 线 —— 电阻本身就是那两点之间的连接 ✗（会短掉它）
    ("5V",       "pin45J", "pin45Y"),    # R10kb 右腿那条 → Y 轨（col 45 有轨孔：45…49 那组 ✓）
    ("5V",       "pin51J", "pin51Y"),    # U3 VDD → Y 轨（col 51 在 51…55 那组 ✓）
    ("GND",      "pin53J", "pin53Z"),    # U3 VSS → Z 轨
    ("LED_DIN2", "pin49A", "pin59A"),    # U3 PC6(col 49 下半) → LED2 DI(col 59 下半) ★ 改走 row A 直线
    ("5V",       "pin59J", "pin59Y"),    # LED2 VDD → Y 轨
    #   ★ 2026-12-19 同 `LED1`（用户手改）：LED2 的 GND **不再走 X 下轨**（下轨整条不用了 ✓）——
    #     改成 `RELAY_BENT` 里的 `pin60Z → pin57D`（上 Z 轨直下 ✓）
]
#   `DATA_C` 那根长跳线：`26B`（col 26 那条 A–E，腾出来的孔 ✓）→ … → `49J`（= U3 的 PC1 那条上半 ✓）
#   ★ 2026-12-19 起**不再夹在 pin 上**（`26C` 是 U1 的脚 ✗）—— 起止都是孔 ✓
RELAY_BENT = [
    # ★★ 2026-12-19 用户手改（`_relay_byHand.fzz`）：
    #   ①「因为绿线改了，所以橙线也改了」②「**之前橙线两端那个小直线的走法，也是错的**」
    #   ⇒ 改成：**26B →（沿 row B 往东到 `x=324`）→ 45° 上到 `(333,126)` → 沿 col 37 上行 → 45° 到
    #     `(342,63)` → 沿 row H 往东 → `49H`**
    #   · 两头**都不再有小斜脚**：起点沿 row B 平着出、终点沿 row H 平着进 ✓
    #   · 45° 那两个斜角只在**中间**（横↔竖 的换向处）✓ → 看着像一根"折过一次角"的线 ✓
    ("DATA_C", "pin26B",
     [(324.0, 135.0), (333.0, 126.0), (333.0, 72.0), (342.0, 63.0)], "pin49H"),
    # LED2 GND：`60Z`（上轨）→ 沿 col 60 下行 → `y=117`（row D）往西 → `57D`
    #   （col 57/59 那两颗是 LED2 的针、col 58 在它本体里 ✗ ⇒ 竖线只能走 col 60 ✓）
    ("GND", "pin60Z", [(540.0, 117.0)], "pin57D"),
]


# ── 三个版本（同一张图，只差 DIO 那根弯线 ✓ 用户 2026-12-16 定：「烧主控版 + 运行版」都要）──
#   判据跟着版本走（`pixel_iap_nets.py` 读环境变量 `CHAIN_IAP_VARIANT` ✓）
VARIANTS = [
    dict(key="node", fzz="pixel-chain-iap-breadboard1.fzz",
         fz="pixel-chain-iap-breadboard1.fz", bent=BENT_NODE, notes="node"),
    dict(key="master", fzz="pixel-chain-iap-breadboard1_flash-master.fzz",
         fz="pixel-chain-iap-breadboard1_flash-master.fz", bent=BENT_MASTER, notes="master"),
    dict(key="run", fzz="pixel-chain-iap-breadboard1_run.fzz",
         fz="pixel-chain-iap-breadboard1_run.fz", bent=[], notes="run"),
    # 运行版 ＋ 逻辑分析仪（nanoDLA-V）：夹 PC1（CH0）＋ PD2（CH2）看卡在哪一步 ✓
    dict(key="la", fzz="pixel-chain-iap-breadboard1_la.fzz",
         fz="pixel-chain-iap-breadboard1_la.fz", bent=BENT_LA, notes="la",
         wires=LA_WIRES, dla=True, notes_y=NOTES_Y_LA),
    # ★ 三颗接力（2026-12-17 加 ✓）：多一颗 U3 ＋ R100b/R10kb ＋ LED2 ⇒ 验"转发后再收"
    dict(key="relay", fzz="pixel-chain-iap-breadboard1_relay.fzz",
         fz="pixel-chain-iap-breadboard1_relay.fz", bent=RELAY_BENT, notes="relay",
         wires=RELAY_WIRES, relay=True),
]


MI = {"U2": 90021001, "U1": 90021002, "R100": 90021003, "R10k": 90021004,
      "LED1": 90021005, "LINK1": 90021006, "LA1": 90021007,
      # ★ 三颗接力版（`relay` ✓ 2026-12-17 加）：第 3 颗 ＋ 它自己的 R100b/R10kb ＋ 灯
      "U3": 90021008, "R100b": 90021009, "R10kb": 90021010, "LED2": 90021011}
MI_WIRE0 = 90021101

# 脚注（写在板子下面 ✓）：供电 ＋ 怎么烧 ＋ 另加主控怎么接 —— **三个版本各一份** ✓
_N_HEAD = "供电 / 烧录（WCH-LinkE 竖插：落孔那排 40…44 = 5V0 3V3 GND DIO CLK；一次只能烧一颗）："
_N_SUPPLY = ("① 供电：LinkE 的 5V0（col 40）→ Y 轨 (40,J)→(40,Y) = USB 直通 5 V，500 mA 以内够用；"
             "GND（col 42）→ Z 轨 (42,J)→(42,Z)")
_N_POWER = "注意：若另外接了外部 5 V，把 5V0 那根拔掉（两个 5 V 源不能并联）"
_N_TAIL = [
    "以后另加/换主控（现在 = 主板 U2 nanoCH32V203 ＋ U1 CH32V003）：",
    "　 5V→Y 轨 ｜ GND→Z 轨 ｜ 发帧脚→(7,B)（DATA_A 那条，经 R100 到节点 PC1）",
    "　 建议开漏：已有 10 kΩ 上拉到 5 V；3.3 V 推挽时高电平只 ~3.7 V，离 VIH(3.5 V) 太近",
]
NOTES = {
    # 烧节点（默认；= 这张图一直以来的样子 ✓）
    "node": [
        _N_HEAD, _N_SUPPLY,
        "② 烧节点 U1：DIO（col 43）插 (21,B) —— 图上就是这么接的　③ 烧主控 U2：把 DIO 改插 (6,A)",
        "④ 3V3 / CLK / RST 都不用；" + _N_POWER,
    ] + _N_TAIL,
    # 烧主控（2026-12-16 加 ✓：两块都刷了 node 之后，要重刷一块当主控就是这一步）
    #   ⚠ 脚注里**别用 ✓ / ⇒**（`DroidSans` 里没这两个字 ⇒ 渲染成方框 ✗；老稿里就没用过 ✓）
    "master": [
        "★ 本图 = 烧主控 U2（chain-master.hex）：DIO 插 (6,A)；节点 U1 已经刷好了",
        _N_SUPPLY,
        "② 烧主控 U2：DIO（col 43）插 (6,A) —— 图上就是这么接的　③ 烧节点 U1：把 DIO 改插 (21,B)",
        "④ 烧完把 DIO 拔掉、LinkE 的 USB 拔插一次（真断电）→ 运行版图 = "
        "pixel-chain-iap-breadboard1_run.fzz",
        "⑤ 3V3 / CLK / RST 都不用；" + _N_POWER,
    ] + _N_TAIL,
    # 运行（两块都刷完了：DIO 拔掉，只留 5V0 + GND ✓）
    "run": [
        "★ 本图 = 运行：U2 = chain-master.hex、U1 = chain-node.hex → DIO 拔掉（SWIO 两根都空着）",
        _N_SUPPLY,
        "② 上电看节点 U1 的灯：暗蓝 2 s → 蓝 → 绿闪 10 次 → 橙 0.4 s → 亮绿常亮 = 成功"
        "（红 = 校验/写失败）",
        "③ 复核：把主控断电（或拔 DATA 那根），只给节点上电 → 暗蓝 2 s → 亮绿 = 固件真写进 Flash 了",
        "④ 3V3 / CLK / DIO / RST 都不接；" + _N_POWER,
    ] + _N_TAIL,
    # 逻辑分析仪版（运行版 ＋ nanoDLA-V ✓ 用户 2026-12-16 23:47 要的图）
    #   ⚠ 脚注里**不用 ** 加粗 / ✓ / ⇒**（`DroidSans` 没那些字 ⇒ 渲染成方框或原样打出来 ✗）
    "la": [
        "★ 本图 = 运行 ＋ 逻辑分析仪（nanoDLA-V 插 col 50…54，落孔排左→右 GND CH6 CH4 CH2 CH0）",
        "① CH0（col 54）→ 节点 PC1 那条 = 看节点收到的帧；CH2（col 53）→ 节点 PD2 那条 = 看转发出去的帧",
        "② 采样 2 MS/s 就够（脉宽 4/16/26 us）；存 .sr 后："
        "py -3.13 hardware\\pixel\\bench_decode.py cap.sr --proto chain --channel 0",
        "③ 期望：PC1 上 BEGIN(len=640) → 每 100 ms 一帧 DATA(page=0…9) → END(crc16=…)（约 1.2 s 一轮）",
        "④ 若 PC1 一帧都没有 → 主控没发（改夹主控 PD2 看）；若转发停在第 N 页 → 节点 hang 在那页的擦/写",
        "⑤ SWIO（DIO）空着；" + _N_POWER,
    ] + _N_TAIL,
    # ★ 三颗接力（2026-12-17 加 ✓ —— 用户要的"转发后再收"那一半）
    "relay": [
        "★ 本图 = 三颗接力：U2 主控(chain-master.hex) → U1 节点1(chain-node.hex) → U3 节点2(chain-node.hex)",
        "① U3 在 col 47…56：VDD=51→Y 轨 ｜ VSS=53→Z 轨 ｜ R100b=(22,A)-(26,A) ｜ R10kb=(45,I)-(49,I)",
        "② 接力线：U1 的 PD2(col 22 下半) → R100b → DATA_C → 长跳线到 U3 的 PC1(49,H)；10 kΩ 上拉 5V",
        "③ 两颗灯：LED1(col 29/31)=U1 的 PC6 ｜ LED2(col 57/59)=U3 的 PC6（各自报自己的进度）",
        "④ 等两块都亮绿常亮 = 两颗都写完了；断电再上电复核时也要看到两颗都是绿",
        _N_SUPPLY,
        "⑤ 烧 U3：把 LinkE 的 DIO 插 (51,B)（U3 的 SWIO 备用孔）—— 一次只能接一颗",
        "⑥ 某颗收不到帧：把 DATA_B 再并到 PC0/PC2/PC3/PC4/PC5 的孔 (20,J)(18,J)(17,J)(17,A)(18,A)",
        "　 固件开机自己换脚（白闪后闪黄次数 = 脚号+1；不闪 = 还是 PC1）",
        "⑦ 运行/复核时 DIO 拔掉；" + _N_POWER,
    ] + _N_TAIL,
}

# 导线颜色只有一个出处 ✓ = 项目数据的 `COLOR`（`bb_legend3` 读同一份 ✓）
#   ★ 每个版本各自 `reload` 一次（`COLOR` 是 import 时按 `CHAIN_IAP_VARIANT` 算的 ✓）⇒ 见 `build()`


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


def conn_block(conn_id, layer, hole, legs=None):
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


def reuse_block(src, title, mi, xy, conns):
    """照 115 的原块造一个「只有面包板视图 + 指定连接器」的实例 ✓。"""
    head, geo = rehead(src, title, mi, xy)
    return (head + "            <views>\n                " + geo + "<connectors>\n"
            + "\n".join(conns)
            + "\n                    </connectors>\n                </breadboardView>\n"
              "            </views>\n        </instance>\n")


def adapter_block(src, title, mi, col0):
    x, y = SRC_ADAPTER_XY
    dx = 9.0 * (col0 - SRC_ADAPTER_COL0)
    conns = [conn_block("connector%d" % i, "breadboard",
                        adapter_pin_hole(col0, i)) for i in range(20)]
    return reuse_block(src, title, mi, (x + dx + BOFF[0], y + BOFF[1]), conns)


def led_block(src, title, mi, col0=None):
    x, y = SRC_LED_XY
    col0 = LED_COL0 if col0 is None else col0
    # 115 的 LED2：connector0=DO@(38F) 1=GND@(38E) 2=DI@(40E) 3=VDD@(40F)
    holes = {0: "pin%dF" % col0, 1: "pin%dE" % col0,
             2: "pin%dE" % (col0 + 2), 3: "pin%dF" % (col0 + 2)}
    conns = [conn_block("connector%d" % i, "breadboard", holes[i]) for i in range(4)]
    return reuse_block(src, title, mi,
                       (x - 9.0 * (SRC_LED_COL0 - col0) + BOFF[0], y + BOFF[1]), conns)


def led_holes(col0):
    """`led_block` 插的那 4 颗孔（顺序 = connector0…3 ✓）。"""
    return ("pin%dF" % col0, "pin%dE" % col0,
            "pin%dE" % (col0 + 2), "pin%dF" % (col0 + 2))


LINKE_MODULE = "WCH-LinkE-V"
LINKE_FZP = ""            # 竖插版那件的 .fzp（`build()` 里照 115 的 path 模板算出来 ✓）
NANODLA_MODULE = "nanoDLA-V"
NANODLA_FZP = ""          # 同上（中缝竖插版 LA ✓ —— 只有 `la` 那个版本用）
NANODLA_COL0 = 50         # 落孔排落 col 50…54（row F；右→ CH0 在最右 ✓）—— LinkE 在 40…44 左边
#   ★ 为什么放 50…54：body 24 mm 宽 ≫ 和 LinkE（19.5 mm，col 40…44 中心 42）的间距要 > 21.75 mm
#     ⇒ 中心 52（col 50…54）= 25.4 mm ✓ 不叠；放 12…16 / 34…38 都会和 U2 / LinkE 的本体压上 ✗
#   ★ 它的本体连着 USB 头往下伸 ~53+14 mm ⇒ 脚注要再往下让（`NOTES_Y_LA` ✓）


def linke_block(src, title, mi):
    """`WCH-LinkE-V`（**竖插版**库件 ✓）：只写**插进孔的**那 5 只脚 = `connector5..9`
    （`9`=5V0 … `5`=CLK，**左→右** ✓）⇒ 依次落 row F 的 col 40…44 ✓。
    中缝那排（`connector0..4` = RST 3V3 GND TX RX）落在 `y=90` 的中缝里（没孔、不用接）⇒ 不写 ✓。
    ★ 这个件本来就是**竖着画的** ⇒ **不用 `<transform>`** ✓；它的 svg 里 `<g transform="translate(…)">`
      把针挪到了画布中间 ⇒ `<geometry>` 要减掉那个**盘心**（`bb_precheck.anchors` 现算 ✓
      ＝ Fritzing `calcTerminalPoint` 口径 ✓，与 `add_nanodla.py` 同一套 ✓）。"""
    conns = [conn_block("connector%d" % c, "breadboard",
                        "pin%dF" % (LINK_COL0 + (9 - c))) for c in range(5, 10)]
    hx, hy = hole_xy("pin%dF" % LINK_COL0)              # 5V0 落在 (40,F)
    sys.path.insert(0, str(TOOLS))
    import bb_precheck as BPC                                          # noqa: E402
    import part_box as pbox                                            # noqa: E402
    anc = BPC.anchors(pbox.localize_fzp(LINKE_FZP))
    if "connector9" not in anc:
        raise SystemExit("✗ 量不到 `%s` 的脚（先跑库仓 `tools\\check_deploy.py --fix` 把件装进 "
                         "Fritzing/parts/user ✓）" % LINKE_FZP)
    x, y = hx - anc["connector9"][0], hy - anc["connector9"][1]
    return (
        '        <instance moduleIdRef="%s" modelIndex="%d" path="%s">\n'
        '            <title>%s</title>\n'
        '            <views>\n'
        '                <breadboardView layer="breadboard">\n'
        '                    <geometry z="2.50446" x="%s" y="%s"/>\n'
        '                    <connectors>\n%s\n                    </connectors>\n'
        '                </breadboardView>\n'
        '            </views>\n'
        '        </instance>\n'
        % (LINKE_MODULE, mi, LINKE_FZP, title, num(x), num(y), "\n".join(conns)))


def nanodla_block(title, mi, col0=NANODLA_COL0):
    """`nanoDLA-V`（**中缝竖插版**库件 ✓ —— 只有 `la` 那个版本画）：照 `linke_block` 同一套。

    落孔排（`y=0`，**左→右**）= `GND CH6 CH4 CH2 CH0` = `connector4…0` ✓（用户实测）
    ⇒ 依次落 row F 的 `col0…col0+4`；**中缝排**（`CH1/CH3/CH5/CH7/GND`）落在中缝里
    （没孔、不声明 ✓）—— ⚠ 所以想同时抓两路就挑**落孔排上的** `CH0` ＋ `CH2` ✓"""
    conns = [conn_block("connector%d" % c, "breadboard", "pin%dF" % (col0 + (4 - c)))
             for c in range(0, 5)]
    hx, hy = hole_xy("pin%dF" % col0)                   # GND（connector4）落 (col0, F)
    sys.path.insert(0, str(TOOLS))
    import bb_precheck as BPC                                          # noqa: E402
    import part_box as pbox                                            # noqa: E402
    anc = BPC.anchors(pbox.localize_fzp(NANODLA_FZP))
    if "connector4" not in anc:
        raise SystemExit("✗ 量不到 `%s` 的脚（先跑库仓 `tools\\check_deploy.py --fix` 把件装进 "
                         "Fritzing/parts/user ✓）" % NANODLA_FZP)
    x, y = hx - anc["connector4"][0], hy - anc["connector4"][1]
    return (
        '        <instance moduleIdRef="%s" modelIndex="%d" path="%s">\n'
        '            <title>%s</title>\n'
        '            <views>\n'
        '                <breadboardView layer="breadboard">\n'
        '                    <geometry z="2.50446" x="%s" y="%s"/>\n'
        '                    <connectors>\n%s\n                    </connectors>\n'
        '                </breadboardView>\n'
        '            </views>\n'
        '        </instance>\n'
        % (NANODLA_MODULE, mi, NANODLA_FZP, title, num(x), num(y), "\n".join(conns)))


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
           conn_block("connector0", "breadboard", holes[0],
                      legs=(2.63167, 4.5405, -1.2983, 0)),
           conn_block("connector1", "breadboard", holes[1],
                      legs=(36.0026, 4.5405, 1.3307, 0))))


def wire_seg(mi, p0, p1, color, c0, c1):
    """一段导线：`c0` / `c1` = (connectorId, modelIndex, layer)。"""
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
        'layer="%s"/></connects>\n'
        '                        </connector>\n'
        '                        <connector connectorId="connector1" layer="breadboardWire">\n'
        '                            <geometry x="0" y="0"/>\n'
        '                            <connects><connect connectorId="%s" modelIndex="%s" '
        'layer="%s"/></connects>\n'
        '                        </connector>\n'
        '                    </connectors>\n'
        '                </breadboardView>\n'
        '            </views>\n'
        '        </instance>\n'
        % (mi, mi, num(p0[0]), num(p0[1]), num(p1[0] - p0[0]), num(p1[1] - p0[1]), color,
           c0[0], c0[1], c0[2], c1[0], c1[1], c1[2]))


def wire_block(mi, a, b, color):
    return wire_seg(mi, hole_xy(a), hole_xy(b), color,
                    (a, BOARD_MI, "breadboardbreadboard"),
                    (b, BOARD_MI, "breadboardbreadboard"))


def bent_wire(mi0, a, bends, b, color):
    """一根**弯过**的跳线：返回 (xml, 段数, 两端孔)。段与段之间用 wire↔wire 的 connect 串起来 ✓
    （Fritzing 就是这么存折线的 ✓ —— 115 里一堆这种链 ✓）。"""
    pts = [hole_xy(a)] + list(bends) + [hole_xy(b)]
    segs = []
    for k in range(len(pts) - 1):
        mi = mi0 + k
        c0 = (a, BOARD_MI, "breadboardbreadboard") if k == 0 else \
             ("connector1", mi0 + k - 1, "breadboardWire")
        c1 = (b, BOARD_MI, "breadboardbreadboard") if k == len(pts) - 2 else \
             ("connector0", mi0 + k + 1, "breadboardWire")
        segs.append(wire_seg(mi, pts[k], pts[k + 1], color, c0, c1))
    return "".join(segs), len(pts) - 1


def board_block(peers):
    """面包板：只写**用到的**孔（Fritzing 也是这么存的 ✓ 没连的孔不写 ✓）。"""
    out = ['        <instance moduleIdRef="%s" modelIndex="%s" '
           'path="%s">' % (BOARD_MODULE_ID, BOARD_MI, BOARD_PATH),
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


def add_notes(path, notes, y0=250.0):
    """把 `notes` 写成 `BreadboardLogoText` 文字件（模板 = 图例那批 ✓ 挂在板子下面 ✓）。"""
    sys.path.insert(0, str(TOOLS))
    import bb_legend3 as LG                                             # noqa: E402
    z = zipfile.ZipFile(path)
    name = [n for n in z.namelist() if n.endswith(".fz")][0]
    root = ET.fromstring(z.read(name))
    tmpl = next((e for e in root.iter("instance")
                 if (e.get("moduleIdRef") or "").endswith("BreadboardLogoTextModuleID")), None)
    if tmpl is None:
        raise SystemExit("✗ 找不到图例文字件当模板（先跑 `bb_legend3` ✓）")
    host = LG.child(root, "instances")
    if host is None:
        host = root
    mi = max(int(i.get("modelIndex")) for i in root.iter("instance")) + 1
    y = y0           # ★ 竖插的 LinkE 往下伸到 y≈238（42 mm 长的板）⇒ 脚注从 250 起，别让它压字 ✓
    for line in notes:
        host.append(LG.make_text(tmpl, mi, line, "#222222", 0.0, y,
                                 LG.W_CJK * len(line), LG.H_TITLE, LG.FONT_ROW))
        mi += 1
        y += 14.0
    body = b'<?xml version="1.0" encoding="utf-8"?>\n' + ET.tostring(root, encoding="utf-8")
    with zipfile.ZipFile(str(path) + ".tmp", "w", zipfile.ZIP_DEFLATED) as zo:
        for n in z.namelist():
            zo.writestr(n, body if n == name else z.read(n))
    z.close()
    os.replace(str(path) + ".tmp", path)
    print("脚注 %d 行 ✓（写在板子下面，y=%g 起 ✓ —— 避开竖插件的本体 ✓）" % (len(notes), y0))


def build(cfg):
    """出一个版本（`cfg` ⊂ `VARIANTS` ✓）：只差 DIO 那根弯线 ＋ 脚注文字 ✓。"""
    OUT = HERE / cfg["fzz"]
    FZ_NAME = cfg["fz"]
    BENT = cfg["bent"]
    notes = NOTES[cfg["notes"]]
    BUILD = HERE / "_work" / ("_build_iap_bb1_%s.fzz" % cfg["key"])
    # ★ 画线取色 / 图例都从 `pixel_iap_nets.py` 读 ⇒ 先设版本（`COLOR` 是 import 时算的 ✓）
    os.environ["CHAIN_IAP_VARIANT"] = cfg["key"]
    sys.path.insert(0, str(HERE))
    import importlib
    import pixel_iap_nets as PIN                                        # noqa: E402
    NET_COLOR = importlib.reload(PIN).COLOR
    print("── 版本 %s ⇒ %s" % (cfg["key"], OUT.name))

    z = zipfile.ZipFile(SRC)
    fz = [n for n in z.namelist() if n.endswith(".fz")][0]
    text = z.read(fz).decode("utf-8")
    blocks = src_blocks(text)

    global SRC_ADAPTER_XY, SRC_ADAPTER_COL0, SRC_LED_XY, SRC_LED_COL0
    global BOFF, RES_PATH, BOARD_PATH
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

    link_src = blocks["LINK1"]            # 只借它的 `path=` 模板（改成竖插版那件的 fzp ✓）
    global LINKE_FZP, NANODLA_FZP
    LINKE_FZP = re.sub(r"WCH-LinkE\.fzp$", LINKE_MODULE + ".fzp",
                       re.search(r'path="([^"]+)"', link_src).group(1))
    if cfg.get("dla"):
        NANODLA_FZP = re.sub(r"nanoDLA\.fzp$", NANODLA_MODULE + ".fzp",
                             re.search(r'path="([^"]+)"', blocks["LA0"]).group(1))

    RES_PATH = re.search(r'path="([^"]+)"', blocks["R5"]).group(1)
    BOARD_PATH = re.search(r'path="([^"]+)"', blocks["Breadboard1"]).group(1)

    # ── 孔 → 谁插在上面（给面包板写反向记录 ✓）──────────────────────────────
    peers = {}

    def plug(hole, cid, mi, layer):
        peers.setdefault(hole, []).append((cid, mi, layer))

    parts = []
    ADAPTERS = [("U2", U2_COL0), ("U1", U1_COL0)]
    RESISTORS = [("R100", R100_HOLES, 100), ("R10k", R10K_HOLES, 10000)]
    LEDS = [("LED1", LED_COL0)]
    if cfg.get("relay"):
        ADAPTERS.append(("U3", U3_COL0))
        RESISTORS += [("R100b", R100B_HOLES, 100), ("R10kb", R10KB_HOLES, 10000)]
        LEDS.append(("LED2", LED2_COL0))
    for ttl, col0 in ADAPTERS:
        parts.append(adapter_block(u1_src, ttl, MI[ttl], col0))
        for i in range(20):
            plug(adapter_pin_hole(col0, i), "connector%d" % i, MI[ttl], "breadboard")
    for ttl, holes, ohms in RESISTORS:
        parts.append(resistor_block(ttl, MI[ttl], holes, ohms))
        for i, h in enumerate(holes):
            plug(h, "connector%d" % i, MI[ttl], "breadboard")
    for ttl, col0 in LEDS:
        parts.append(led_block(led_src, ttl, MI[ttl], col0))
        for i, h in enumerate(led_holes(col0)):
            plug(h, "connector%d" % i, MI[ttl], "breadboard")
    parts.append(linke_block(link_src, "LINK1", MI["LINK1"]))
    for c in range(5, 10):
        plug("pin%dF" % (LINK_COL0 + (9 - c)), "connector%d" % c, MI["LINK1"], "breadboard")
    if cfg.get("dla"):
        parts.append(nanodla_block("LA1", MI["LA1"]))
        for c in range(0, 5):
            plug("pin%dF" % (NANODLA_COL0 + (4 - c)), "connector%d" % c, MI["LA1"],
                 "breadboard")

    wires = []
    wires_all = WIRES + cfg.get("wires", [])
    # ★★ 2026-12-19 用户：「`11C` 接了两根线，检查漏了」⇒ 那两处**夹在 pin 上**的写法已经删掉：
    #   `R10k` 挪到 col 19 上半条（`19I`↔`15I`）⇒ `11B` 空出来给 `DATA_B` 导线 ✓；
    #   `relay` 版同理：`R10kb` 挪到 U3 那边（`49I`↔`45I`）⇒ `26B` 空出来给 `DATA_C` ✓
    mi = MI_WIRE0
    nseg = 0
    for net, a, b in wires_all:
        wires.append(wire_block(mi, a, b, NET_COLOR[net]))
        plug(a, "connector0", mi, "breadboardWire")
        plug(b, "connector1", mi, "breadboardWire")
        mi += 1
    for net, a, bends, b in list(BENT) + LED_BENT.get(cfg["key"], []) + \
            DATAB_BENT.get(cfg["key"], []) + BASE_BENT:
        xml, n = bent_wire(mi, a, bends, b, NET_COLOR[net])
        wires.append(xml)
        plug(a, "connector0", mi, "breadboardWire")
        plug(b, "connector1", mi + n - 1, "breadboardWire")
        mi += n
        nseg += n

    # ── 文件头（照 115 抄 ✓，只删掉 PCB 图那条 <boards> ✓）────────────────────────
    head = text[:text.index("<instances>") + len("<instances>")]
    head = re.sub(r"\s*<boards>.*?</boards>", "", head, flags=re.S)
    tail = "\n    </instances>\n</module>\n"
    body = (head + "\n" + board_block(peers) + "".join(parts) + "".join(wires) + tail)

    keep = ("CH32V003F4U6", "R0603_36137a0f26fc46e91e48eb74468f61a7_1-5BandResistorModuleID",
            "WS2812B_1010_1")
    # ★ 竖插版 LinkE / nanoDLA 是**库仓的新件**（115 里嵌的是平躺那件 ✗）⇒ 从库仓嵌进这个 fzz ✓
    embed = [LINKE_MODULE] + ([NANODLA_MODULE] if cfg.get("dla") else [])
    part_files = []
    for mod in embed:
        newpart = TOOLS.parent / "svg" / mod
        files = ["part.%s.fzp" % mod,
                 "svg.breadboard.%s_breadboard.svg" % mod,
                 "svg.icon.%s_icon.svg" % mod]
        missing = [n for n in files if not (newpart / n).exists()]
        if missing:
            raise SystemExit("✗ 库仓里缺 %s ⇒ 先跑 `svg\\%s\\gen_part.py`，再跑库仓 "
                             "`tools\\check_deploy.py --fix`" % ("、".join(missing), mod))
        part_files += [(newpart / n, n) for n in files]
    BUILD.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(BUILD, "w", zipfile.ZIP_DEFLATED) as zo:
        zo.writestr(FZ_NAME, body.encode("utf-8"))
        for n in z.namelist():
            if n.endswith(".fz"):
                continue
            if any(k in n for k in keep):
                zo.writestr(n, z.read(n))
        for path_, name_ in part_files:
            zo.writestr(name_, path_.read_bytes())

    print("零件 %d 个（板子 1 + 件 %d）｜导线 %d 段（其中拐弯 %d 段）｜用到的孔 %d 颗"
          % (len(parts) + 1, len(parts), len(wires_all) + nseg, nseg, len(peers)))
    for net, a, b in wires_all:
        print("   %-8s %s → %s" % (net, a, b))
    for net, a, bends, b in BENT:
        print("   %-8s %s →（拐弯）→ %s" % (net, a, b))

    # ── 图例（`bb_legend3` ＝ 库仓工具 ✓；模板取**任一件**带 `BreadboardLogoText` 的稿 ✓）──
    legend = str(TOOLS / "bb_legend3.py")
    tmpl = None
    outs = {v["fzz"] for v in VARIANTS}          # ★ 三个版本的产物都别当模板（免得自己抄自己 ✓）
    for cand in sorted(HERE.glob("pixel-*.fzz")):
        if cand.name in outs:
            continue
        try:
            with zipfile.ZipFile(cand) as zc:
                n = [x for x in zc.namelist() if x.endswith(".fz")]
                if n and "BreadboardLogoTextModuleID" in zc.read(n[0]).decode("utf-8", "replace"):
                    tmpl = str(cand)
                    break
        except Exception:                                               # noqa: BLE001
            continue
    if not tmpl:
        raise SystemExit("✗ 找不到带 `BreadboardLogoText` 的模板稿 ✗")
    cmd = [sys.executable, "-W", "ignore", legend, str(BUILD), str(OUT)] + LEGEND_ARGS + \
          [tmpl, "--nets=%s" % (HERE / "pixel_iap_nets.py")]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                         env=dict(os.environ, CHAIN_IAP_VARIANT=cfg["key"]))
    print("图例:", res.stdout.strip().splitlines()[-1] if res.stdout else res.stderr.strip())
    add_notes(OUT, notes, y0=cfg.get("notes_y", 250.0))
    print("wrote %s" % OUT)
    return 0


def main(argv=None):
    """★ 不给参数 ⇒ **三个版本全出**（node / master / run ✓）；给 key ⇒ 只出那一个 ✓"""
    want = [a for a in (sys.argv[1:] if argv is None else argv) if not a.startswith("-")]
    todo = [v for v in VARIANTS if not want or v["key"] in want]
    if not todo:
        raise SystemExit("✗ 没有这个版本：%s（可选 %s）"
                         % ("、".join(want), " / ".join(v["key"] for v in VARIANTS)))
    for cfg in todo:
        build(cfg)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
