# -*- coding: utf-8 -*-
r"""台架图 118：把 `U1` pin 4（**`PD7/RST`**）从 `DATA_IN_C` 那一列挪出来 —— §10.1 的**修法 A** ✓

★ 为什么必须改（2026-12-23 深夜定位，见 `ch32v006-migration.md` §10.1）：
  `CH32V006F8P7`（TSSOP20）**pin 4 = `PD7/RST`（外部复位）**，116→117 的「脚序 +3 位」把它送到了
  **`pin27G`**，而 **col27 上半**（F/G/H/I/J 同一节点）正是 `DATA_IN_C`（`R2.0 = pin27J` ＋ 绕行线
  `pin27H`/`pin27I`）⇒ **复位脚 = 链 DATA 线**：链上每来一帧，DATA 上的几十个低脉冲就把芯片按住复位
  （`-5.sr` 每帧一个 `M0`；`-6.sr` 里 `diag3` 的 100 ms 等待被截断在「帧尾 +45 µs」）⇒ 灯常白、一帧收不到 ✗

★ 改法（都只在 **col27 上半 ↔ col31 上半** 之间动，别的线一条不碰）：

| 什么 | 原落点 | 新落点 |
|---|---|---|
| `R2.connector0`（4.7 k 上拉的 DATA 端）| `pin27J` | **`pin31G`** |
| 绕行线（`pin25B` → 上来的那条）| `pin27H` | **`pin31H`**（水平段抬到 **y=75** 走，避开 `pin28H`/`pin29H`）|
| 链线（`pin37G` 那头过来）| `pin27I` | **`pin31F`**（走 **x=266** 那条道下来，避开 `pin31H`/`pin31G`）|
| RC 右路的拐点 | (261.11, 80.9)（**正压在 `pin31H` 上**）| **(264, 85)** |
| ★ 新加：`pin27J` → `pin27Y`（**Y 轨 = 5V**）| — | 把 `RST` 钉在高电平 ✓ |

★ 为什么选 **col31 上半**：U1 的 20 只脚把 col21…col30 的上下半**全占满**（列里都有一只 U1 的脚）
  ⇒ 能用的只有 col31 及其右侧；col31 的 10 个孔原来**全空**（只有 `pin31Y` 挂过 C2 的 +）✓
  上半 F/G/H 三个孔刚好够三个端子（I/J 被 `R2` 本体压着，不用）。
★ 为什么绕这么几下（都是 `audit_layout` ② 遮挡接线孔 逼出来的，见下「闸门」）：
  · 绕行线原来贴行 H（y=81）水平走 ⇒ 延到 col31 会**盖住 `pin28H`/`pin29H`** ⇒ 抬到 y=75 ✓
  · 链线若沿 col31 竖直下（x=261）⇒ 盖住 `pin31H`/`pin31G`（都接了线）⇒ 改走 x=266 ✓
  · RC 右路的拐点原来就在 `pin31H` 上（261.11, 80.9）⇒ 挪到 (264, 85) ✓
  ⚠ 代价：链线（x=266 竖段）与 RC 右路**交叉一次**（不同网、不相接，审计不算违规 ✓）

闸门（改完实测 ✓）：`audit_layout` **11 处（= 117 基线，没多 ✓）**；`bb_probe` 同样那 5 项不过
（= 117 基线；其中 ⑥ 还少了一条：`Wire90015721` 原来压 `U1` 本体，这次直接删了 ✓）；
连通性：`U1.connector3`（pin4）落到 **5V**、`DATA_IN_C` 成员不变（`R2`/`R3`/`J1.2`/`LA0.0`）✓。

用法：
    py -X utf8 rework118_rst.py <117.fzz> <118.fzz>
自检（`Doc.qc()`，写前跑）：XML 能解析；每条 `<connect>` 指得到真目标；一个孔最多一个导线端点。
（网表级：`bb_probe --nets=pixel_bench_nets006.py` ＋ `audit_layout`）
"""
import sys

sys.path.insert(0, r"F:\git\fritzing-parts-langhua\tools")
import bb_compare as BC                                             # noqa: E402
import rework_u1_006 as RW                                          # noqa: E402  复用 Doc/hxy/fmt

C_5V = "#cc1414"                    # 和 `Wire90015706`（5V 那根）同色 ✓
C_DLC = RW.C_DLC                    # 灰色（DATA_IN_C 那条原来就是这个色 ✓）


def main(argv):
    src, out = argv[0], argv[1]
    RW.BOFF = BC.board_off(src)
    d = RW.Doc(src)
    n0 = len(d.host)

    # ── ① DATA_IN_C 的三个落点：col27 上 → col31 上（H/G/F）────────────
    #   ⚠ col31 这条列很挤（`audit_layout` ② 遮挡接线孔）：
    #     · `pin31H` 正对着 RC 右路的那个拐点 (261.11, 80.9) ⇒ 先把拐点挪开（见 ③）✓
    #     · 绕行线原来是贴着行 H（y=81）一路水平过来的，会盖住 `pin28H`/`pin29H`
    #       ⇒ 抬到 **y=75**（行 H 与行 I 之间的空档）走，到 col31 再垂下来 ✓
    d.bend("Wire90021877", "connector1", (157.0, 75.0))
    d.bend("Wire90021878", "connector0", (157.0, 75.0))
    d.bend("Wire90021878", "connector1", (261.0, 75.0))
    d.path([(261.0, 75.0), RW.hxy("pin31H")], C_DLC,
           ("wire", "Wire90021878", "connector1"), ("hole", "pin31H"))

    d.leg("R2", "connector0", "pin31G")                   # 4.7 k 的 DATA 端腿：pin27J → pin31G

    #   链线（pin37G → Wire90016512 → Wire90021884 → Wire90016522 →〔原来的 Wire90015721〕→ pin27I）：
    #   ★ 原来那条斜线（240,77)→pin31F 会**压过 U1 转接板本体**（x ≤ 256.5 / y ≥ 85.5）✗
    #   ★ 沿 col31 竖直下（x=261）会盖住 `pin31H`/`pin31G`（都接了线）✗
    #   ⇒ 走 **x=266** 那条道（离 col31 的孔 5、离 col32 的孔 4 ⇒ 都不算遮挡 ✓），再横回 pin31F
    d.drop("Wire90015721")
    d.bend("Wire90016522", "connector0", (266.0, 77.0))
    d.path([(266.0, 77.0), (266.0, 99.0), RW.hxy("pin31F")], C_DLC,
           ("wire", "Wire90016522", "connector0"), ("hole", "pin31F"))

    # ── ② RC 右路那个拐点：原来正好压在 `pin31H` 上（261.11, 80.9）⇒ 挪到 (264,85) ──
    d.bend("Wire90018122", "connector1", (264.0, 85.0))
    d.bend("Wire90021873", "connector0", (264.0, 85.0))

    # ── ② col27 上半现在只剩 U1 pin 4（PD7/RST）⇒ 拉到 Y 轨（5V）───
    d.path([RW.hxy("pin27J"), RW.hxy("pin27Y")], C_5V,
           ("hole", "pin27J"), ("hole", "pin27Y"))

    print("\n".join(d.log))
    bad = d.qc()
    if bad:
        print("✗ 自检 %d 条不过 ⇒ **不写文件** ✗" % len(bad))
        for b in bad[:20]:
            print("   " + b)
        return 1
    print("✓ 自检过：悬空引用 0 ✓｜一孔一端点 ✓｜`<instance>` %d → %d" % (n0, len(d.host)))
    d.save(out)
    print("⇒ 写出 %s" % out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
