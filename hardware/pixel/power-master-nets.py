# -*- coding: utf-8 -*-
r"""**「主控（烧录板）＋ 配电（4 路）」合并板**（同一块 830）的网表判据 ——
`bb_probe` / `bb_precheck` 的判据

图在 [`pixel-power-master-breadboard.fzz`](pixel-power-master-breadboard.fzz)，
生成器 [`build_power_master_bb.py`](build_power_master_bb.py) ✓

★ 2026-12-18 用户定：**配电板（`pixel-power-breadboard.fzz`）和主控板
  （`pixel-master-breadboard.fzz`）合成一块 830**；两块本来各占约一半。
  **5V 并成一根、由主控的 USB-C 供**（用户选 ✓）⇒ 主控的 `5V` 与配电板的 `5V_IN`
  是同一张网（`JIN` 端子只当备用/监测，外面不接电源）。

摆位（一块 830：63 列 × A–E / F–J ＋ 轨 W/X/Y/Z）：

| 件 | 落地孔 | 说明 |
|---|---|---|
| `JIN` `KF301-5.08-2P` | 3F / 5F | 5V 输入端子（合并后 = 备用/监测，不接外部 5V）|
| `C_BULK` 470 µF | 9F(−) / 10F(+) | 入口储能 |
| `C_HF` 100 nF 0603 | 12F / 13F | 高频去耦 |
| `F1…F4` `PPTC-0.5A-0603`（两根排针跨焊）| 18/19、25/26、36/37、43/44 | 每路 0.5 A |
| `J1…J4` `MX-1.25-2P-H` | 21/22、28/29、39/40、46/47 | 4 路 2P 出线座（1=CHk_5V、2=GND）|
| `M_U1` `CH32V003F4U6` | col 51…60（C 行 10 脚 ＋ G 行 10 脚）| 主控 MCU（5 V 线驱动）；原来的 col 35…44 **右移 16 列** ✓ |
| `M_J1` `PinHeader-1x2` | 34J / 35J | 主控的 2 路备用 5V 输出 #1 |
| `M_J2` `PinHeader-1x2` | 16J / 17J | 备用 5V 输出 #2 |
| `M_J3` `SH-1.0-3P-V` | 48A / 49A / 50A | **链首** 3P 座（1=5V、2=GND、3=DATA）|
| `M_U2` `CH32V203C8T6`（nanoCH32V203）| **悬空**（板子下面浮放）| 4 根母对母杜邦线：G / 5V / A9 / A10 |

轨：`W` = 5V、`X` = GND；`Y` = 5V、`Z` = GND（`W↔Y`、`X↔Z` 各用一根跳线并起来 ✓）。
主控那几根短的（`M_J1/M_J2`/`M_U1` 的 5V/GND）都跳上 **`Y`/`Z`**，再经 `51W↔51Y`、
`52X↔52Z` 并入 `W`/`X` ✓（`M_J3` 在 row A，直接跳 `W`/`X`）。

网名：
- `5V_IN` = 配电板 5V_IN ＋ 主控 5V（`M_U1.VDD`、`M_U2.5V`、`M_J1.1`、`M_J2.1`、`M_J3.1`）
- `GND`   = 配电板 GND   ＋ 主控 GND（`M_U1.VSS`、`M_U2.G`、`M_J1.2`、`M_J2.2`、`M_J3.2`）
- `CH1_5V…CH4_5V` = 每路 PPTC 出 → 2P 座 1 脚
- `UA` = `M_U2.PA9` → `M_U1.PD6`｜`UB` = `M_U2.PA10` → `M_U1.PD5`
- `CHAIN_DATA` = `M_U1.PD2` → `M_J3.3`｜`SWIO` = `M_U1.PD1`（烧录单脚）

用法：
  py -3.13 <库仓>/tools/bb_probe.py    pixel-power-master-breadboard.fzz --nets=hardware/pixel/power-master-nets.py
  py -3.13 <库仓>/tools/bb_precheck.py pixel-power-master-breadboard.fzz
"""
SWIO_COLOR = "#ab58a2"
DATA_COLOR = "#418dd9"

# ── 期望网表（bb_probe 的判据）──────────────────────────────────────────────────
EXPECT = {
    "5V_IN": {
        "JIN.connector0", "C_BULK.connector1", "C_HF.connector0",
        "F1.connector0", "F2.connector0", "F3.connector0", "F4.connector0",
        # ↓ 主控那一半（USB-C 供 5V ⇒ 与配电板 5V_IN 同一张网）
        "M_U1.connector5", "M_U2.connector49", "M_J1.connector0", "M_J2.connector0",
        "M_J3.connector0",
    },
    "GND": {
        "JIN.connector1", "C_BULK.connector0", "C_HF.connector1",
        "J1.connector1", "J2.connector1", "J3.connector1", "J4.connector1",
        "M_U1.connector3", "M_U2.connector46", "M_J1.connector1", "M_J2.connector1",
        "M_J3.connector1",
    },
    "CH1_5V": {"F1.connector1", "J1.connector0"},
    "CH2_5V": {"F2.connector1", "J2.connector0"},
    "CH3_5V": {"F3.connector1", "J3.connector0"},
    "CH4_5V": {"F4.connector1", "J4.connector0"},
    "UA": {"M_U2.connector29", "M_U1.connector19"},
    "UB": {"M_U2.connector30", "M_U1.connector18"},
    "CHAIN_DATA": {"M_U1.connector15", "M_J3.connector2"},
    "SWIO": {"M_U1.connector14"},
}

COLOR = {
    "5V_IN": "#cc1414",
    "GND": "#404040",
    "CH1_5V": "#ef6100",
    "CH2_5V": "#a37911",
    "CH3_5V": "#33ffc5",
    "CH4_5V": "#ab58a2",
    "UA": "#1f9d9d",
    "UB": "#8f4fd6",
    "CHAIN_DATA": DATA_COLOR,
    "SWIO": SWIO_COLOR,
}
