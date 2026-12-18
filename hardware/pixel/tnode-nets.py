# -*- coding: utf-8 -*-
r"""**T 节点小板**（甲案，×4）的判据 —— 只是把 `power-board-nets.py` 里
`TNODE_NETS` / `TNODE_EXPECT` / `TNODE_COLOR` 投影出来（**定义只有一处** ✓）。

图在 [`pixel-tnode-breadboard.fzz`](pixel-tnode-breadboard.fzz)，
生成器 [`build_tnode_bb.py`](build_tnode_bb.py) ✓

用法：
  py -3.13 <库仓>/tools/bb_probe.py    pixel-tnode-breadboard.fzz --nets=hardware/pixel/tnode-nets.py
  py -3.13 <库仓>/tools/bb_precheck.py pixel-tnode-breadboard.fzz
"""
import importlib.util as _u
import os as _os

_HERE = _os.path.dirname(_os.path.abspath(__file__))


def _load(name, path):
    spec = _u.spec_from_file_location(name, path)
    mod = _u.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_PB = _load("pb_nets", _os.path.join(_HERE, "power-board-nets.py"))

NETS = _PB.TNODE_NETS
EXPECT = _PB.TNODE_EXPECT
COLOR = _PB.TNODE_COLOR
