# -*- coding: utf-8 -*-
r"""台架 **116**（「链上 IAP」台架）的项目数据 —— `bb_probe` / `bb_precheck` 的判据

★ 为什么另开一份（✗ 不复用 `pixel_nets.py` / `pixel_bench_nets.py`）：
  116 是**另一件台架** —— 只有 2 颗 `CH32V003F4U6`（QFN20 转接板）＋ `R100`（100 Ω）＋
  `R10k`（10 kΩ）＋ 1 颗 `WS2812B-1010`，与 pixel 板（`U1`/线圈/TVS…）**没有一颗件同名同脚** ✓。
  位号约定（见 `build_bench116.py`）：
    · `U2` = **主控 A**（发镜像的那颗，col 2..11）
    · `U1` = **节点 B**（被写的那颗，col 17..26）
    · `R100` = 100 Ω（主控 `PD2` 串到 `DATA_B`）｜`R10k` = 10 kΩ（`DATA_B` 上拉到 5V）
    · `LED1` = `WS2812B-1010`（`DI` 接节点 `PC6` ✓）

★★ 五个版本（同一张图，**只差 DIO 那根弯线**；用户 2026-12-16 要「烧主控版 + 运行版」✓）：
  `node`   = **烧节点**：DIO → 节点 `PD1` 那条 `(21,B)`（默认 ★ = `pixel-chain-iap-breadboard1.fzz`）

  `master` = **烧主控**：DIO → 主控 `PD1` 那条 `(6,B)`（`pixel-chain-iap-breadboard1_flash-master.fzz`）
  `run`    = **运行**：DIO 拔掉 ⇒ LINK1 上只接 `5V0` / `GND`（`pixel-chain-iap-breadboard1_run.fzz`）
  `la`     = 运行 ＋ 逻辑分析仪（`pixel-chain-iap-breadboard1_la.fzz`）
  `relay`  = **三颗接力**（2026-12-17 加 ✓）：再多一颗 `U3`（`col 45…54`）＋ `R100b` ＋ `R10kb`
             ＋ `LED2`（`col 57/59`），从 `U1.PD2` 接到 `U3.PC1`（网名 `RELAY` / `DATA_C` / `LED_DIN2` ✓）
  ⇒ 判据跟着版本走：`$env:CHAIN_IAP_VARIANT="master"`（不设 = `node` ✓）

用法：
  py -3.13 <库仓>/tools/bb_probe.py     pixel-chain-iap-breadboard1.fzz --nets=hardware/pixel/pixel_iap_nets.py
  py -3.13 <库仓>/tools/bb_precheck.py  pixel-chain-iap-breadboard1.fzz --nets=hardware/pixel/pixel_iap_nets.py
"""
import os

VARIANT = os.environ.get("CHAIN_IAP_VARIANT", "node")        # node | master | run | la | relay ✓

SWIO_COLOR = "#ab58a2"      # 那根 SWIO 弯线（紫）—— 没被别的网占过 ✓


def _tables(variant):
    """⇒ (NETS, EXPECT, COLOR) —— 三个版本共用 5 张网，只有 SWIO 那两张跟着版本换 ✓"""
    nets = {
        # ★ 这张图的 5 V **就由 `LINK1`（WCH-LinkE）的 `5V0` 供**（USB 直通 ≤500 mA ✓）：插电脑即上电 ✓
        #   ⚠ 另外接了外部 5 V（或 ESP32-S3 供 5 V）⇒ 要把 `5V0` 那根拔掉（两个 5 V 源不能并联 ✗）
        "5V":       [("U2", "VDD"), ("U1", "VDD"), ("R10k", "#1"), ("LED1", "VDD"),
                     ("LINK1", "5V0")],
        "GND":      [("U2", "VSS"), ("U1", "VSS"), ("LED1", "GND"), ("LINK1", "GND")],
        "DATA_A":   [("U2", "PD2"), ("R100", "#1")],
        "DATA_B":   [("R100", "#2"), ("R10k", "#2"), ("U1", "PC1")],
        "LED_DIN":  [("U1", "PC6"), ("LED1", "DI")],
    }
    expect = {
        "5V":      {"U2.connector5", "U1.connector5", "R10k.connector0", "LED1.connector3",
                    "LINK1.connector9"},
        "GND":     {"U2.connector3", "U1.connector3", "LED1.connector1", "LINK1.connector7"},
        "DATA_A":  {"U2.connector15", "R100.connector0"},
        "DATA_B":  {"R100.connector1", "R10k.connector1", "U1.connector7"},
        "LED_DIN": {"U1.connector12", "LED1.connector2"},
    }
    color = {"GND": "#404040", "5V": "#cc1414", "DATA_B": "#418dd9", "LED_DIN": "#25cc35"}
    # `SWIO_B` = 节点 `PD1`（pin15）那条 ｜ `SWIO_A` = 主控 `PD1`（pin15）那条
    #   ★ 只有一个版本里 DIO 接在这两张的某一张上；另一张就退化成**单脚网**（留给夹子/探针 ✓）
    if variant == "master":
        nets["SWIO_A"] = [("U2", "PD1"), ("LINK1", "DIO")]
        expect["SWIO_A"] = {"U2.connector14", "LINK1.connector6"}
        nets["SWIO_B"] = [("U1", "PD1")]
        expect["SWIO_B"] = {"U1.connector14"}
        color["SWIO_A"] = SWIO_COLOR
    elif variant == "run":
        nets["SWIO_A"] = [("U2", "PD1")]
        expect["SWIO_A"] = {"U2.connector14"}
        nets["SWIO_B"] = [("U1", "PD1")]
        expect["SWIO_B"] = {"U1.connector14"}
    elif variant == "la":
        # 运行版 ＋ 逻辑分析仪（`LA1` = `nanoDLA-V`，落孔排 col 50…54 = GND CH6 CH4 CH2 CH0）
        #   ★ 探针**不是新网**（它挂在已有的那根线上 ✓）：CH0 并在 `DATA_B`、CH2 并在 `RELAY`
        #     ⇒ 颜色也跟着那两张网（与 115 里 `LA0` 那根 CH0 用 green 同一套口径 ✓）
        nets["SWIO_A"] = [("U2", "PD1")]
        expect["SWIO_A"] = {"U2.connector14"}
        nets["SWIO_B"] = [("U1", "PD1")]
        expect["SWIO_B"] = {"U1.connector14"}
        nets["GND"].append(("LA1", "GND"))
        expect["GND"].add("LA1.connector4")
        nets["DATA_B"].append(("LA1", "CH0"))                # CH0 看**节点收到的**帧
        expect["DATA_B"].add("LA1.connector0")
        nets["RELAY"] = [("U1", "PD2"), ("LA1", "CH2")]      # CH2 看**节点转发的**帧
        expect["RELAY"] = {"U1.connector15", "LA1.connector1"}
        color["RELAY"] = "#33ffc5"                           # 官方 cyan
    elif variant == "relay":
        # ★ **三颗接力**（2026-12-17 加 ✓）：`U3` 挂到 `U1` 的转发口上 —— 主控 → 节点1 → 节点2
        #   · `RELAY` = `U1.PD2` → `R100b`（= 节点1 转发出来的那一根）
        #   · `DATA_C` = `R100b.#2` ＋ `R10kb.#1`（上拉）＋ `U3.PC1` ⇒ 就是 `DATA_B` 的翻版 ✓
        #   · `LED_DIN2` = `U3.PC6` → `LED2.DI`（节点2 自己的灯 ✓）
        #   ⚠ 这一版**没有 LA**（面包板右边那 10 列给 `U3` 用了 ✓）
        nets["5V"] += [("U3", "VDD"), ("R10kb", "#1"), ("LED2", "VDD")]
        expect["5V"] |= {"U3.connector5", "R10kb.connector0", "LED2.connector3"}
        nets["GND"] += [("U3", "VSS"), ("LED2", "GND")]
        expect["GND"] |= {"U3.connector3", "LED2.connector1"}
        nets["RELAY"] = [("U1", "PD2"), ("R100b", "#1")]
        expect["RELAY"] = {"U1.connector15", "R100b.connector0"}
        color["RELAY"] = "#33ffc5"                           # 官方 cyan（与 `la` 版同一含义 ✓）
        nets["DATA_C"] = [("R100b", "#2"), ("R10kb", "#2"), ("U3", "PC1")]
        expect["DATA_C"] = {"R100b.connector1", "R10kb.connector1", "U3.connector7"}
        color["DATA_C"] = "#ef6100"                          # 官方 orange（`DATA_B` 是蓝 ✓）
        nets["LED_DIN2"] = [("U3", "PC6"), ("LED2", "DI")]
        expect["LED_DIN2"] = {"U3.connector12", "LED2.connector2"}
        color["LED_DIN2"] = "#a37911"                        # 官方 dark yellow
        for k, who in (("SWIO_A", "U2"), ("SWIO_B", "U1"), ("SWIO_C", "U3")):
            nets[k] = [(who, "PD1")]
            expect[k] = {"%s.connector14" % who}
        color["SWIO_C"] = SWIO_COLOR
    else:                                                     # "node"（默认）
        nets["SWIO_B"] = [("U1", "PD1"), ("LINK1", "DIO")]
        expect["SWIO_B"] = {"U1.connector14", "LINK1.connector6"}
        nets["SWIO_A"] = [("U2", "PD1")]
        expect["SWIO_A"] = {"U2.connector14"}
        color["SWIO_B"] = SWIO_COLOR
    # `RELAY` = 节点 `PD2` 那条（逻辑分析仪 ✓）—— 除 `la` 外都是**单脚**网 ✓
    if "RELAY" not in nets:
        nets["RELAY"] = [("U1", "PD2")]
        expect["RELAY"] = {"U1.connector15"}
    return nets, expect, color


NETS, EXPECT, COLOR = _tables(VARIANT)

# ── 导线颜色（值只能取 Fritzing 官方配色表 ✓ —— 与 pixel 板同一套语言 ✓）───────────
#   ★ 只列**真有跳线**的网 ✓（`DATA_A` 没有跳线：U2.PD2 与 `R100` 左脚本来就在同一颗 5 孔条里 ✓）
#   ★ 这份表也是 `build_chain_iap_breadboard1.py` 画线取色的**唯一出处** ✓（图例 `bb_legend3` 同源 ✓）
POWER = ("5V", "GND")
