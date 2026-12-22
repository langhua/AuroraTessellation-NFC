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
COLOR = _B.COLOR
POWER = _B.POWER
POWER_SPEC = _B.POWER_SPEC
