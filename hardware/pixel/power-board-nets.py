# -*- coding: utf-8 -*-
r"""像素链**配电板（4 路）** 与 **T 节点小板** 的项目数据（网表 / 期望 / 颜色 / 电源规格）

配套文档：`power-board.md`（§0 2026-12-18 定案：4 路 ＋ 甲案 T 节点小板）。
用法（库仓通用工具都吃 `--nets=`）：
    py -3.13 <库仓>\tools\check_netlist.py <配电板.fzz> --nets=hardware/pixel/power-board-nets.py
    py -3.13 <库仓>\tools\pcb_current.py  <配电板.fzz> --nets=hardware/pixel/power-board-nets.py

三处「同一个量只写一次」✓：
  · `NETS`   —— 网表（脚名按 .fzp 连接器名：`"1"/"2"` ✓；`C_BULK` 是电解电容 ⇒ 用 `"+"`/`"-"`）
  · `EXPECT` —— `check_netlist.py` 的期望（`"位号.connectorN"`）
  · `COLOR`  —— 导线颜色（只能取 Fritzing 官方配色表 ✓；板子 PCB-only，颜色只是备案）

数字来源（`power-board.md` §2）：
  · 一块像素板最坏 **62 mA**（WS2812B-1010 全白 60 mA ＋ 2 mA 杂项）
  · **每 4 块一个注入点** ⇒ 每路 **0.248 A** ⇒ 每路 0.5 A PPTC（2× 额定）
  · 4 路由 4×4 子板用满 ⇒ 总 **1.0 A @5 V** ⇒ 输入端子 KF301-5.08-2P ／ 电源 ≥ 5 V 2 A
"""

# ── 配电板网表（4 路）──────────────────────────────────────────────────────────
#   JIN     = KF301-5.08-2P（5V 输入：1=5V、2=GND）
#   C_BULK  = 470 µF/10V 电解（core `MediumElectrolyticCapacitorModuleID`：connector1="+"、connector0="-"）
#   C_HF    = 100 nF 0603（connector0="1"、connector1="2"）
#   F1..F4  = core `SparkFun-PowerIC-PTC-0603`（0603 / 0.5A / 16V；1→2 串在每一路上 ✓ 转 90° 插）
#   J1..J4  = MX-1.25-2P-H（每路 2P 出线座：1=5V、2=GND）
NETS = {
    "5V_IN": [("JIN", "1"), ("C_BULK", "+"), ("C_HF", "1"),
              ("F1", "1"), ("F2", "1"), ("F3", "1"), ("F4", "1")],
    "GND":   [("JIN", "2"), ("C_BULK", "-"), ("C_HF", "2"),
              ("J1", "2"), ("J2", "2"), ("J3", "2"), ("J4", "2")],
    "CH1_5V": [("F1", "2"), ("J1", "1")],
    "CH2_5V": [("F2", "2"), ("J2", "1")],
    "CH3_5V": [("F3", "2"), ("J3", "1")],
    "CH4_5V": [("F4", "2"), ("J4", "1")],
}

# ── T 节点小板（甲案，×4；每个注入点一块）───────────────────────────────────────
#   X1  = SH-1.0-3P-V（下游 3P 电缆插进来；1=5V、2=GND、3=DATA，与像素板 J1/J2 同序）
#   X2  = MX-1.25-2P-H（2P 抽头 → 回配电板某一 Jk；1=5V、2=GND）
#   PIG = PinHeader-1x3（3P 插头**尾线**焊在这儿 → 插上游板的 J2；1=5V、2=GND、3=DATA）
#   ★ DATA 只穿过：不碰 5V/GND ✓（5V/GND 由 2P 抽头从配电板补进来 ✓）
TNODE_NETS = {
    "NODE_5V":   [("X1", "1"), ("X2", "1"), ("PIG", "1")],
    "NODE_GND":  [("X1", "2"), ("X2", "2"), ("PIG", "2")],
    "NODE_DATA": [("X1", "3"), ("PIG", "3")],
}

# ── 电源网（按网分宽用）────────────────────────────────────────────────────────
POWER = ("5V_IN", "GND")

# ── 电流规格（`pcb_current.py` 读它）──────────────────────────────────────────
POWER_SPEC = dict(
    channels=4,           # 路数（4×4 子板口径）
    board_amps=0.062,     # 一块像素板最坏 ✓
    boards_per_ch=4,      # 每路 4 块 ⇒ 0.248 A ✓
    ch_amps=0.248,
    total_amps=0.992,     # 4 路合计 ✓
    rail=5.0,
    drop_pct=5.0,         # 母线/支路允许掉多少 % ✓
    oz=1.0,               # 铜厚 ✓
    board_mm=1.6,
    temp_rise=10.0,       # IPC-2221 口径 ✓
    power=("5V_IN", "GND"),
)

# ── 网表核对器 `check_netlist.py` 的期望 ────────────────────────────────────────
#   connector 编号：KF301 / PPTC / MX-1.25 / SH-1.0 / 0603 都按 «脚 1 = connector0、脚 2 = connector1»
#   C_BULK（core 电解）：connector0 = "-"、connector1 = "+" ✓（与台架 C3 同一颗 ✓）
EXPECT = {
    "5V_IN": {"JIN.connector0", "C_BULK.connector1", "C_HF.connector0",
              "F1.connector0", "F2.connector0", "F3.connector0", "F4.connector0"},
    "GND":   {"JIN.connector1", "C_BULK.connector0", "C_HF.connector1",
              "J1.connector1", "J2.connector1", "J3.connector1", "J4.connector1"},
    "CH1_5V": {"F1.connector1", "J1.connector0"},
    "CH2_5V": {"F2.connector1", "J2.connector0"},
    "CH3_5V": {"F3.connector1", "J3.connector0"},
    "CH4_5V": {"F4.connector1", "J4.connector0"},
}

TNODE_EXPECT = {
    "NODE_5V":   {"X1.connector0", "X2.connector0", "PIG.connector0"},
    "NODE_GND":  {"X1.connector1", "X2.connector1", "PIG.connector1"},
    "NODE_DATA": {"X1.connector2", "PIG.connector2"},
}

# ── 颜色（Fritzing 官方配色表 breadboardView ✓）────────────────────────────────
#   ★ `COLOR` 的**键序 = 面包板图例的行序**（`bb_legend3` 读它 ✓）⇒ 只放**配电板那张图**
#     上真有的 6 张网（4 路各给一个色，台架上好认 ✓）；T 节点板另放 `TNODE_COLOR` ✓
COLOR = {
    "5V_IN": "#cc1414",
    "GND": "#404040",
    "CH1_5V": "#ef6100",
    "CH2_5V": "#a37911",
    "CH3_5V": "#33ffc5",
    "CH4_5V": "#ab58a2",
}

TNODE_COLOR = {
    "NODE_5V": "#cc1414",
    "NODE_GND": "#404040",
    "NODE_DATA": "#418dd9",
}


def _selfcheck():
    """这张表自己先自检一遍（同一脚不许出现在两张网里 ✗）—— 改了表就跑一下 ✓"""
    bad = []
    seen = {}
    for name, pins in list(NETS.items()) + list(TNODE_NETS.items()):
        for ref, pin in pins:
            key = (ref, pin)
            if key in seen:
                bad.append("%s 里同时出现在 %s 和 %s" % (key, seen[key], name))
            seen[key] = name
    # NETS 与 EXPECT 要一一对应（同名、脚数一致）
    for name, pins in NETS.items():
        if len(EXPECT.get(name, ())) != len(pins):
            bad.append("NETS/EXPECT 对不上：%s（%d 脚 vs %d 条）"
                       % (name, len(pins), len(EXPECT.get(name, ()))))
    for name, pins in TNODE_NETS.items():
        if len(TNODE_EXPECT.get(name, ())) != len(pins):
            bad.append("TNODE NETS/EXPECT 对不上：%s" % name)
    if bad:
        print("\n".join("✗ " + b for b in bad))
        raise SystemExit(1)
    n = sum(len(v) for v in NETS.values()) + sum(len(v) for v in TNODE_NETS.values())
    print("✓ 网表自检通过：配电板 %d 张网 / T 节点 %d 张网，共 %d 个连接点"
          % (len(NETS), len(TNODE_NETS), n))


if __name__ == "__main__":
    _selfcheck()
