# -*- coding: utf-8 -*-
r"""台架网表 · **CH32V006F8P7（TSSOP20）那一版** = `pixel_bench_nets.py` 去掉 `U1.EPAD`

★ 为什么单独一份 ✓：台架图 116 的 `U1` 是 `CH32V003F4U6`（QFN20，有 **EPAD** 脚）；
  换成 `CH32V006F8P7`（TSSOP20）之后**没有 EPAD 这个连接器** ⇒ 基表 `GND` 里的
  `("U1","EPAD")` 找不到脚 ⇒ `bb_route4` / `bb_probe` 会报「脚名不存在」✗
  ⇒ 这里只做**一处删减**，其余（12 张网 + 台架补料 R5/R6/C3/D4）**原样转发** ✓

用法（与 bench 那份一样）：
  · py -3.13 <库仓>/tools/bb_route4.py  <in>.fzz <out>.fzz --nets=…/pixel_bench_nets006.py
  · py -3.13 <库仓>/tools/bb_probe.py   <fzz>        --nets=…/pixel_bench_nets006.py
"""
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))

import pixel_bench_nets as _B                                    # noqa: E402

_DROP = ("U1", "EPAD")

NETS = {k: [p for p in v if (p[0].upper(), p[1].upper()) != _DROP] for k, v in _B.NETS.items()}
EXPECT = {k: {x for x in v if x.upper() != "U1.EPAD"} for k, v in _B.EXPECT.items()}
COLOR = _B.COLOR
POWER = _B.POWER
POWER_SPEC = _B.POWER_SPEC
