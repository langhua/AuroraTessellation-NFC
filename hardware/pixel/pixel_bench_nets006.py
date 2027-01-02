# -*- coding: utf-8 -*-
r"""台架网表 · **CH32V006F8P7（TSSOP20）那一版**（台架图 117/118/119/120 用）

★ 与 `pixel_bench_nets.py` 只有**两处**不同 ✓（`NETS` 按**脚名**，不用改 ✓；改的是 `EXPECT` 里的**连接器号**）：

  1. **没有 EPAD**：`U1` 从 `CH32V003F4U6`（QFN20，connector20 = EPAD）换成
     `CH32V006F8P7`（TSSOP20，**20 个脚**）⇒ `U1.EPAD` 这个脚名/连接器都不存在 ⇒ 删掉 ✓。
  2. **20 个连接器号整体转 3 位**（2026-12-22 核过 ✓）：TSSOP20 的引脚顺序 =
     QFN20 的顺序**右转 3 格** ⇒ 同一个信号名，连接器号 `i → (i+3) mod 20`：

     | 信号 | 老 conn（QFN20）| 新 conn（TSSOP20）|
     |---|---|---|
     | `VSS` | 3 | **6** |
     | `VDD` | 5 | **8** |
     | `PC1`(DATA_IN) | 7 | **10** |
     | `PC6`(LED_DIN) | 12 | **15** |
     | `PD1`(SWIO) | 14 | **17** |
     | `PD2`(DATA_OUT) | 15 | **18** |
     | `PD5`(RC) | 18 | **1** |
     | `PD6`(RC) | 19 | **2** |

　　★ 只是**号**变了，两个件在面包板上的**几何一模一样**（2×10 转接板、20 个脚位逐点相同）⇒
　　　`connectorJ` 还是插在原来那个孔上，变的只是「这个孔现在是哪个信号」✓。

用法（与 bench 那份一样）：
  · py -3.13 <库仓>/tools/bb_probe.py   <fzz> --nets=…/pixel_bench_nets006.py
  · py -3.13 <库仓>/tools/bb_route4.py  <in>.fzz <out>.fzz --nets=…/pixel_bench_nets006.py
"""
import os as _os
import re as _re
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))

import pixel_bench_nets as _B                                    # noqa: E402

_DROP = ("U1", "EPAD")
_U1CONN = _re.compile(r"^U1\.connector(\d+)$", _re.I)


def _remap(x):
    """`U1.connectorN` 按 TSSOP20 的脚序重编号（`i → (i+3) % 20`）✓；别的原样 ✓"""
    m = _U1CONN.match(x or "")
    if not m:
        return x
    n = int(m.group(1))
    if n > 19:                       # connector20 = EPAD ⇒ 新件没有这只脚 ✓
        return None
    return "U1.connector%d" % ((n + 3) % 20)


NETS = {k: [p for p in v if (p[0].upper(), p[1].upper()) != _DROP] for k, v in _B.NETS.items()}
EXPECT = {k: {y for y in (_remap(x) for x in v) if y} for k, v in _B.EXPECT.items()}

# ── ★★ 图 118（2026-12-23 深夜）：`U1` pin 4 = **`PD7/RST`** 钉到 **5V** ──────────────
#   原来（图 117）它的腿落在 `pin27G`，而 col27 上半正是 `DATA_IN_C` ⇒ **复位脚 = 链 DATA 线**：
#   链上每来一帧，DATA 的几十个低脉冲就把芯片按住复位 ⇒ 灯常白、一帧也收不到
#   （证据：`_work/la/iap-master1node006-5.sr` / `-6.sr`；详见 `ch32v006-migration.md` §10.1）
#   ⇒ 图 118（`rework118_rst.py` 生成）：`DATA_IN_C` 三个端子整组挪到 **col31 上**，
#     col27 上半只剩 RST，再拉一根 `pin27J → pin27Y`（Y 轨 = 5V）✓
#   ⇒ 从这一版起 `5V` 网**多一个成员** `U1.connector3`（RST）✓ —— 117 那份没有它（旧账）
EXPECT["5V"] = EXPECT["5V"] | {"U1.connector3"}

# ── ★★ 图 119（2026-12-26）：台架跟节点板 v200 同步 —— 加 `SW1`（SK-12D02VG3，飞线）＋ `R8`（100 Ω），删 `LINK1` ──
#   · `SW1.2`（公共）→ `SWIO`（bus 28 A–E，`pin28A`）；`SW1.3`（出厂烧录）→ `R7.0`（`SWIO_FLASH`，bus 42 A–E）
#   · `SW1.1`（链路信号线）→ `R8.0`（`TX_ALT`，bus 45 A–E）；`R8.1` → `DATA_OUT_C`（bus 37 A–E，经跳线 `pin45G→pin37E`）
#   · `R7.1`（bus 42 F–J）＋ `D8.0`（bus 47 F–J）**并进 `DATA_IN_C`**（跳线 `pin42I→pin31I`）⇒ **`SWIO_L` 网消失**
#   · `SW1.4/5`（固定脚）→ `GND`（X 轨）；`LINK1`（含 `SWIO_L` 里的 `LINK1.connector6`）删掉
NETS["SWIO"] = [p for p in NETS["SWIO"] if p != ("R7", "1")] + [("SW1", "2")]
NETS["DATA_IN_C"] = NETS["DATA_IN_C"] + [("R7", "2"), ("D8", "1")]
NETS["DATA_OUT_C"] = NETS["DATA_OUT_C"] + [("R8", "2")]
NETS["SWIO_FLASH"] = [("SW1", "3"), ("R7", "1")]
NETS["TX_ALT"] = [("SW1", "1"), ("R8", "1")]
NETS["GND"] = NETS["GND"] + [("SW1", "4"), ("SW1", "5")]
NETS.pop("SWIO_L", None)

EXPECT["SWIO"] = (EXPECT["SWIO"] - {"R7.connector0"}) | {"SW1.connector1"}
EXPECT["DATA_IN_C"] = EXPECT["DATA_IN_C"] | {"R7.connector1", "D8.connector0"}
EXPECT["DATA_OUT_C"] = EXPECT["DATA_OUT_C"] | {"R8.connector1"}
EXPECT["SWIO_FLASH"] = {"SW1.connector2", "R7.connector0"}
EXPECT["TX_ALT"] = {"SW1.connector0", "R8.connector0"}
EXPECT["GND"] = EXPECT["GND"] | {"SW1.connector3", "SW1.connector4"}
EXPECT.pop("SWIO_L", None)

# ── ★★ 图 120（2026-12-26）：加 `D9` = **BZT52C5V6**（5.6 V 齐纳，SOD-123，库件）──────────
#   `BR+` ↔ `GND` 反并一只 5.6 V 齐纳（手机贴死时 5V 轨被抬到 6.39 V 实测 ⇒ 钳住）：
#   · `D9.K`（`connector0`，色环/阴极）→ `BR+`（`pin17H`，bus 17 F–J）
#   · `D9.A`（`connector1`，阳极）→ `GND`（`pin17X`，X 轨）
NETS["BR+"] = NETS["BR+"] + [("D9", "K")]
NETS["GND"] = NETS["GND"] + [("D9", "A")]
EXPECT["BR+"] = EXPECT["BR+"] | {"D9.connector0"}
EXPECT["GND"] = EXPECT["GND"] | {"D9.connector1"}

# ── ★★ 图 121（2026-12-27）：加 `INA1` = **INA226-R100**（高边电流表，台架仪表）──────────────
#   测**整块节点板 5V 供电总电流**：在外部进线与 `U2`（CH213 理想二极管）之间串分流：
#   · `5V_IN`   = `J1.1` + `J2.1` + `INA1.IN+`（外部 5V 进线侧；原 `U2.VI+`/`D6.1` 移出）
#   · `5V_IN_B` = `INA1.IN−` + `INA1.VBS` + `U2.VI+` + `D6.1`（进 CH213 的板侧）
#   · `GND` += `INA1.GND`（仪表与 DUT 共地）；VCC/SDA/SCL/ALE 不接（由外部主机/ESP8266 供电读取）
NETS["5V_IN"] = [p for p in NETS["5V_IN"] if p not in (("U2", "VI+"), ("D6", "2"))] \
    + [("INA1", "IN+")]
NETS["5V_IN_B"] = [("U2", "VI+"), ("D6", "2"), ("INA1", "IN-"), ("INA1", "VBS")]
NETS["GND"] = NETS["GND"] + [("INA1", "GND")]
EXPECT["5V_IN"] = (EXPECT["5V_IN"] - {"U2.connector2", "D6.connector1"}) | {"INA1.connector0"}
EXPECT["5V_IN_B"] = {"U2.connector2", "D6.connector1", "INA1.connector1", "INA1.connector2"}
EXPECT["GND"] = EXPECT["GND"] | {"INA1.connector6"}

# ── ★★ 图 124（2027-01-02，用户手改化简）：`D8`/`R8` 的长跳线全删、直接插到相邻铜片上；`SW1.connector3` 的线也删 ──
#   · `D8`（`PESD5V0S1BA` **双向** ★ 见库件 `TVS-Ada2P`）直接插 `pin36I`（= `J1.connector1` 那条 GND 铜片）
#     ＋ `pin37I`（= `J1.connector2` 的 `DATA_IN_C` 铜片）⇒ 原 `pin46J→pin46Z` / `pin42J→pin47J` 两根跳线都不要了 ✓
#     ⚠ **connector0/connector1 与图 119 相反**（和图 115 那次一样 ✓ 双向件 ⇒ 电气等价 ✓）
#   · `R8`（100 Ω **无极性** ★）挪到 `pin37C`（`DATA_OUT_C` 铜片）＋ `pin45C`（`TX_ALT` 铜片）⇒ 也**对调**了
#     （图 119 是 `pin45D`/`pin45F`）⇒ 原 `pin45G→pin37C` 那条 5 段链删掉 ✓
#   · `SW1.connector3` 的线删掉 ✓：壳脚在库里是 `<bus id="SHELL">`（`connector3`＋`connector4` = 同一块金属壳）
#     ⇒ **一脚即可**（现在只接 `connector4`）⇒ 表里去掉 `SW1.connector3`
EXPECT["DATA_IN_C"] = (EXPECT["DATA_IN_C"] - {"D8.connector0"}) | {"D8.connector1"}
EXPECT["GND"] = (EXPECT["GND"] - {"D8.connector1", "SW1.connector3"}) | {"D8.connector0"}
EXPECT["DATA_OUT_C"] = (EXPECT["DATA_OUT_C"] - {"R8.connector1"}) | {"R8.connector0"}
EXPECT["TX_ALT"] = (EXPECT["TX_ALT"] - {"R8.connector0"}) | {"R8.connector1"}

COLOR = _B.COLOR
POWER = _B.POWER
POWER_SPEC = _B.POWER_SPEC
