# -*- coding: utf-8 -*-
r"""台架网表 · **CH32V006F8P7（TSSOP20）那一版**（台架图 117 用）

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

COLOR = _B.COLOR
POWER = _B.POWER
POWER_SPEC = _B.POWER_SPEC
