# -*- coding: utf-8 -*-
r"""台架 **118**（「主控 + 配电」）的项目数据 —— `bb_probe` / `bb_precheck` 的判据

图在 [`pixel-master-breadboard.fzz`](pixel-master-breadboard.fzz)，
生成器 [`build_master_bb.py`](build_master_bb.py) ✓

拓扑（2026-12-17 用户定 ✓）：
```
              ┌── J1 (2P) = 5 V 输出 #1
   5 V 轨 ────┼── J2 (2P) = 5 V 输出 #2
              └── J3 (SH-1.0-3P-V) 链首 = 5V / GND / DATA
  U2 nanoCH32V203（浮放）：5V 由它自己的 USB-C 进来；USART1 接 U1；USB-C(USBD) 直连手机
  U1 CH32V003F4U6（20 脚转接板，跑 chain-master.hex = 5 V 线驱动）
       PD2 → J3.3（链首 DATA）｜ PD1 = SWIO（烧录，图上单脚）
```

网名：
- `UA` = U2.PA9 (USART1_TX) → U1.PD6 (USART1_RX)
- `UB` = U2.PA10 (USART1_RX) ← U1.PD5 (USART1_TX)
- `CHAIN_DATA` = U1.PD2 → J3.3

用法：
  py -3.13 <库仓>/tools/bb_probe.py     pixel-master-breadboard.fzz --nets=hardware/pixel/pixel_master_nets.py
  py -3.13 <库仓>/tools/bb_precheck.py  pixel-master-breadboard.fzz
"""
SWIO_COLOR = "#ab58a2"

NETS = {
    "5V":  [("U1", "VDD"), ("U2", "5V"), ("J1", "#1"), ("J2", "#1"), ("J3", "1")],
    "GND": [("U1", "VSS"), ("U2", "VSS_3"), ("J1", "#2"), ("J2", "#2"), ("J3", "2")],
    "UA":  [("U2", "PA9"), ("U1", "PD6")],
    "UB":  [("U2", "PA10"), ("U1", "PD5")],
    "CHAIN_DATA": [("U1", "PD2"), ("J3", "3")],
    "SWIO": [("U1", "PD1")],
}

EXPECT = {
    # U1 = CH32V003F4U6（20 脚）：VDD=5 ｜ VSS=3 ｜ PD2=15 ｜ PD5=18 ｜ PD6=19 ｜ PD1=14
    # U2 = nanoCH32V203：5V=49（下排第 2 脚）｜ GND=50（下排最右 G）｜ PA9=29 ｜ PA10=30
    "5V": {"U1.connector5", "U2.connector49", "J1.connector0", "J2.connector0",
           "J3.connector0"},
    "GND": {"U1.connector3", "U2.connector46", "J1.connector1", "J2.connector1",
            "J3.connector1"},
    "UA": {"U2.connector29", "U1.connector19"},
    "UB": {"U2.connector30", "U1.connector18"},
    "CHAIN_DATA": {"U1.connector15", "J3.connector2"},
    # 烧录脚：SWIO 单脚（烧 U1 时临时插 WCH-LinkE）—— LQFP48 那颗 chip 上是 PA13/SWDIO，
    #   但转接板上引出的就是 PD1（= 115 里那颗 U1 的同一只脚 ✓）
    "SWIO": {"U1.connector14"},
}

COLOR = {"5V": "#cc1414", "GND": "#404040", "UA": "#1f9d9d", "UB": "#8f4fd6",
         "CHAIN_DATA": "#418dd9", "SWIO": SWIO_COLOR}
