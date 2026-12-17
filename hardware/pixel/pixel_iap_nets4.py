# -*- coding: utf-8 -*-
r"""台架 **117**（「链上 IAP」4 块接力）的项目数据 —— `bb_probe` / `bb_precheck` 的判据

图在 [`pixel-chain-iap-breadboard4_4node.fzz`](pixel-chain-iap-breadboard4_4node.fzz)，
生成器 [`build_chain_iap_breadboard4.py`](build_chain_iap_breadboard4.py) ✓

拓扑：`U2` 主控 → `U1` 节点1 → `U3` 节点2 → `U4` 节点3（每颗 10 页镜像都写进自己 Flash ✓）
网名沿用 3 块那版（[`pixel_iap_nets.py`](pixel_iap_nets.py)）：`DATA_A`（主控 PD2→R100）、
`DATA_B`（R100→U1.PC1）、`RELAY`/`RELAY2`（节点 PD2→下一段 100 Ω）、`DATA_C`/`DATA_D`（→下一颗 PC1）。

★ 这一版**没有** 10 kΩ 上拉（63 列被 4 板＋3 灯＋LinkE 吃满）—— 上游 `PD2` 推挽、空闲一直拉高 ✓

用法：
  py -3.13 <库仓>/tools/bb_probe.py     pixel-chain-iap-breadboard4_4node.fzz --nets=hardware/pixel/pixel_iap_nets4.py
  py -3.13 <库仓>/tools/bb_precheck.py  pixel-chain-iap-breadboard4_4node.fzz
"""
import os

VARIANT = os.environ.get("CHAIN_IAP_VARIANT", "relay4")

SWIO_COLOR = "#ab58a2"


def _tables():
    nets = {
        "5V":   [("U2", "VDD"), ("U1", "VDD"), ("U3", "VDD"), ("U4", "VDD"),
                 ("LED1", "VDD"), ("LED2", "VDD"), ("LED3", "VDD"), ("LINK1", "5V0")],
        "GND":  [("U2", "VSS"), ("U1", "VSS"), ("U3", "VSS"), ("U4", "VSS"),
                 ("LED1", "GND"), ("LED2", "GND"), ("LED3", "GND"), ("LINK1", "GND")],
        "DATA_A":  [("U2", "PD2"), ("R100", "#1")],
        "DATA_B":  [("R100", "#2"), ("U1", "PC1")],
        "RELAY":   [("U1", "PD2"), ("R100b", "#1")],
        "DATA_C":  [("R100b", "#2"), ("U3", "PC1")],
        "RELAY2":  [("U3", "PD2"), ("R100c", "#1")],
        "DATA_D":  [("R100c", "#2"), ("U4", "PC1")],
        "LED_DIN":  [("U1", "PC6"), ("LED1", "DI")],
        "LED_DIN2": [("U3", "PC6"), ("LED2", "DI")],
        "LED_DIN3": [("U4", "PC6"), ("LED3", "DI")],
    }
    expect = {
        "5V":   {"U2.connector5", "U1.connector5", "U3.connector5", "U4.connector5",
                 "LED1.connector3", "LED2.connector3", "LED3.connector3", "LINK1.connector9"},
        "GND":  {"U2.connector3", "U1.connector3", "U3.connector3", "U4.connector3",
                 "LED1.connector1", "LED2.connector1", "LED3.connector1", "LINK1.connector7"},
        "DATA_A":  {"U2.connector15", "R100.connector0"},
        "DATA_B":  {"R100.connector1", "U1.connector7"},
        "RELAY":   {"U1.connector15", "R100b.connector0"},
        "DATA_C":  {"R100b.connector1", "U3.connector7"},
        "RELAY2":  {"U3.connector15", "R100c.connector0"},
        "DATA_D":  {"R100c.connector1", "U4.connector7"},
        "LED_DIN":  {"U1.connector12", "LED1.connector2"},
        "LED_DIN2": {"U3.connector12", "LED2.connector2"},
        "LED_DIN3": {"U4.connector12", "LED3.connector2"},
    }
    color = {"GND": "#404040", "5V": "#cc1414", "DATA_B": "#418dd9", "DATA_C": "#ef6100",
             "DATA_D": "#a37911", "LED_DIN": "#25cc35", "LED_DIN2": "#fa50e6",
             "LED_DIN3": "#8c3b00", "RELAY": "#33ffc5", "RELAY2": "#999999"}
    # 4 张 SWIO 网都是**单脚**（这一版没有 DIO 跳线：烧录时临时插，跑的时候拔掉 ✓）
    for k, who in (("SWIO_A", "U2"), ("SWIO_B", "U1"), ("SWIO_C", "U3"), ("SWIO_D", "U4")):
        nets[k] = [(who, "PD1")]
        expect[k] = {"%s.connector14" % who}
    color["SWIO_A"] = color["SWIO_C"] = color["SWIO_D"] = SWIO_COLOR
    return nets, expect, color


NETS, EXPECT, COLOR = _tables()
