# -*- coding: utf-8 -*-
r"""台架（面包板）网表 = **板上网表 ＋ 台架第二轮补料**

★ 为什么要**单独一个文件** ✓（2026-11-10 ✓，用户定：面包板跟最新网表一致 ＋ 加 A/B ✓）：
  `pixel_nets.py` 是 **PCB / 原理图** 的判据（= v0.1.3 的 BOM ✓）；台架上多两件 ✓：
  - `C3` = **100 µF 电解**（Fritzing 核心件 `MediumElectrolyticCapacitorModuleID` ✓，
    `connector1` = `+` / `connector0` = `-` ✓）⇒ 储能，跨在 `5V` 与 `GND` 之间 ✓；
  - `R5` = **100 Ω** ⇒ 串进 LED 数据线（`PC6` → `LED2.DI`）✓ ⇒ 把 `LED_DIN` 拆成两段 ✓。
  混进 `pixel_nets.py` ✗ ⇒ **PCB 判据**会要求板上也有这两件 ✗（板上没有 ✓，那是 v0.1.4 的候选 ✓）。
  ⇒ 基础 12 张网**仍然只有一处定义**（`pixel_nets.py` ✓）✓；本文件**只做增量** ✓。

用法 ✓（凡支持 `--nets=` 的工具都可以指它 ✓）：
  · `py -3.13 <库仓>/tools/bb_probe.py    像素.fzz --nets=hardware/pixel/pixel_bench_nets.py`
  · `py -3.13 <库仓>/tools/bb_route4.py   <in>.fzz <out>.fzz --nets=…/pixel_bench_nets.py`
  · `py -3.13 <库仓>/tools/bb_precheck.py <in>.fzz --nets=…/pixel_bench_nets.py`
"""
import os as _os
import sys as _sys

# ★★ 2026-11-10 ✓：`projdata.load()` 是**按路径 exec 本文件**（✗ 不会把本目录塞进 `sys.path` ✗）
#   ⇒ 直接 `from pixel_nets import …` 会 `ModuleNotFoundError` ✗（实测 ✓）
#   ⇒ 先把**本文件所在目录**加进 `sys.path` ✓（与 cwd 无关 ✓）。
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))

from pixel_nets import COLOR as _COLOR                     # noqa: E402,F401
from pixel_nets import EXPECT as _BOARD_EXPECT             # noqa: E402
from pixel_nets import NETS as _BOARD_NETS                 # noqa: E402
from pixel_nets import POWER, POWER_SPEC                   # noqa: E402,F401  （原样转发 ✓）

NETS = {k: list(v) for k, v in _BOARD_NETS.items()}

# ── ① R5（100 Ω）：LED 数据线加阻尼 ⇒ 拆成 `LED_DIN`（MCU 侧）+ `LED_DIN_L`（灯珠侧）──
#   ★ 值取 **100 Ω** ✓（与板上 `R3`/`R4` 同值 ✓ ⇒ BOM 少一个阻值 ✓）
NETS["LED_DIN"] = [p for p in NETS["LED_DIN"] if p[0] != "LED2"] + [("R5", "#1")]
NETS["LED_DIN_L"] = [("R5", "#2"), ("LED2", "DI")]

# ── ② C3（100 µF 电解）：`+`（connector1）→ `5V`、`-`（connector0）→ `GND` ──
#   ★ 极性不能接反 ✗（电解反接会鼓 ✗）；核心件的连接器名就是 `+` / `-` ✓
NETS["5V"].append(("C3", "+"))
NETS["GND"].append(("C3", "-"))

# ── ③ R6（**2026-12-14 起实装 1 MΩ**；原 100 kΩ）= **`BR+` → `GND` 的直流泄放** ✓（2026-11-10 加，2026-11-27 改值 ✓）──
#   换 1 MΩ 的理由：静态负载 20 µA → 2 µA、C3 放电 τ 10 s → 100 s（无源寄生供电时能量留得住 ✓）
#   代价：无场基线 ≈50 mV（仍 ≪500 mV）+ 读数整体抬高 5–15% ⇒ **2 cm 基准要重测** ✗
#   为什么 ✗（实测 ✓，见 `data-acquisition.md` §10.10）：`BR+`（`D3` 两阴极 ＋ `R1` 上端）
#   对地**没有直流通路**（`D3` 反偏、`C1` 隔直）⇒ 电平由泄漏平衡决定
#   ⇒ 无信号时读数在 0.1–0.5 V 之间**分钟级漂移** ⇒ 灯在「浅蓝 ↔ 绿」之间自己跳 ✗。
#   ★ 必须加在 **`BR+`** 上 ✗ 加在 `RC` 上没用（`R1` 会把它重新拉向 `BR+` ✓）。
#   ★ 取值：`50 nA × 100 kΩ = 5 mV`（1 MΩ 时 50 mV）⇒ 都落在暖白/无信号区 ✓；
#     1 MΩ 带 3 µA/V、100 kΩ 带 10 µA/V ⇒ 太小才会把包络拉低 ✗。
#     **台架实装 100 kΩ** ✓（用户 2026-11-27 确认 ✓，`.fzz` 与 `add_r6.py` 已同步 ✓）。
NETS["BR+"].append(("R6", "#1"))
NETS["GND"].append(("R6", "#2"))

# ── ④ `D4` = **SOT-23 转接小板**（`SOT23-Adapter-7510`，7.5×10mm，丝印 `2 3 1`）上焊 `BAT54S`（KL4）✓ 2026-11-27 ──
#   最早是 SOD-323 / 1N5819（`pixel_nets.py` 的基表按 `anode`/`cathode` 写的 ✓）；
#   然后换过 `BAT54`（KL1）→ `BAT54S`（KL4）→ 最后**按实物改成转接板** ✓（裸 SOT-23 插不进面包板 ✗）。
#   转接板按**丝印编号**做连接器（`1` / `2` / `3`），板上焊 `BAT54S` ⇒ 电气身份：
#     · 连接器 `connector0` = pad **1** = `BAT54S` 的 **A1** ← 接 `RC`（旧 `connector1`）
#     · 连接器 `connector2` = pad **3** = **中点 K1+A2** ← 接 `5V`（旧 `connector0`）
#     · 连接器 `connector1` = pad **2** = **K2** ⇒ **谁都不接** ✓（落在空 bus 上 ✓，也不进 `EXPECT` ✓）
#       ★ 绝不能接 GND ✗ —— D2 是 pad3(5V) → pad2 正向，一碰地就把 5 V 硬短到地 ✗
#   ⇒ 基表里的 `D4.connector1`（RC）与 `D4.connector0`（5V）要**换号** ✗ 不是删掉 ✓。
#   落点（2026-11-27 定版 ✓）：pad1=pin31F（跳线 pin31G → pin27A 回 col27 的 RC）、
#   pad2=pin29F（悬空）、pad3=pin30F（bus30F-J = 5V ✓，联络线 pin30J → pin30Y）。
#   ★ 三脚在**同一行相邻三列** ✓（转接板口径 ✓），不是"裸 SOT-23 跨中缝"那种三角 ✗。
#   ★ pad3 落 pin30F ⇒ pad1 必然落 pin31F ⇒ 必须先把 `bus29A-E` 让干净 ✗：`R5` 的右腿从
#     `pin29A` 挪到 `pin31A`、LED 数据线从 `pin29B` 挪到 `pin31B` ✓（见 `data-acquisition.md` §10.15）。

# ── 增量后的期望表（`check_netlist` / `bb_probe` 用 ✓）────────────────────────────
EXPECT = {k: set(v) for k, v in _BOARD_EXPECT.items()}
EXPECT["LED_DIN"] = (EXPECT["LED_DIN"] - {"LED2.connector2"}) | {"R5.connector0"}
EXPECT["LED_DIN_L"] = {"R5.connector1", "LED2.connector2"}
EXPECT["5V"] = EXPECT["5V"] | {"C3.connector1"}
EXPECT["GND"] = EXPECT["GND"] | {"C3.connector0"} | {"R6.connector1"}
EXPECT["BR+"] = EXPECT["BR+"] | {"R6.connector0"}
# ★ `D4` = BAT54 ⇒ 换号 ✓（见上面 ④）
EXPECT["RC"] = (EXPECT["RC"] - {"D4.connector1"}) | {"D4.connector0"}
EXPECT["5V"] = (EXPECT["5V"] - {"D4.connector0"}) | {"D4.connector2"}
# ★★ 不再有 `D5`（见下面 ⑤c：改用 `D4` = `BAT54C` 一颗双管同钳两个节点 ✓）

# ── ⑤c ★★ 2026-12-14 定案：**不再加第二颗转接板**，改成 `D4` 用 **`BAT54C`（双管共阴）** ──
#   理由 ✗：台架已太密 —— `BR+` 的 `col16` 上半总线 `F/G/H/J` 全占，只剩 `pin16I`，
#   而它在 `R1` 的本体框内 ⇒ **物理插不进**（`audit_layout` ④ 实测）；再塞一颗小板
#   会让 ①/②/④ 各多 2 处违规 ✗。改用双管：**一个封装同时钳两个节点** ✓
#   ```
#   BAT54 （KL1）：1=A   2=n.c.  3=K
#   BAT54C（KL3）：1=A1  2=A2    3=K（共阴）
#   ```
#   · pad1 = `A1` → `RC`（`pin32F`，不动 ✓）
#   · pad3 = `K`  → `5V`（`pin33F`，不动 ✓）
#   · pad2 = `A2` → **`BR+`**（`pin34F` 原来空着 ⇒ 现在用它 ✓，跳线 `pin34F` → `pin17J`）
#   ⇒ `BR+` 从"只靠器件耐压兜着"变成"钉在 5 V+Vf ≈ 5.3 V" ✓（见 `README.md` §七十一.7）
#   ★ 反向漏电方向 5 V → `BR+`，经 `R6`(100 kΩ) 抬高 <10 mV ✓ 对 500 mV 门限无影响 ✓
#   ★ 无源（未上电）时贴近强场会被这只二极管"寄生供电" ⇒ 灯可能微亮/闪一下，不是故障 ✓
EXPECT["BR+"] = EXPECT["BR+"] | {"D4.connector1"}
NETS["BR+"].append(("D4", "anode2"))

# ── ⑤d ★★ 2026-12-14：**`CH213` 理想二极管串在电源入口**（`add_ch213_ideal_diode.py` 生成 109）──
#   为什么 ✗：`D4`（`BAT54C`）只把 `RC` 与 `BR+` 钳住，**防不了板内 5 V 倒灌回电源**；
#     串联肖特基能挡但掉 0.3–0.4 V（读数偏小 ≈7%）⇒ 用 `CH213`（17 mV @200 mA、反向漏 0.01 µA）✓
#   电气：原来 `J1.1`＋`J2.1` 与板内 5 V 只靠**一根**跳线 `Wire90015710` 相连（`pin33H`↔`pin36H`）；
#     现在删掉那根，改由 `CH213` 从中间过 ⇒ **`5V` 拆成两个网**：
#       · `5V_IN` = `J1.1` ＋ `J2.1` ＋ `CH213.VI+`（脚 3，中间那脚）
#         ⇒ `J1`↔`J2` 仍然直通（还能继续串下一块灯板 ✓），只是"外部"这一侧不再直连板内 ✗
#       · `5V`    = 板内全部（Y 轨 / `U1.VDD` / `C2` / `LED2.VDD` / `D4.K` / `R2` / `LINK1`）
#         ＋ `CH213.VO−`（脚 2，阴极 ⇒ 电流只准 外部→板 ✓）
#       · `CH213.GND`（脚 1）→ `Z` 轨 ✓
EXPECT["5V"] = (EXPECT["5V"] - {"J1.connector0", "J2.connector0"}) | {"U2.connector1"}
EXPECT["GND"] = EXPECT["GND"] | {"U2.connector0"}
EXPECT["5V_IN"] = {"J1.connector0", "J2.connector0", "U2.connector2"}
NETS["5V"] = [p for p in NETS["5V"]
              if p not in (("J1", "#1"), ("J2", "#1"))] + [("U2", "VO-")]
NETS["GND"].append(("U2", "GND"))
NETS["5V_IN"] = [("J1", "#1"), ("J2", "#1"), ("U2", "VI+")]

# ── ⑤e ★★ 2026-12-14：**ESD / 瞬态钳位 3 颗 ESD 管**（`add_esd_tvs.py` 生成 111/112；
#    `113` = 用户手改版：`D5` 转 90° 直接跨在 Y/Z 两条导轨上、三颗全用 `PESD5V0S1BA`）──
#   背景 ✗：这块板子原来**一个 ESD 器件都没有**（只有 D3/D4/R5/R6 这些"顺带"的钳位，见 README §71.9）
#   三处（都是"相邻两个孔" = 库里 `TVS-Ada2P` 的 100 mil 双孔）：
#     · `D5`：`5V` 轨 ↔ `GND` 轨 —— **`pin60Y`（Y 轨）＋ `pin60Z`（Z 轨）**，件转 90° 直接插
#              ★ 112 里它在 `pin62J`/`pin63J` + 两根跳线；用户 2026-12-14 手改成**跨导轨**（少两根线 ✓）
#              ⚠ 转 90° 后**脚的号跟着换位**：`connector0` 落到 `pin60Z`(GND)、`connector1` 落到 `pin60Y`(5V)
#     · `D6`：`5V_IN` ↔ `GND`   —— `pin59H`(`U2.GND` bus) ＋ `pin60H`(`U2.VI+` = `5V_IN`)
#              ★ 它同时**保住了 `CH213` 的 5.5 V 上限**（正向 ESD 打到进线端时先由它泄放 ✓）
#     · `D7`：`SWIO` ↔ `GND`    —— `pin24B`(→`pin24X` = X 轨 = GND) ＋ `pin25B`(`U1.SWIO` 那条 bus)
#              ★ 这是 MCU 上**唯一裸着的信号脚**（`TP1` 不在这张视图里 ⇒ 以前它连"看不出来"都算不上）
#   ★ 件是**双向** ESD 管（`PESD5V0S1BA`：SOD-323、35 pF、5 nA typ / 100 nA max）⇒ 脚 1/2 不分极性 ✓
#     （用户 2026-12-14 下单 100 颗都是它 ⇒ 三处用同一种料 ✓；`SMAJ` 那一档漏电 800–1600 µA ✗ 见 §9c）
EXPECT["5V"] = EXPECT["5V"] | {"D5.connector1"}
EXPECT["GND"] = EXPECT["GND"] | {"D5.connector0", "D6.connector0", "D7.connector0"}
EXPECT["5V_IN"] = EXPECT["5V_IN"] | {"D6.connector1"}
EXPECT["SWIO"] = EXPECT.get("SWIO", set()) | {"D7.connector1"}
NETS["5V"].append(("D5", "2"))
NETS["GND"].extend([("D5", "1"), ("D6", "1"), ("D7", "1")])
NETS["5V_IN"].append(("D6", "2"))
NETS.setdefault("SWIO", [("TP1", "#1"), ("U1", "SWIO")]).append(("D7", "2"))

# ── ⑤f ★ 2026-12-15：`WCH-LinkE` 侧做成「**串阻 + 外侧钳位**」（`add_linke_swio_guard.py` → `114`）──
#   113 里 `LINK1.DIO`（`pin45F`）被一条 6 段手画线**直接**连到 `SWIO`（`pin25A → … → pin45I`）
#     ⇒ 没串阻、没外侧钳位 ⇒ "裸着的 SWIO" 与 "LinkE 那一侧" 分不开 ✗（README §9c 挂着的那条）
#   114：`SWIO`（`U1.PD1`/`D7`）—`R7`(220 Ω，`pin42D`↔`pin42F`)— `SWIO_L`（`LINK1.DIO`/`D8`）— `GND`
#     · `SWIO`  = `pin25A` 那条链 → `pin42B`（bus 42A–E）＋ `R7.connector0`
#     · `SWIO_L`= bus 42F–J（`R7.connector1`、`pin42I`→`pin45I` 那一段）＋ bus 45F–J（`LINK1.DIO`、`D8.connector1`）
#     · `GND`   = `D8.connector0`（`pin41H` 的 bus 41F–J）→ 新线 `pin41I` → `pin41Z`（Z 轨）
#   ★ `D8` 又是 `PESD5V0S1BA`（35 pF）：配 220 Ω ⇒ τ≈8 ns，1 MHz 的 SWIO 无碍 ✓
#   ⚠ **`115`（= 用户手改版）把 `D8` 摆到 `pin45I`/`pin46I`** ⇒ 它的两个脚号跟 `114` **相反**：
#      114：connector0 = GND 侧（`pin41H`）/ connector1 = SWIO_L 侧（`pin42H`）
#      115：connector0 = **SWIO_L**（`pin45I`）/ connector1 = **GND**（`pin46I`）
#      （双向 TVS ⇒ 电气一样 ✓，只是 `EXPECT` 里的脚号要跟着换）
EXPECT["SWIO"] = EXPECT["SWIO"] | {"R7.connector0"}
EXPECT["SWIO_L"] = {"R7.connector1", "LINK1.connector6", "D8.connector0"}
EXPECT["GND"] = EXPECT["GND"] | {"D8.connector1"}
NETS["SWIO"].append(("R7", "1"))
NETS["SWIO_L"] = [("R7", "2"), ("LINK1", "DIO"), ("D8", "1")]
NETS["GND"].append(("D8", "2"))

# ── ⑤ 逻辑分析仪 `LA0`（nanoDLA，2026-12-08 ✓）—— 见 `bench-instruments.md` §D2 ──
#   · `connector0` = **CH0** ⇒ 2026-12-21 起改抓**链 DATA**（`pin52H ↔ pin37H` = `J1.3` 那条 bus）
#     ＝ 本文件里的 `DATA_IN_C`（`R2`/`R3` 中点＋链线）✓
#     ★ 原来（12-08 那一档）挂的是 `LED_DIN`（`pin49F → pin20B`）✗ ⇒ 那 5 段线已删 ✓
#   · `connector1` = **CH2** ⇒ 抓**节点 `PD2`**（`DATA_OUT`，`pin53H → pin26A`）✓
#   · `connector4` = **GND** ⇒ 挂 `GND`（`pin53F`，经 `pin53G ↔ pin53Z` 接 Z 轨 ✓）
#   · 其余 8 只脚（CH1..CH7 + 下排 GND）**悬空是设计如此** ✓（下排插不进面包板 ✓）
#   ★ 它只出现在台架图里 ⇒ 加进本文件的 `EXPECT` 不会影响 `pixel_nets.py`（板子网表 ✓）。
EXPECT["DATA_IN_C"] = EXPECT.get("DATA_IN_C", set()) | {"LA0.connector0"}
EXPECT["DATA_OUT"] = EXPECT["DATA_OUT"] | {"LA0.connector1"}
EXPECT["GND"] = EXPECT["GND"] | {"LA0.connector4"}

# ── ⑥ 并联谐振电容 `C4`（2026-12-09 ✓ Phase B 实测后落地 / 2026-12-10 定值 190 pF ＋ 转 180° ✓）──
#   · ★ 件里 10 个过孔**全是真脚**（`connector0..9` = 丝印 `1..10` ✓），但板上**没有 bus** ✗：
#     电容各自接一对脚 —— `1–10` = 160 pF、`2–9` = 30 pF（第 3 个焊位空着 ✓），`3/4/5/6/7/8` 是**空脚** ✓
#   · 并联靠**面包板那两列 bus**（`col11` / `col14` 各把插进去的孔连成一串 ✓）
#   · ★★ 2026-12-10 用户实物确认：**板子转了 180°**（`1–10` 朝下、`5/6` 挂中缝 ✓）
#     ⇒ 图上 `connector0`/`connector9`（丝印 1/10）落 `pin14B`/`pin11B` ✓、
#       `connector4`/`connector5`（丝印 5/6，**空脚**）落中缝 ✓ ⇒ `160 pF` 两端都在孔里 ✓
#     ⇒ 转完 `connector2`（丝印 3）到 `col14`、`connector7`（丝印 8）到 `col11` ⇒ 下面两条对调 ✓
#       （电容无极性 ⇒ 电气完全等价 ✓；`bb_precheck` ⑧ 的板侧声明用 `sync_board_holes.py` 对齐 ✓）
#   · 值：nanoVNA 四种电容四次读数（`L = 0.695 µH`、`D3` ≈10.3 pF）⇒ `C4 ≈ 188 pF`
#     手边 `160 ∥ 30 = 190 pF` 实测 `f0 = 13.48 MHz`（13.56 处 −0.3 dB）✓ 见 §B2c-7…§B2c-9
NETS["COIL_A"].append(("C4", "#8"))
NETS["COIL_B"].append(("C4", "#3"))
EXPECT["COIL_A"] = EXPECT["COIL_A"] | {"C4.connector7"}
EXPECT["COIL_B"] = EXPECT["COIL_B"] | {"C4.connector2"}

# ── ⑤b ~~`D5` = `BR+` 过压钳位~~ **作废 ✗**（2026-12-14 用户否掉，见 ⑤c）──
#   原计划再塞一颗 `BAT54-Ada7510`（pad1=A → `pin11F`、pad3=K → `pin12F`、跳线回 `bus16F-J` 与 Y 轨），
#   但台架太密：多这一颗会让 `audit_layout` ①/②/④ 各多几处违规 ✗
#   ⇒ 改成 **`D4` 换 `BAT54C`（双管共阴）一颗同钳 `RC` 与 `BR+`** ✓（上面 ⑤c）

# ── 颜色 ✓（只能取官方配色表 ✓，`breadboardView` 那节 ✓；见 `pixel_nets.py` 的说明 ✓）──
#   ★ `LED_DIN_L` 与 `LED_DIN` **同色** ✓：它们是**同一根信号**、只隔一个串阻 ✓
#     （AGENTS §11：13 色只能用 11 个 ⇒ 共用要挑语义成对的 ✓；剩下两色是黄/白，
#       面包板上黄不明显 ✗、白几乎看不见 ✗ ⇒ 都不用 ✓）
COLOR = dict(_COLOR)
COLOR["LED_DIN_L"] = COLOR["LED_DIN"]

# ── 台架候选（**先量后加** ✗ 现在不要进 `NETS`）────────────────────
# 见 `bench-instruments.md` §9：
#   · `C4` ⇒ **已落地** ✓（2026-12-09，见上面 ⑥）；
#   · `D5` = 低漏电钳位（BAT54 / BAT85）阳极=`RC`、阴极=`5V`（就是 `D4` 的旧位置）；
#   · 剩下的候选都**必须等数字出来再画** ✗ —— 先写进 NETS 会让
#     `bb_probe` 拿旧图去比，报一堆"缺件" ✗（这正是 2026-11-10 那条教训）。
