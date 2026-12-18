# -*- coding: utf-8 -*-
r"""像素链**系统总图**（配电板 ＋ T 节点小板 ×4 ＋ 像素台架 ×4）的判据 —— `pixel-system-breadboard.fzz`

★ 这张图只是**把四张子图摆到一起看的示意图**；电气定义仍只有各自那一处：
  `pixel_master_nets.py`（主控/烧录板）／`power-board-nets.py`（配电板 ＋ T 节点）／
  `pixel_bench_nets.py`（像素台架）。
  本文件只写"**跨板线束**"这一层要核的东西 ⇒ `bb_probe.py … --nets=system-nets.py`。

图上件名带**板号前缀**（`M_J3` = 主控的 J3、`T1_X1` = 第 1 块 T 节点的 X1、
`P2_J1` = 第 2 块像素台架的 J1）；配电板那块**不加**前缀（`J1…J4` 就是它自己的 4 个出线座）。
前缀用下划线：`bb_probe` 按**第一个点**切件名，件名里不许带点 ✓。

## 跨板线束（本文件核的就是这些）

```
主控 J3.1/2/3  ── 3P 线 ──▶  T_1.PIG.1/2/3      （5V / GND / DATA；链头那根）
配电板 Jk.1/2  ── 2 芯线 ──▶  T_k.X2.1/2        （5V / GND）
T_k.X1.1/2/3   ── 3P 线 ──▶  P_k.J1.1/2/3      （5V / GND / DATA）
P_k.J2.1/2/3   ── 3P 线 ──▶  T_{k+1}.PIG.1/2/3  （k = 1..3）
```

⚠ **5V 在链上是贯通的**（每块台架 `J1.1`↔`J2.1` 直通，只隔 CH213 才进板内 5V）⇒ 4 路 5V
出线在图上**并成同一张网**（`CHAIN_5V` 就是这个意思）⇒ 4 颗 PPTC 的输出通过链并在了一起，
**不是**每路各自独立；**主控 USB-C 那路 5V 也从 `M_J3.1` 进链、同样并在这张网上**
（"主控同源"那条待定项，图上看得见了）。这就是 `power-board.md` §0.3b 里「5V 并联贯通 / 主控同源」那条**待定**：
本图把它显式画出来、也显式核出来 ✓（要各路独立，得把台架的 `J1.1`↔`J2.1` 直通断开）。
DATA **不贯通**：每块台架 `J1.3`（进）与 `J2.3`（出）在板内是两张网（MCU 重生成）⇒
每一段 DATA 都是独立的一张网（`DATA_1…4` ✓）。
"""
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(name, fn):
    spec = importlib.util.spec_from_file_location(name, str(HERE / fn))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_PB = _load("pb_nets", "power-board-nets.py")          # 颜色只借它一份 ✓（口径一处）
_TN = _load("tn_nets", "tnode-nets.py")

N = 4

# ── 颜色（Fritzing 官方配色表；键序 = 图例行序 ✓）────────────────────────────────
COLOR = {
    "CHAIN_5V": _PB.COLOR["5V_IN"],
    "CHAIN_GND": _PB.COLOR["GND"],
    "CHAIN_DATA": _TN.COLOR["NODE_DATA"],
}

# ── 期望网表（每张网 = 图上一片连通的铜 ✓ 不许两张网落到同一片里 ✗）──────────────
#   CHAIN_5V / CHAIN_GND：4 路并成一张（见上面 ⚠）
_five = ["J%d.connector0" % k for k in range(1, N + 1)] + ["M_J3.connector0"]
_gnd = ["J%d.connector1" % k for k in range(1, N + 1)] + ["M_J3.connector1"]
for k in range(1, N + 1):
    _five += ["T%d_X1.connector0" % k, "T%d_X2.connector0" % k, "T%d_PIG.connector0" % k,
              "P%d_J1.connector0" % k, "P%d_J2.connector0" % k]
    _gnd += ["T%d_X1.connector1" % k, "T%d_X2.connector1" % k, "T%d_PIG.connector1" % k,
             "P%d_J1.connector1" % k, "P%d_J2.connector1" % k]

EXPECT = {"CHAIN_5V": _five, "CHAIN_GND": _gnd}

# ── DATA：每段一张独立的网（台架里 J1.3 进、J2.3 出，是两张网 ✓）────────────────
for k in range(1, N + 1):
    pins = ["T%d_X1.connector2" % k, "T%d_PIG.connector2" % k, "P%d_J1.connector2" % k]
    if k > 1:
        pins.append("P%d_J2.connector2" % (k - 1))            # 上游台架 J2.3 → 本 T 节点 PIG.3
    else:
        pins.append("M_J3.connector2")                        # 链头：主控 J3.3 → T1.PIG.3
    EXPECT["DATA_%d" % k] = sorted(pins)


def _selfcheck():
    bad = []
    seen = {}
    for net, pins in EXPECT.items():
        for p in pins:
            if p in seen:
                bad.append("%s 同时出现在 %s / %s" % (p, seen[p], net))
            seen[p] = net
            if p.count(".") != 1:
                bad.append("%s：脚名格式不对（应 件名.connectorN，件名里不许带点 ✗）" % p)
    if bad:
        print("\n".join("✗ " + b for b in bad))
        raise SystemExit(1)
    return sum(len(v) for v in EXPECT.values())


if __name__ == "__main__":
    print("系统总图判据：%d 张网 / %d 只脚 ✓" % (len(EXPECT), _selfcheck()))
    for k, v in EXPECT.items():
        print("   %-10s %2d 只" % (k, len(v)))
