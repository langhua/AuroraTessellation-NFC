# -*- coding: utf-8 -*-
r"""`pixel-pcb-v202` 的**明示例外**表（机器可读，逐条会打印，不静默）

用法：`py -3.13 tools\pcb_check.py pixel-node-pcb-v202.fzz --nets=pixel_node_nets.py --allow=pixel-pcb-v202_exceptions.py`

背景（2027-01-01，用户定）：v201 打回来的板子上 U1（CH32V006F8U7，QFN20，放背面）**双面都有引脚**。
根因是「引脚单面 + 中心盘双面」在 Fritzing 里同一个件做不到（见库仓 `svg/ThermalPad-QFN20` 头注）。
用户选 **A 方案**：QFN 件改纯单层 SMD（20 脚 + 实心 EPAD），双面散热铜 + 9 个 Ø0.20 通孔独立成
`HS_U1`（`ThermalPad-QFN20`，THT，**放顶层**、正对 EPAD）。

⇒ `HS_U1` 因为是**通孔件**，它那块 1.65×1.65 铜在**底层**也有一份（就是 U1 的 EPAD 那一块），
   所以「U1 × HS_U1 同层重叠」是**设计本意**（同一张 GND 网、同一块铜，就是散热通路），不是错误。
"""
ALLOW = [
    dict(rule="⑧", pair=["HS_U1", "U1"], mm=-1.6499,
         who="用户 2027-01-01 定（A 方案：QFN 单层 + 顶层 THT 散热盘 `HS_U1`）",
         why="`HS_U1` 是通孔件（9 个 Ø0.20 热过孔要贯通两面）⇒ 它 1.65×1.65 的铜**底层也有**，"
             "正好压在 U1 的 EPAD 上（同一张 GND 网、同一块铜 = 散热通路）⇒ 这不是「件打架」，"
             "是有意的同网铜叠。实测 -1.6499 mm（= EPAD 边长 1.65）。"),
]
